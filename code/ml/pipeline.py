"""PawPulse official starter analysis. No network calls or raw output."""

import os

os.environ["OMP_NUM_THREADS"] = "1"
for var in (
    "OPENBLAS_NUM_THREADS",
    "MKL_NUM_THREADS",
    "NUMEXPR_NUM_THREADS",
    "VECLIB_MAXIMUM_THREADS",
):
    os.environ[var] = "1"

import hashlib
import itertools
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.metrics import average_precision_score, log_loss, r2_score, roc_auc_score
from sklearn.model_selection import GroupKFold, KFold
from threadpoolctl import threadpool_limits

SEED = 2718
FEATURES = [
    "Log age",
    "Dog",
    "Under 3m",
    "12m+",
    "Dog×log age",
    "Female",
    "Small",
    "Large+",
    "Health concern",
    "Mixed sex",
    "Log quantity",
    "Mixed / domestic",
    "Second breed",
    "Short fur",
    "Long fur",
    "Dog×mixed",
    "Dog×second",
    "Dog×short fur",
    "Dog×long fur",
    "Age >2m",
    "Age >12m",
    "Dog×age >2m",
    "Dog×age >12m",
    "Group×age >12m",
    "Group×age",
    "Mixed dog×age",
    "Group×short",
    "Mixed dog×short",
    "Multiple animals",
    "Age >6m",
    "Dog×age >6m",
]
FLAGS = [
    "Subject Focus",
    "Eyes",
    "Face",
    "Near",
    "Action",
    "Accessory",
    "Group",
    "Collage",
    "Human",
    "Occlusion",
    "Info",
    "Blur",
]
ADOPT = "petfinder-adoption-prediction"
PAW = "petfinder-pawpularity-score"


def discover(root=None):
    if root is None:
        root = os.environ.get("PAWPULSE_ROOT")
    if root is None:
        bases = [
            Path("/kaggle/input/petfinder-ai-fur-good"),
            Path("kaggle/input/petfinder-ai-fur-good"),
            Path("/kaggle/input"),
            Path("data/official_kaggle"),
        ]
        if "__file__" in globals():
            bases.append(Path(__file__).resolve().parents[2] / "data/official_kaggle")
        root = next(
            (p for p in bases if p.is_dir() and any(p.rglob("train.csv"))), None
        )
    if not root:
        raise FileNotFoundError("Mount both official starter directories")
    files = list(Path(root).rglob("train.csv"))

    def one(name, cols):
        matches = [p for p in files if name in p.parts]
        if not matches:
            matches = [p for p in files if set(cols) <= set(pd.read_csv(p, nrows=0))]
        if len(matches) != 1:
            raise ValueError("Expected exactly one train.csv for " + name)
        return matches[0]

    a = one(ADOPT, ["RescuerID", "AdoptionSpeed"])
    b = one(PAW, ["Pawpularity", "Id"])
    labels = {}
    for kind in ("Breed", "State", "Color"):
        paths = list(Path(root).rglob(kind + "Labels.csv"))
        if len(paths) != 1:
            raise ValueError("Missing or ambiguous " + kind + "Labels.csv")
        labels[kind] = paths[0]
    return {"adoption": a, "photo": b, **labels}


def validate(d, p):
    for df, key in [(d, "RescuerID"), (d, "PetID"), (p, "Id")]:
        ids = df[key]
        if (
            ids.isna().any()
            or not ids.str.fullmatch("[0-9a-f]+").all()
            or (key != "RescuerID" and ids.duplicated().any())
        ):
            raise ValueError("Invalid " + key)
    for key, lo, hi in [
        ("Age", 0, 360),
        ("Gender", 1, 3),
        ("FurLength", 1, 3),
        ("MaturitySize", 1, 4),
        ("Quantity", 1, 100),
        ("Health", 1, 3),
        ("Type", 1, 2),
        ("AdoptionSpeed", 0, 4),
    ]:
        if not d[key].isin(range(lo, hi + 1)).all():
            raise ValueError("Invalid " + key)
    if (
        not p[FLAGS].isin([0, 1]).all().all()
        or not p.Pawpularity.isin(range(1, 101)).all()
    ):
        raise ValueError("Invalid photo labels")
    if d.RescuerID.nunique() != 5595:
        raise ValueError("Unexpected rescuer count")
    if len(d) != 14993 or len(p) != 9912:
        raise ValueError("Incomplete official inputs")


