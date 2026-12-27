import json
from pathlib import Path

import numpy as np
import pytest
from pipeline import (
    FLAGS,
    calibrate,
    discover,
    export,
    extended,
    features,
    folds_for,
    infer,
    load,
    photo_infer,
    train,
    validate,
)

WEB = Path(__file__).parents[1] / "web/src"


@pytest.fixture(scope="module")
def data():
    return load()


@pytest.fixture(scope="module")
def result(data):
    return train(*data)


def test_identity(data):
    d, p, a = data
    assert len(d) == 14993 and len(p) == 9912 and d.RescuerID.nunique() == 5595
    assert d.AdoptionSpeed.eq(4).sum() == 4197 and "RescuerID" not in p
    assert a["hashes"] == json.loads((WEB / "metrics.json").read_bytes())["hashes"]
    assert a["maps"]["Breed1"]["unspecified"] == 5
    assert a["maps"]["State"]["mapped"] == len(d)
    assert d.StateName.nunique() == 14


def test_only_intake(data):
    d = data[0]
    minimal = d[["Type", "Age", "Health", "Gender", "MaturitySize", "Quantity"]]
    np.testing.assert_equal(features(d), features(minimal))
    assert features(d).shape == (14993, 11)


def test_purge(data):
    d = data[0]
    text = (
        d.Description.fillna("").str.casefold().str.replace(r"[\W_]+", "", regex=True)
    )
    seen = np.zeros(len(d), int)
    for (tr, va, n), (tr2, va2, _) in zip(
        folds_for(d), folds_for(d.assign(AdoptionSpeed=0))
    ):
        assert not set(d.RescuerID.iloc[tr]) & set(d.RescuerID.iloc[va])
        assert not (set(text.iloc[tr]) & set(text.iloc[va])) - {""}
        assert len(va) + len(tr) + n == len(d)
        np.testing.assert_equal(tr, tr2)
        np.testing.assert_equal(va, va2)
        seen[va] += 1
    assert (seen == 1).all()


def test_metrics(result):
    m, r, _ = result
    assert all(f["overlap"] == 0 for f in r["folds"])
    assert sum(f["n"] for f in r["bins"]) == 14993
    s = r["models"]
    assert s["int8"]["brier"] < s["age_species"]["brier"] < s["prevalence"]["brier"]
    assert r["brier_delta_ci"][1] < 0 and r["max_oof_quant_error"] < 0.01
    assert abs(s["permutation"]["auc"] - 0.5) < 0.05
    assert abs(s["int8"]["logloss"] - s["float"]["logloss"]) < 0.001
    assert (
        len(m["q"]) == 31 and len(m["basic"]["q"]) == 11 and len(m["photo"]["q"]) == 12
    )


@pytest.mark.parametrize("mode", ["primary", "pattern_stress"])
def test_photo(result, mode):
    m, r, _ = result
    photo = r["photo"]
    assert photo["patterns"] == 272
    folds = photo[mode]["folds"]
    assert sum(f["n"] for f in folds) == 9912
    assert sum(f["rmse"] ** 2 * f["n"] for f in folds) / 9912 == pytest.approx(
        photo[mode]["int8"]["rmse"] ** 2
    )
    assert m["photo"]["flags"] == FLAGS
    for e in photo["effects"].values():
        assert e["ci"][0] <= e["delta"] <= e["ci"][1]
        assert abs(e["edge"] - e["delta"]) <= m["photo"]["scale"] / 2


def test_sandbox(result):
    s = result[1]["sandbox"]
    assert s["observed_text"]["blank"] == 13
    assert len(s["synthetic_scenarios"]) == 6
    g = s["synthetic_guard"]
    assert (
        g["tp"] / g["bots"] == g["recall"]
        and g["fp"] / (g["events"] - g["bots"]) == g["fpr"]
    )


def test_export(data, result, tmp_path):
    assert export(tmp_path, *result) < 6144
    app = json.loads((WEB / "weights.json").read_bytes())
    d, p, _ = data
    m = result[0]
    np.testing.assert_allclose(
        infer(app, extended(d)), infer(m, extended(d)), atol=1e-5
    )
    x = p[FLAGS].to_numpy()
    np.testing.assert_allclose(
        photo_infer(app["photo"], x), photo_infer(m["photo"], x), atol=1e-5
    )


@pytest.mark.parametrize(
    "field,value",
    [
        ("RescuerID", ""),
        ("PetID", "abc"),
        ("Age", -1),
        ("Quantity", 0),
        ("AdoptionSpeed", 5),
        ("Eyes", 2),
        ("Pawpularity", 101),
        ("Id", "abc"),
    ],
)
def test_reject(data, field, value):
    d, p, _ = data
    if field in p:
        p = p.assign(**{field: value})
    else:
        d = d.assign(**{field: value})
    with pytest.raises(ValueError):
        validate(d, p)


