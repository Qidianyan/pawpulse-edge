"""Verify the serialized release without invoking any training code."""

import json
import math
import sys
from hashlib import sha256
from pathlib import Path

root = Path(__file__).resolve().parents[2]
src = root / "code/web/src"
materials = root / "materials"


def read(p):
    return json.loads(p.read_bytes())


def digest(p):
    return sha256(p.read_bytes()).hexdigest()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def verify(path):
    benchmark = read(materials / "benchmark.json")
    m = read(path)
    require(digest(path) == benchmark["weights_sha256"], "weight digest")
    require(len(m["q"]) == len(m["center"]) == len(m["features"]) == 31, "shape")
    require(len(m["basic"]["q"]) == len(m["basic"]["center"]) == 11, "basic shape")
    require(
        len(m["cal"]) == 3 and 1 + m["cal"][1] > 0 and 1 + sum(m["cal"][1:]) > 0,
        "calibration",
    )
    require(path.stat().st_size < 6144, "size")
    require(
        all(
            type(q) == int and abs(q) <= 127
            for q in m["q"] + m["photo"]["q"] + m["basic"]["q"]
        ),
        "quantization",
    )
    require(
        len(m["local"]["q"]) == len(m["local"]["center"]) == 103
        and len(m["coach"]["q"]) == 84
        and all(
            type(q) == int and abs(q) <= 127 for q in m["local"]["q"] + m["coach"]["q"]
        ),
        "context and photo models",
    )
    probes = read(src / "parity.json")
    require(len(probes) == 28, "probe count")
    for case in probes:
        r = case["row"]
        a = r["Age"]
        dog = r["Type"] == 1
        x = [
            math.log1p(a),
            dog,
            a < 3,
            a >= 12,
            dog * math.log1p(a),
            r["Gender"] == 2,
            r["MaturitySize"] == 1,
            r["MaturitySize"] >= 3,
            r["Health"] > 1,
            r["Gender"] == 3,
            math.log(r["Quantity"]),
        ]
        full = "FurLength" in r
        if full:
            b = r["Breed1"] in (264, 265, 266, 307)
            traits = [b, r["Breed2"] > 0, r["FurLength"] == 1, r["FurLength"] == 3]
            x += traits + [dog * t for t in traits]
            u, v, k = [math.log(max(1, (1 + a) / denom)) for denom in (3, 13, 7)]
            x += [
                u,
                v,
                dog * u,
                dog * v,
                b * v,
                b * x[0],
                dog * b * x[0],
                b * traits[2],
                dog * b * traits[2],
                r["Quantity"] > 1,
                k,
                dog * k,
            ]
        active = m if full else m["basic"]
        z = active["bias"] + sum(
            (v - c) * q * active["scale"]
            for v, c, q in zip(x, active["center"], active["q"], strict=True)
        )
        if full:
            shift, slope, tail = m["cal"]
            z = shift + (1 + slope + (tail if z > 0 else 0)) * z
        require(abs(1 / (1 + math.exp(-z)) - case["p"]) < 1e-12, "independent parity")
        photo = m["photo"]
        require(
            len(photo["flags"]) == len(photo["q"]) == len(case["flags"]) == 12,
            "photo schema",
        )
        value = (
            photo["bias"]
            + sum(v * q for v, q in zip(case["flags"], photo["q"])) * photo["scale"]
        )
        require(abs(value - case["score"]) < 1e-12, "photo parity")
    report = read(src / "metrics.json")
    require(
        report["rows"] == 14993
        and report["groups"] == 5595
        and report["photo"]["rows"] == 9912
        and len(report["folds"]) == 5,
        "reference corpus",
    )
    require(
        all(
            f["overlap"] == 0 and f["n"] + f["train"] + f["purged"] == report["rows"]
            for f in report["folds"]
        ),
        "split",
    )
    require(sum(f["n"] for f in report["folds"]) == report["rows"], "coverage")
    require(sum(f["rescuers"] for f in report["folds"]) == 5595, "rescuer coverage")
    for f in report["folds"]:
        require(
            len(f["inner"]) == 5
            and sum(i["n"] for i in f["inner"]) == f["train"]
            and all(
                i["overlap"] == 0 and i["train"] + i["purged"] + i["n"] == f["train"]
                for i in f["inner"]
            ),
            "inner split",
        )
    for name, delta in report["paired_vs_six"].items():
        actual = report["models"]["int8"][name] - report["models"]["six_field"][name]
        require(abs(actual - delta["delta"]) < 1e-10, "paired statistic")
    require(
        digest(src / "parity.json")
        in str(read(materials / "pawpulse_edge_ml_pipeline.ipynb")),
        "parity binding",
    )
    weighted = sum(f["n"] * f["brier"] for f in report["folds"]) / report["rows"]
    require(abs(weighted - report["models"]["int8"]["brier"]) < 1e-12, "fold losses")
    book = read(materials / "pawpulse_edge_ml_pipeline.ipynb")
    code = [c for c in book["cells"] if c["cell_type"] == "code"]
    require([c["execution_count"] for c in code] == list(range(1, 10)), "run all")
    outputs = "".join(
        "".join(o.get("text", []))
        for c in code
        for o in c["outputs"]
        if o["output_type"] == "stream"
    )
    require(
        digest(path) in outputs
        and all(h in outputs for h in report["hashes"].values())
        and digest(src / "metrics.json") in outputs,
        "notebook binding",
    )
    require(
        not any(o["output_type"] == "error" for c in code for o in c["outputs"]),
        "notebook errors",
    )
    corpus = read(materials / "corpus-check.json")
    require(
        corpus["rows"] == 14993
        and corpus["offline"]
        and max(corpus["six_max_abs"], corpus["extended_max_abs"]) < 1e-12,
        "corpus parity",
    )
    require(
        corpus["local_max_abs"] <= 1e-12
        and corpus["weights_sha256"] == digest(path)
        and corpus["photo_rgb_max_abs"] < 1e-10,
        "R5 parity",
    )
    for key in ("local", "coach"):
        r = report[key]
        require(
            len(r["folds"]) == 5 and all(f["overlap"] == 0 for f in r["folds"]),
            key + " split",
        )
        n = sum(f["n"] for f in r["folds"])
        if key == "local":
            require(
                n == 14993
                and abs(
                    sum(f["n"] * f["brier"] for f in r["folds"]) / n
                    - r["model"]["brier"]
                )
                < 1e-12,
                "context Brier",
            )
            for k in ("auc", "brier", "logloss", "ece"):
                require(
                    abs(
                        r["model"][k]
                        - report["models"]["int8"][k]
                        - r["paired_vs_R4"][k]["delta"]
                    )
                    < 1e-10,
                    k,
                )
        else:
            require(
                n == 9912
                and abs(
                    sum(f["n"] * f["rmse"] ** 2 for f in r["folds"]) / n
                    - r["model"]["rmse"] ** 2
                )
                < 1e-9,
                "photo RMSE",
            )
    offline = read(materials / "offline-qa.json")
    require(
        len(offline["runs"]) == 2
        and all(
            v["offline_reloads"] == 2
            and not v["errors"]
            and not v["overflow"]
            and not v["http_errors"]
            and not any(v["axe"].values())
            for v in offline["runs"]
        )
        and benchmark["dist"]["sw.js"] == offline["sw_sha256"],
        "offline",
    )
    stress = read(materials / "sensitivity.json")
    require(
        stress["rows_changing_fold"] > 0
        and all(
            abs(stress["original"]["extended"][k] - report["models"]["int8"][k]) < 1e-10
            for k in ("auc", "brier", "ece")
        ),
        "sensitivity binding",
    )
    require(
        "".join(code[0]["source"]).strip()
        == (root / "code/ml/pipeline.py").read_text().strip(),
        "pipeline source",
    )
    checks = read(materials / "browser-checks.json")
    require(
        len(checks["violations"]) == 26
        and not any(checks["violations"].values())
        and not checks["errors"],
        "browser",
    )
    require(read(materials / "interaction.json")["queue_reordered"], "outreach queue")
    cold = sum(r["bytes"] for r in benchmark["resources"])
    require(benchmark["cold_body_bytes"] == [cold] * 3, "cold payload")
    for row in benchmark["per_thousand"]:
        require(abs(row["pooled_USD"] - cold * row["loads"] * 3e-8) < 1e-10, "pricing")
    dist = src.parent / "dist"
    if dist.exists():
        require(
            {
                str(p.relative_to(dist)): digest(p)
                for p in dist.rglob("*")
                if p.is_file()
            }
            == benchmark["dist"],
            "dist digest",
        )
    print(
        "Verified independent scoring, folds, executed notebook, browser evidence and pricing"
    )


if __name__ == "__main__":
    verify(Path(sys.argv[1]) if len(sys.argv) > 1 else src / "weights.json")