def load(root=None):
    files = discover(root)
    d = pd.read_csv(files["adoption"], dtype={"PetID": str, "RescuerID": str})
    p = pd.read_csv(files["photo"], dtype={"Id": str})
    validate(d, p)
    p.attrs["images"] = str(files["photo"].parent / "train")
    audit = {
        "hashes": {
            k: hashlib.sha256(v.read_bytes()).hexdigest() for k, v in files.items()
        },
        "maps": {},
    }
    for kind, cols in [
        ("Breed", ["Breed1", "Breed2"]),
        ("State", ["State"]),
        ("Color", ["Color1", "Color2", "Color3"]),
    ]:
        table = pd.read_csv(files[kind]).set_index(kind + "ID")
        if not table.index.is_unique:
            raise ValueError("Duplicate label key")
        for col in cols:
            mapped = d[col].map(table[kind + "Name"])
            if (mapped.isna() & d[col].ne(0)).any():
                raise ValueError("Unknown " + col)
            d[col + "Name"] = mapped.fillna("Unspecified")
            audit["maps"][col] = {
                "mapped": int(mapped.notna().sum()),
                "unspecified": int(mapped.isna().sum()),
                "distinct": int(mapped.nunique()),
            }
    return d, p, audit


def folds_for(d):
    keys = (
        d.Description.fillna("")
        .str.casefold()
        .str.replace(r"[\W_]+", "", regex=True)
        .to_numpy()
    )
    groups = d.RescuerID.to_numpy()
    for tr, va in GroupKFold(5).split(d, groups=groups):
        held = set(keys[va]) - {""}
        clean = tr[[t not in held for t in keys[tr]]]
        if set(groups[clean]) & set(groups[va]) or set(keys[clean]) & held:
            raise ValueError("Overlap")
        yield clean, va, len(tr) - len(clean)


def calibration(y, p):
    bins = []
    for i in range(10):
        mask = np.minimum((p * 10).astype(int), 9) == i
        if mask.any():
            bins.append(
                {
                    "decile": i,
                    "n": int(mask.sum()),
                    "observed": float(y[mask].mean()),
                    "predicted": float(p[mask].mean()),
                }
            )
    return bins


def ece(y, p):
    return sum(
        b["n"] * abs(b["observed"] - b["predicted"]) for b in calibration(y, p)
    ) / len(y)


def features(d):
    age = np.log1p(d.Age.to_numpy(float))
    dog = (d.Type == 1).to_numpy(float)
    return np.column_stack(
        [
            age,
            dog,
            d.Age < 3,
            d.Age >= 12,
            dog * age,
            d.Gender == 2,
            d.MaturitySize == 1,
            d.MaturitySize >= 3,
            d.Health > 1,
            d.Gender == 3,
            np.log(d.Quantity),
        ]
    ).astype(float)


def extended(d):
    x = features(d)
    age, dog = x[:, 0], x[:, 1]
    broad = d.Breed1.isin([307, 264, 265, 266]).to_numpy(float)
    second = (d.Breed2 > 0).to_numpy(float)
    short = (d.FurLength == 1).to_numpy(float)
    long = (d.FurLength == 3).to_numpy(float)
    u, v, k = [np.maximum(age - np.log1p(month), 0) for month in (2, 12, 6)]
    return np.column_stack(
        [
            x,
            broad,
            second,
            short,
            long,
            dog * broad,
            dog * second,
            dog * short,
            dog * long,
            u,
            v,
            dog * u,
            dog * v,
            broad * v,
            broad * age,
            dog * broad * age,
            broad * short,
            dog * broad * short,
            d.Quantity > 1,
            k,
            dog * k,
        ]
    )


def fit(x, y):
    lr = LogisticRegression(solver="lbfgs", tol=1e-9, max_iter=500).fit(x, y)
    if lr.n_iter_[0] >= 500:
        raise ValueError("Solver did not converge")
    return lr


def quantize(lr, x):
    w = lr.coef_[0]
    scale = float(max(abs(w).max(), 1e-12) / 127)
    q = np.rint(w / scale).clip(-127, 127).astype(np.int8)
    center = x.mean(0)
    if len(w) > 11:
        # Minimise the largest training logit perturbation. Search only on
        # training features and the fitted slopes. One global float scale.
        scales = scale * np.linspace(1, 1.15, 257)
        candidates = np.rint(w[:, None] / scales).clip(-127, 127).astype(np.int8)
        errors = candidates * scales - w[:, None]
        design = np.unique(x, axis=0) - center
        k = np.abs(design @ errors).max(axis=0).argmin()
        q, scale = candidates[:, k], float(scales[k])
    # Preserve the exact quantised decision function when shortening centres.
    compact = center.round(6)
    return {
        "center": compact.tolist(),
        "q": q.tolist(),
        "scale": scale,
        "bias": float(
            lr.intercept_[0]
            + center @ w
            + (compact - center) @ (q.astype(float) * scale)
        ),
    }


def raw(m, x):
    return (np.asarray(x) - m["center"]) @ (np.array(m["q"]) * m["scale"]) + m["bias"]


def shape(h):
    return np.column_stack([np.ones(len(h)), h, np.maximum(h, 0)])