def test_missing_or_ambiguous(tmp_path):
    with pytest.raises(ValueError):
        discover(tmp_path)
    for i in range(2):
        path = tmp_path / str(i)
        path.mkdir()
        (path / "train.csv").write_text("AdoptionSpeed,RescuerID\n")
    with pytest.raises(ValueError):
        discover(tmp_path)


def test_no_raw_uploads(data):
    import importlib.util

    path = Path(__file__).parents[1] / "package_release.py"
    spec = importlib.util.spec_from_file_location("release_check", path)
    release = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(release)
    for name in (
        "data/records.txt",
        "renamed.csv",
        "nested.zip",
        "research/private.txt",
    ):
        with pytest.raises(ValueError):
            release.check_public({name: b""})
    d, p, _ = data
    if (release.ROOT / "data/official_kaggle").exists():
        for raw in [
            d.PetID.iloc[0],
            d.RescuerID.iloc[0],
            p.Id.iloc[0],
            d.Description.dropna().str.strip().loc[lambda s: s.str.len() > 100].iloc[0],
        ]:
            with pytest.raises(ValueError):
                release.check_public({"renamed.js": raw.encode()})


def test_r2_allowlist(data):
    d = data[0]
    cols = [
        "Type",
        "Age",
        "Health",
        "Gender",
        "MaturitySize",
        "Quantity",
        "FurLength",
        "Breed1",
        "Breed2",
    ]
    np.testing.assert_equal(extended(d), extended(d[cols]))
    assert extended(d).shape == (14993, 31)


def test_nested_isolation(data, result):
    d = data[0]
    for (tr, va, _), f in zip(folds_for(d), result[1]["folds"], strict=True):
        sub = d.iloc[tr]
        seen = np.zeros(len(tr), int)
        text = (
            sub.Description.fillna("")
            .str.casefold()
            .str.replace(r"[\W_]+", "", regex=True)
        )
        for (it, iv, n), row in zip(folds_for(sub), f["inner"], strict=True):
            assert not set(sub.RescuerID.iloc[it]) & set(sub.RescuerID.iloc[iv])
            assert not (set(text.iloc[it]) & set(text.iloc[iv])) - {""}
            assert not np.intersect1d(va, tr[np.r_[it, iv]]).size
            assert row == {"train": len(it), "purged": n, "n": len(iv), "overlap": 0}
            seen[iv] += 1
        assert (seen == 1).all()


def test_release_comparison(result):
    m, r, _ = result
    assert r["paired_vs_six"]["auc"]["ci95"][0] > 0
    assert r["paired_vs_six"]["brier"]["ci95"][1] < 0
    assert r["models"]["int8"]["ece"] < r["models"]["six_field"]["ece"]
    for key, v in r["paired_vs_six"].items():
        assert v["delta"] == pytest.approx(
            r["models"]["int8"][key] - r["models"]["six_field"][key]
        )
    for w in [m["cal"]] + [f["calibration"] for f in r["folds"]]:
        assert (np.diff(calibrate(np.linspace(-8, 8, 1001), w)) > 0).all()


def test_fallback(data, result):
    m, r, probes = result
    assert sum("FurLength" in c["row"] for c in probes) == 24
    assert r["models"]["six_field"]["brier"] == pytest.approx(0.18844, abs=0.00001)
    assert r["models"]["six_field"]["auc"] == pytest.approx(0.66515, abs=0.00001)
    assert np.isfinite(infer(m["basic"], features(data[0]))).all()


def test_context(data, result):
    from pipeline import local_design, local_prob

    d = data[0]
    w, r, _ = result
    X = local_design(d)
    np.testing.assert_equal(
        X,
        local_design(
            d[
                [
                    "Age",
                    "Type",
                    "Gender",
                    "MaturitySize",
                    "Health",
                    "Quantity",
                    "Breed1",
                    "Breed2",
                    "FurLength",
                    "State",
                    "Color1",
                    "Color2",
                    "Color3",
                ]
            ]
        ),
    )
    assert X.shape == (14993, 103)
    assert np.isfinite(local_prob(w["local"], X)).all()
    cv = r["local"]
    assert abs(cv["shuffle"]["auc"] - 0.5) < 0.05
    assert cv["paired_vs_R4"]["auc"]["ci95"][0] > 0
    assert cv["paired_vs_R4"]["brier"]["ci95"][1] < 0
    assert cv["paired_vs_R4"]["logloss"]["ci95"][1] < 0
    assert cv["slices"]["senior"]["local"]["n"] == 243
    assert cv["top"]["hits"] > cv["top_R4"]["hits"]


def test_coach(result):
    from pipeline import visual_groups

    h = np.array([0, 31, 1023, 2**64 - 1], dtype=np.uint64)
    g = visual_groups(h)
    assert g[0] == g[1] == g[2] and g[2] != g[3]
    r = result[1]["coach"]
    assert len(r["folds"]) == 5 and sum(f["n"] for f in r["folds"]) == 9912
    assert all(f["overlap"] == 0 for f in r["folds"])
    assert r["model"]["rmse"] < r["mean"]["rmse"]
