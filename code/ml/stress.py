"""Frozen R2 sensitivity checks, on the same corpus. No per-record exports."""

import json
from pathlib import Path

import numpy as np
from pipeline import (
    SEED,
    extended,
    fit,
    folds_for,
    infer,
    learn,
    load,
    quantize,
    stats,
    threadpool_limits,
)


def stress(d):
    x = extended(d)
    y = d.AdoptionSpeed.eq(4).to_numpy(int)
    # Rename whole groups with a random bijection to change ties in GroupKFold.
    # Largest groups still dominate assignments. Preserve every group boundary.
    codes, unique = np.unique(d.RescuerID.to_numpy(), return_inverse=True)
    rng = np.random.default_rng(SEED + 2)
    renamed = d.assign(RescuerID=rng.permutation(len(codes))[unique])
    complete = (rng.random(len(codes)) < 0.5)[unique] & d.Breed1.ne(0).to_numpy()
    out = {}
    for name, frame in [("original", d), ("retied", renamed)]:
        a, b = np.full((2, len(y)), np.nan)
        membership = np.full(len(y), -1)
        for i, (tr, va, _) in enumerate(folds_for(frame)):
            if (membership[va] != -1).any() or set(d.RescuerID.iloc[tr]) & set(
                d.RescuerID.iloc[va]
            ):
                raise ValueError("Split failure")
            membership[va] = i
            base = x[tr, :11]
            a[va] = infer(quantize(fit(base, y[tr]), base), x[va, :11])
            m, _, _ = learn(frame.iloc[tr], x[tr], y[tr])
            b[va] = infer(m, x[va])
        if (membership < 0).any():
            raise ValueError("Missing row")
        if name == "original":
            first = membership
        else:
            out["rows_changing_fold"] = int((membership != first).sum())
        out[name] = {
            "six": stats(y, a),
            "extended": stats(y, b),
            "route_unspecified_to_six": stats(y, np.where(d.Breed1.ne(0), b, a)),
            "synthetic_partial_coverage": stats(y, np.where(complete, b, a)),
            "synthetic_extended_rows": int(complete.sum()),
        }
    return out


if __name__ == "__main__":
    with threadpool_limits(limits=1):
        report = stress(load()[0])
    root = Path(__file__).resolve().parents[2]
    ref = json.loads((root / "code/web/src/metrics.json").read_bytes())
    for k in ("auc", "brier", "ece"):
        assert abs(report["original"]["extended"][k] - ref["models"]["int8"][k]) < 1e-10
    (root / "materials/sensitivity.json").write_text(
        json.dumps(report, indent=2, allow_nan=False) + "\n"
    )
    print("Changed fold", report["rows_changing_fold"])
    for label in ("original", "retied"):
        for key, v in report[label].items():
            print(
                label,
                key,
                [round(v[k], 6) for k in ["auc", "brier", "ece"]]
                if isinstance(v, dict)
                else v,
            )