def correction(h, y):
    # weakly regularize global offset, shrink slope and tail
    x = shape(h)
    w = np.zeros(3)
    prior = np.diag([10.0, 50.0, 25.0])
    for _ in range(10):
        p = 1 / (1 + np.exp(-h - x @ w))
        w -= np.linalg.solve(
            (x.T * (p * (1 - p))) @ x + prior, x.T @ (p - y) + prior @ w
        )
    if min(1 + w[1], 1 + w[1] + w[2]) <= 0:
        raise ValueError("Non-monotone calibration")
    return w


def calibrate(z, w):
    return z + w[0] + w[1] * z + w[2] * np.maximum(0, z)


def infer(m, x):
    z = raw(m, x)
    if "cal" in m:
        z = calibrate(z, m["cal"])
    return 1 / (1 + np.exp(-z))


def learn(d, x, y):
    # d, x and y here contain only the current training partition.
    inner = np.full(len(y), np.nan)
    checks = []
    for it, iv, n in folds_for(d):
        if np.isfinite(inner[iv]).any():
            raise ValueError("Repeated inner validation")
        inner[iv] = raw(quantize(fit(x[it], y[it]), x[it]), x[iv])
        checks.append(
            {
                "train": len(it),
                "purged": n,
                "n": len(iv),
                "overlap": len(set(d.RescuerID.iloc[it]) & set(d.RescuerID.iloc[iv])),
            }
        )
    if not np.isfinite(inner).all():
        raise ValueError("Inner coverage")
    lr = fit(x, y)
    m = quantize(lr, x)
    m["cal"] = correction(inner, y).tolist()
    return m, lr, checks


def paired(y, old, new, groups):
    # Weighted Mann-Whitney statistic with half credit for ties.
    def summary(p):
        _, order = np.unique(p, return_inverse=True)
        bucket = np.minimum((p * 10).astype(int), 9)

        def measure(w):
            pos = np.bincount(order, weights=w * y)
            neg = np.bincount(order, weights=w * (1 - y))
            auc = (pos @ (np.cumsum(neg) - neg / 2)) / (pos.sum() * neg.sum())
            brier = np.average((y - p) ** 2, weights=w)
            error = np.abs(np.bincount(bucket, weights=w * (y - p))).sum() / w.sum()
            ll = np.average(-y * np.log(p) - (1 - y) * np.log1p(-p), weights=w)
            # Weighted linear 80th percentile, inclusive of ties.
            mass = np.cumsum(pos + neg)
            rank = (mass[-1] - 1) * 0.8
            lo, hi = np.searchsorted(
                mass, [np.floor(rank), np.ceil(rank)], side="right"
            )
            cut = hi if hi > lo and rank > np.floor(rank) else lo
            hit = pos[cut:].sum()
            return np.array(
                [auc, brier, error, ll, hit / (hit + neg[cut:].sum()), hit / pos.sum()]
            )

        return measure

    a, b = summary(old), summary(new)
    full = np.ones(len(y))
    delta = b(full) - a(full)
    rng = np.random.default_rng(SEED + 1)
    draws = []
    n = groups.max() + 1
    for _ in range(500):
        w = np.bincount(rng.integers(n, size=n), minlength=n)[groups]
        draws.append(b(w) - a(w))
    return {
        key: {
            "delta": float(delta[i]),
            "ci95": np.quantile(np.array(draws)[:, i], [0.025, 0.975]).tolist(),
        }
        for i, key in enumerate(
            ["auc", "brier", "ece", "logloss", "precision", "recall"]
        )
    }


def stats(y, p):
    loss = (y - p) ** 2
    result = {
        "n": len(y),
        "observed": float(y.mean()),
        "predicted": float(p.mean()),
        "brier": float(loss.mean()),
        "mae": float(abs(y - p).mean()),
        "logloss": float(log_loss(y, p, labels=[0, 1])),
        "ece": ece(y, p),
    }
    if len(np.unique(y)) == 2:
        result.update(
            auc=float(roc_auc_score(y, p)), ap=float(average_precision_score(y, p))
        )
    return result


# Optional context. Use only the intake region and a coarse physical grouping.
# Unknown region disables this path. Unspecified primary breed routes to R4.
AREAS = [
    [41326],
    [41401],
    [41327],
    [41336],
    [41330],
    [41332, 41324],
    [41325, 41380],
    [41367, 41335, 41361],
    [41415, 41345, 41342],
]


def context_inputs(d):
    region = np.select([d.State.isin(ids) for ids in AREAS], np.arange(1, 10), 0)
    assert region.min() > 0
    primary = np.select(
        [
            d.Breed1.isin(s)
            for s in [
                [299, 254, 306, 303],
                [266],
                [265],
                [264],
                [141, 109],
                [205, 179],
                [218, 128],
                [103, 189, 78],
                [285],
                [292],
                [243, 283],
                [247],
            ]
        ],
        np.arange(1, 13),
        0,
    )
    secondary = np.select([d.Breed2.eq(307), d.Breed2.isin([266, 265, 264])], [1, 2], 0)
    colours = np.column_stack(
        [d[["Color1", "Color2", "Color3"]].eq(i).any(axis=1) for i in range(1, 8)]
    ).astype(int)
    return region, primary, secondary, colours @ 2 ** np.arange(7)


def local_design(d):
    x = extended(d)
    area, primary, secondary, mask = context_inputs(d)
    a = d.Age.to_numpy()[:, None]
    dog = x[:, 1:2]
    u = np.hstack([a == i for i in range(7)] + [a >= 24, a >= 36, a >= 60, a >= 84])
    traits = x[:, 5:10]
    return np.column_stack(
        [
            x,
            u,
            u * dog,
            traits * dog,
            traits * x[:, :1] / 3,
            traits * x[:, 11:12],
            (a == 0) * x[:, 11:12],
            (a == 1) * x[:, 11:12],
            np.eye(9)[area - 1],
            primary == 1,
            np.eye(13)[primary, 2:] * 0.6,
            np.eye(3)[secondary, 1:] * 0.7,
            np.column_stack([d.Quantity == i for i in [2, 3, 4]]) * 0.65,
            ((mask[:, None] >> np.arange(7)) & 1) * 0.65,
        ]
    )


def local_fit(x, y):
    # Penalised Newton iterations with an unpenalised intercept.
    design = np.column_stack([np.ones(len(x)), x])
    prior = np.diag([0] + [4] * x.shape[1])
    beta = np.zeros(design.shape[1])
    for _ in range(20):
        p = 1 / (1 + np.exp(-design @ beta))
        step = np.linalg.solve(
            (design.T * (p * (1 - p))) @ design + prior,
            design.T @ (p - y) + prior @ beta,
        )
        beta -= step
        if abs(step).max() < 1e-8:
            break
    else:
        raise ValueError("Newton convergence")
    # Per-block scales preserve small effects in the added terms.
    center = x.mean(0).round(6)
    blocks = [0, 11, 19, 31, 42, 53, 58, 63, 70, 79, 80, 91, 93, 96, 103]
    q = []
    scales = []
    for i, j in itertools.pairwise(blocks):
        w = beta[1 + i : 1 + j]
        s = max(float(abs(w).max()), 1e-10) / 127
        q.extend(np.rint(w / s).astype(int).tolist())
        scales.append(s)
    return {
        "center": center.tolist(),
        "q": q,
        "blocks": blocks,
        "scales": scales,
        "bias": float(beta[0] + center @ beta[1:]),
    }


def local_raw(m, x):
    w = np.repeat(m["scales"], np.diff(m["blocks"])) * m["q"]
    return (x - m["center"]) @ w + m["bias"]


def local_prob(m, x):
    return 1 / (1 + np.exp(-calibrate(local_raw(m, x), m["cal"])))


def local_learn(d, x, y):
    z = np.full(len(y), np.nan)
    for tr, va, _ in folds_for(d):
        z[va] = local_raw(local_fit(x[tr], y[tr]), x[va])
    assert np.isfinite(z).all()
    m = local_fit(x, y)
    m["cal"] = correction(z, y).tolist()
    return m


def yield_stats(y, p):
    mask = p >= np.quantile(p, 0.8)
    return {
        "n": int(mask.sum()),
        "hits": int(y[mask].sum()),
        "precision": float(y[mask].mean()),
        "recall": float(y[mask].sum() / y.sum()),
    }


def local_cv(d, old, basic):
    x = local_design(d)
    y = d.AdoptionSpeed.eq(4).to_numpy(int)
    g = pd.factorize(d.RescuerID)[0]
    p, control, uncal = np.full((3, len(d)), np.nan)
    rng = np.random.default_rng(SEED + 5)
    checks = []
    for tr, va, n in folds_for(d):
        model = local_learn(d.iloc[tr], x[tr], y[tr])
        p[va] = local_prob(model, x[va])
        uncal[va] = 1 / (1 + np.exp(-local_raw(model, x[va])))
        null = local_learn(d.iloc[tr], x[tr], rng.permutation(y[tr]))
        control[va] = local_prob(null, x[va])
        checks.append(
            dict(purged=n, overlap=0, cal=model["cal"], **stats(y[va], p[va]))
        )
    assert np.isfinite([p, control, uncal]).all()
    route = rng.integers(0, 3, g.max() + 1)[g]
    masks = {
        "senior": d.Age >= 84,
        "high": p >= 0.6,
        "R4_high": old >= 0.6,
        "cat": d.Type == 2,
        "dog": d.Type == 1,
    }
    masks.update({"area_" + str(i): context_inputs(d)[0] == i for i in range(1, 10)})
    return {
        "folds": checks,
        "model": stats(y, p),
        "uncalibrated": stats(y, uncal),
        "shuffle": stats(y, control),
        "paired_vs_R4": paired(y, old, p, g),
        "top": yield_stats(y, p),
        "top_R4": yield_stats(y, old),
        "mixed": stats(y, np.choose(route, [basic, old, p])),
        "bins": calibration(y, p),
        "slices": {
            k: {"local": stats(y[m], p[m]), "R4": stats(y[m], old[m])}
            for k, m in masks.items()
        },
    }


def evaluate(d):
    x = extended(d)
    y = (d.AdoptionSpeed == 4).to_numpy(int)
    groups = pd.factorize(d.RescuerID)[0]
    rng = np.random.default_rng(SEED)
    seen = np.zeros(len(y), int)
    pred = {
        key: np.full(len(d), np.nan)
        for key in (
            "prevalence",
            "age_species",
            "six_field",
            "uncalibrated",
            "float",
            "int8",
            "permutation",
        )
    }
    audit = []
    for k, (tr, va, purged) in enumerate(folds_for(d)):
        overlap = len(set(groups[tr]) & set(groups[va]))
        if overlap or any(len(np.unique(y[m])) < 2 for m in (tr, va)):
            raise ValueError("Invalid grouped split")
        pred["prevalence"][va] = y[tr].mean()
        pred["age_species"][va] = fit(x[tr, :2], y[tr]).predict_proba(x[va, :2])[:, 1]
        seen[va] += 1
        base = x[tr, :11]
        pred["six_field"][va] = infer(quantize(fit(base, y[tr]), base), x[va, :11])
        m, lr, checks = learn(d.iloc[tr], x[tr], y[tr])
        pred["float"][va] = 1 / (
            1 + np.exp(-calibrate(lr.decision_function(x[va]), m["cal"]))
        )
        pred["uncalibrated"][va] = 1 / (1 + np.exp(-raw(m, x[va])))
        pred["int8"][va] = infer(m, x[va])
        # Training labels only, including the inner calibration step.
        control, _, _ = learn(d.iloc[tr], x[tr], rng.permutation(y[tr]))
        pred["permutation"][va] = infer(control, x[va])
        audit.append(
            dict(
                fold=k,
                inner=checks,
                calibration=m["cal"],
                six_field=stats(y[va], pred["six_field"][va]),
                overlap=overlap,
                train=len(tr),
                purged=purged,
                rescuers=len(set(groups[va])),
                baseline=stats(y[va], pred["prevalence"][va]),
                **stats(y[va], pred["int8"][va]),
            )
        )
    if not (seen == 1).all() or not all(np.isfinite(v).all() for v in pred.values()):
        raise ValueError("Incomplete out-of-fold predictions")
    p = pred["int8"]
    bins = calibration(y, p)
    counts = np.bincount(groups)
    # Paired cluster bootstrap of fixed OOF losses. Does not refit models.
    loss = (y - p) ** 2 - (y - pred["prevalence"]) ** 2
    totals = np.bincount(groups, weights=loss)
    deltas = []
    for _ in range(500):
        ix = rng.integers(len(counts), size=len(counts))
        deltas.append(totals[ix].sum() / counts[ix].sum())
    slices = {
        "high_score": p >= 0.6,
        "broad": x[:, 11] == 1,
        "specific_or_unspecified": x[:, 11] == 0,
        "group": d.Quantity > 1,
        "cat": d.Type == 2,
        "dog": d.Type == 1,
        "senior": d.Age >= 84,
        "kitten_puppy": d.Age < 3,
        "unwell": d.Health > 1,
        "female": d.Gender == 2,
        "male": d.Gender == 1,
        "top_fifth": p >= np.quantile(p, 0.8),
    }
    return {
        "rows": len(y),
        "local": local_cv(d, p, pred["six_field"]),
        "paired_vs_six": {
            k: v
            for k, v in paired(y, pred["six_field"], p, groups).items()
            if k in ("auc", "brier", "ece")
        },
        "six_field_bins": calibration(y, pred["six_field"]),
        "six_field_slices": {
            k: stats(y[mask], pred["six_field"][mask])
            for k, mask in {
                "top_fifth": pred["six_field"] >= np.quantile(pred["six_field"], 0.8),
                "senior": d.Age >= 84,
            }.items()
        },
        "groups": len(counts),
        "max_group": int(counts.max()),
        "grouping": "GroupKFold RescuerID + description purge",
        "baseline_bins": calibration(y, pred["prevalence"]),
        "models": {k: stats(y, v) for k, v in pred.items()},
        "folds": audit,
        "bins": bins,
        "slices": {k: stats(y[m], p[m]) for k, m in slices.items() if m.sum() >= 10},
        "brier_delta_ci": np.quantile(deltas, [0.025, 0.975]).tolist(),
        "ece": sum(b["n"] * abs(b["observed"] - b["predicted"]) for b in bins) / len(y),
        "max_oof_quant_error": float(np.max(abs(p - pred["float"]))),
    }


def regression(y, p):
    return {
        "rmse": float(np.sqrt(np.mean((y - p) ** 2))),
        "mae": float(np.abs(y - p).mean()),
        "r2": float(r2_score(y, p)),
    }


def photo_pack(lr):
    scale = max(float(abs(lr.coef_).max()), 1e-12) / 127
    return {
        "flags": FLAGS,
        "bias": float(lr.intercept_),
        "scale": scale,
        "q": np.rint(lr.coef_ / scale).astype(np.int8).tolist(),
    }


def photo_infer(model, x):
    return np.clip(
        model["bias"] + np.asarray(x) @ np.asarray(model["q"]) * model["scale"], 1, 100
    )


def photo_analysis(p):
    x = p[FLAGS].to_numpy(float)
    y = p.Pawpularity.to_numpy(float)
    groups = np.unique(x, axis=0, return_inverse=True)[1].ravel()
    report = {"rows": len(y), "patterns": len(set(groups))}
    for mode, folds in [
        ("primary", KFold(5, shuffle=True, random_state=SEED).split(x)),
        ("pattern_stress", GroupKFold(5).split(x, groups=groups)),
    ]:
        pred = np.full(len(y), np.nan)
        baseline = pred.copy()
        floats = pred.copy()
        audit = []
        for tr, va in folds:
            if mode == "pattern_stress":
                assert not set(groups[tr]) & set(groups[va])
            lr = Ridge(alpha=10).fit(x[tr], y[tr])
            baseline[va] = y[tr].mean()
            floats[va] = lr.predict(x[va])
            pred[va] = photo_infer(photo_pack(lr), x[va])
            audit.append(
                {
                    "n": len(va),
                    "baseline": regression(y[va], baseline[va]),
                    **regression(y[va], pred[va]),
                }
            )
        report[mode] = {
            "folds": audit,
            "baseline": regression(y, baseline),
            "float": regression(y, floats),
            "int8": regression(y, pred),
        }
    lr = Ridge(alpha=10).fit(x, y)
    model = photo_pack(lr)
    rng = np.random.default_rng(SEED)
    draws = []
    for _ in range(400):
        ix = rng.integers(len(y), size=len(y))
        draws.append(Ridge(alpha=10).fit(x[ix], y[ix]).coef_)
    report["effects"] = {}
    for name, direction in [("Eyes", 1), ("Near", 1), ("Blur", -1), ("Occlusion", -1)]:
        j = FLAGS.index(name)
        report["effects"][name] = {
            "on": int(x[:, j].sum()),
            "delta": float(direction * lr.coef_[j]),
            "ci": np.quantile(
                np.array(draws)[:, j] * direction, [0.025, 0.975]
            ).tolist(),
            "edge": float(direction * model["q"][j] * model["scale"]),
        }
    return model, report


def sandbox(d):
    # No real financial or abuse labels. Inputs below describe a stress scenario.
    text = d.Description.fillna("")
    lengths = text.str.findall("[a-zA-Z0-9]+").str.len().to_numpy()
    numeric = text.str.contains(r"(?<![a-zA-Z0-9_])[0-9]+(?![a-zA-Z0-9_])").to_numpy()
    q = np.quantile(lengths, [0.25, 0.5, 0.75]).tolist()
    rng = np.random.default_rng(SEED)
    n = len(d)
    gaps = rng.choice([4, 10, 20, 39, 75, 120], size=n)
    interest = -2.2 + 0.25 * numeric + 0.3 * ((lengths >= 26) & (lengths <= 100))
    draw = rng.random(n)
    plans = {}
    for elasticity in (0.025, 0.1):
        for cap in [5, 15, 35]:
            ask = np.minimum(gaps, cap)
            prob = 1 / (1 + np.exp(-(interest - elasticity * (ask - 5))))
            paid = draw < prob
            plans[f"{elasticity}/{cap}"] = {
                "rate": float(paid.mean()),
                "rm_per_visit": float((paid * ask).mean()),
            }
    bot = rng.random(n) < 0.12
    dist = rng.binomial(64, np.where(bot, 0.065, 0.44))
    attempts = rng.poisson(np.where(bot, 4, 0.6))
    reject = (dist <= 4) | (attempts >= 5)
    abuse = {
        "events": n,
        "bots": int(bot.sum()),
        "tp": int((bot & reject).sum()),
        "fp": int((~bot & reject).sum()),
        "recall": float(reject[bot].mean()),
        "fpr": float(reject[~bot].mean()),
    }
    text_stats = {
        "blank": int(text.str.strip().eq("").sum()),
        "word_quartiles": q,
        "number_fraction": float(numeric.mean()),
    }
    return {
        "synthetic_scenarios": plans,
        "synthetic_guard": abuse,
        "observed_text": text_stats,
    }, {"q25": q[0], "median": q[1], "q75": q[2]}


def visual(rgb, aspect):
    # 64-square whole frame. Dimensions normalised, no metadata or text.
    red, green, blue = rgb.astype(float).transpose(2, 0, 1) / 255
    l = 0.299 * red + 0.587 * green + 0.114 * blue
    sat = (rgb.max(2) - rgb.min(2)) / 255
    warm = red - blue
    g = green - (red + blue) * 0.5
    a = l[1:-1, 1:-1]
    dx = np.abs(l[1:-1, 2:] - a)
    dy = np.abs(l[2:, 1:-1] - a)
    lap = np.abs(l[1:-1, :-2] + l[1:-1, 2:] + l[:-2, 1:-1] + l[2:, 1:-1] - 4 * a)
    mid = lap[15:47, 15:47]
    edge = lap.mean()
    tile = l.reshape(8, 8, 8, 8).transpose(0, 2, 1, 3)
    local = tile.std((2, 3))
    center = l[16:48, 16:48]
    # Edge concentration is a framing proxy, not object detection.
    return np.array(
        [
            l.mean(),
            l.std(),
            edge,
            mid.mean() / (0.001 + edge),
            warm.mean(),
            np.log(aspect),
            sat.mean(),
            sat.std(),
            warm.std(),
            g.mean(),
            g.std(),
            (l < 0.1).mean(),
            (l > 0.9).mean(),
            (l < 0.035).mean(),
            (l > 0.965).mean(),
            dx.mean(),
            dy.mean(),
            lap.std(),
            (lap > 0.2).mean(),
            (lap < 0.01).mean(),
            center.mean() - l.mean(),
            center.std(),
            abs(center.mean() - l.mean()),
            local.mean(),
            local.std(),
            (local < 0.025).mean(),
            tile.mean((2, 3)).std(),
            abs(np.log(aspect)),
            abs(l.mean() - 0.5),
            float(abs(np.log(aspect)) < 0.02),
            abs(l[:32].mean() - l[32:].mean()),
            abs(l[:, :32].mean() - l[:, 32:].mean()),
            (abs(l - np.fliplr(l))).mean(),
            (abs(l - np.flipud(l))).mean(),
            sat[16:48, 16:48].mean() - sat.mean(),
            (sat < 0.05).mean(),
            (lap > 0.4).mean(),
            mid.std(),
            np.sqrt(np.mean(lap**2)),
            (l > 0.65).mean(),
            (l < 0.35).mean(),
            abs(aspect - 0.8) / (1 + aspect),
        ]
    )


def visual_data(p):
    import io

    from PIL import Image, ImageOps

    root = Path(p.attrs["images"])
    xs = []
    hashes = []
    digest = hashlib.sha256()
    for key in p.Id:
        data = (root / (key + ".jpg")).read_bytes()
        digest.update(hashlib.sha256(data).digest())
        with Image.open(io.BytesIO(data)) as file:
            file.draft("RGB", (96, 96))
            im = ImageOps.exif_transpose(file).convert("RGB")
            rgb = np.asarray(im.resize((64, 64), Image.Resampling.BOX))
            xs.append(visual(rgb, im.width / im.height))
            tiny = np.asarray(im.convert("L").resize((9, 8), Image.Resampling.BILINEAR))
            hashes.append(
                int.from_bytes(np.packbits(tiny[:, 1:] > tiny[:, :-1]).tobytes(), "big")
            )
    return np.array(xs), np.array(hashes, dtype=np.uint64), digest.hexdigest()


def visual_groups(h):
    # Connected components over dHash distances up to 5. Exhaustive comparisons.
    parent = list(range(len(h)))

    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    count = np.array([i.bit_count() for i in range(256)], np.uint8)
    for i in range(1, len(h)):
        diff = h[:i] ^ h[i]
        bits = (
            np.bitwise_count(diff)
            if hasattr(np, "bitwise_count")
            else count[diff.view(np.uint8).reshape(-1, 8)].sum(1)
        )
        for j in np.flatnonzero(bits <= 5):
            parent[root(i)] = root(int(j))
    return np.unique([root(i) for i in range(len(h))], return_inverse=True)[1]


def photo_fit(x, y):
    mu = x.mean(0)
    sd = np.maximum(0.001, x.std(0))
    z = np.clip((x - mu) / sd, -4, 4)
    design = np.column_stack([z, z * z])
    lr = Ridge(alpha=1800).fit(design, y)
    scale = float(np.max(abs(lr.coef_)) / 127)
    return {
        "mu": mu.round(8).tolist(),
        "sd": sd.round(8).tolist(),
        "scale": scale,
        "bias": float(lr.intercept_),
        "q": np.rint(lr.coef_ / scale).astype(int).tolist(),
    }


def visual_predict(m, x):
    z = np.clip((x - m["mu"]) / m["sd"], -4, 4)
    return np.clip(
        m["bias"] + np.column_stack([z, z * z]) @ m["q"] * m["scale"], 1, 100
    )


def coach_cv(p, data):
    x, h, digest = data
    assert len(x) == len(p) == 9912 and np.isfinite(x).all()
    g = visual_groups(h)
    y = p.Pawpularity.to_numpy(float)
    pred, base, shuf = np.full((3, len(y)), np.nan)
    rng = np.random.default_rng(SEED)
    folds = []
    for tr, va in GroupKFold(5).split(x, groups=g):
        assert not set(g[va]) & set(g[tr])
        pred[va] = visual_predict(photo_fit(x[tr], y[tr]), x[va])
        base[va] = y[tr].mean()
        shuf[va] = visual_predict(photo_fit(x[tr], rng.permutation(y[tr])), x[va])
        folds.append(
            dict(
                n=len(va),
                overlap=0,
                mean=regression(y[va], base[va])["rmse"],
                **regression(y[va], pred[va]),
            )
        )
    n = np.bincount(g)
    sums = np.column_stack(
        [np.bincount(g, weights=(y - a) ** 2) for a in (base, pred, shuf)]
    )
    draws = []
    for _ in range(2000):
        take = rng.integers(len(n), size=len(n))
        rmse = np.sqrt(sums[take].sum(0) / n[take].sum())
        draws.append(rmse[1:] - rmse[0])
    return photo_fit(x, y), {
        "rows": len(y),
        "groups": len(n),
        "max_group": int(n.max()),
        "image_digest": digest,
        "mean": regression(y, base),
        "model": regression(y, pred),
        "shuffle": regression(y, shuf),
        "folds": folds,
        "delta_rmse_ci95": np.quantile(draws, [0.025, 0.975], axis=0).T.tolist(),
    }


def train(d, photos, audit):
    with threadpool_limits(limits=1):
        report = evaluate(d)
        x = extended(d)
        y = d.AdoptionSpeed.eq(4).to_numpy(int)
        m, _, _ = learn(d, x, y)
        m["local"] = local_learn(d, local_design(d), y)
        m["features"] = FEATURES
        m["basic"] = quantize(fit(x[:, :11], y), x[:, :11])
        m["source"] = "PetFinder Adoption Prediction"
        report.update(audit)
        report["sha256"] = audit["hashes"]["adoption"]
        m["photo"], report["photo"] = photo_analysis(photos)
        report["sandbox"], m["story"] = sandbox(d)

        m["coach"], report["coach"] = coach_cv(photos, visual_data(photos))
        # Boundary probes only. No private training rows.
        probes = []
        for age in [0, 1, 2, 3, 5, 6, 7, 11, 12, 13, 30, 84, 255, 360]:
            for dog in [0, 1]:
                row = {
                    "Age": age,
                    "Type": 2 - dog,
                    "Gender": 3 if age == 84 else 1 + age % 2,
                    "Quantity": 3 if age == 84 else 1,
                    "MaturitySize": 1 + age % 3,
                    "Health": 1 + dog,
                }
                full = age not in (1, 255)
                if full:
                    row.update(
                        FurLength=1 + (age + dog) % 3,
                        Breed1=(307 if dog else 266)
                        if age % 2 == 0
                        else (141 if dog else 299),
                        Breed2=(141 if dog else 299) if age % 3 == 0 else 0,
                    )
                v = (extended if full else features)(pd.DataFrame([row]))[0]
                flags = (
                    np.eye(12, dtype=int)[len(probes)].tolist()
                    if len(probes) < 12
                    else [dog] * 12
                )
                probes.append(
                    {
                        "row": row,
                        "p": float(infer(m if full else m["basic"], v)),
                        "flags": flags,
                        "score": float(photo_infer(m["photo"], flags)),
                    }
                )
        return m, report, probes


def export(folder, m, report, probes):
    folder = Path(folder)
    folder.mkdir(exist_ok=True, parents=True)
    for key, value in [("weights", m), ("metrics", report), ("parity", probes)]:
        (folder / (key + ".json")).write_text(
            json.dumps(
                value,
                **(
                    {"separators": (",", ":"), "ensure_ascii": False}
                    if key == "weights"
                    else {"indent": 2}
                ),
                allow_nan=False,
            )
            + "\n"
        )
    path = folder / "weights.json"
    m = json.loads(path.read_text())
    for test in probes:
        full = "FurLength" in test["row"]
        v = (extended if full else features)(pd.DataFrame([test["row"]]))[0]
        assert abs(infer(m if full else m["basic"], v) - test["p"]) < 1e-12
        assert abs(photo_infer(m["photo"], test["flags"]) - test["score"]) < 1e-12
    return path.stat().st_size
