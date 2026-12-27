"""Check how well held-out JPEG estimates transfer to the actual browser upload path."""

import json
import sys
from hashlib import sha256
from pathlib import Path
from subprocess import check_output

from harness import MATERIALS, ROOT, browser

sys.path.insert(0, str(ROOT.parent / "ml"))
from pipeline import (
    SEED,
    GroupKFold,
    load,
    np,
    photo_fit,
    regression,
    threadpool_limits,
    visual_data,
    visual_groups,
    visual_predict,
)


def measure(photos):
    directory = Path(photos.attrs["images"])
    bundle = check_output(
        [
            "node_modules/.bin/esbuild",
            "src/bench-entry.ts",
            "--bundle",
            "--global-name=Edge",
        ],
        cwd=ROOT,
        text=True,
    )
    with browser() as (b, _):
        p = b.new_page()
        p.context.set_offline(True)
        p.set_content('<input type="file" multiple>')
        p.add_script_tag(content=bundle)
        rows = []
        for start in range(0, len(photos), 40):
            paths = [
                str(directory / (key + ".jpg"))
                for key in photos.Id.iloc[start : start + 40]
            ]
            p.locator("input").set_input_files(paths)
            values = p.evaluate("""async()=>{const rows=[]
              for(const file of document.querySelector("input").files){
                const image=new Image()
                image.src=await Edge.upload(file)
                await image.decode()
                const x=Edge.visual(Edge.draw(image,64,64).data(),image.naturalWidth/image.naturalHeight)
                rows.push([...x,Edge.photoGuide(x).score])
              }
              return rows
            }""")
            assert len(values) == len(paths)
            rows.extend(values)
            if start % 800 == 0:
                print("Offline uploads", len(rows), flush=True)
        return np.array(rows), b.version


def audit(photos, data, uploads, version):
    ref = json.loads((ROOT / "src/metrics.json").read_bytes())["coach"]
    weights = (ROOT / "src/weights.json").read_bytes()
    final = json.loads(weights)["coach"]
    x, h, digest = data
    assert digest == ref["image_digest"] and uploads.shape == (9912, 43)
    actual = uploads[:, :42]
    diff = float(np.max(np.abs(visual_predict(final, actual) - uploads[:, -1])))
    assert diff < 1e-12
    g = visual_groups(h)
    y = photos.Pawpularity.to_numpy(float)
    rng = np.random.default_rng(SEED)
    pred, base, control, original = np.full((4, len(g)), np.nan)
    folds = []
    for tr, va in GroupKFold(5).split(x, groups=g):
        assert not set(g[tr]) & set(g[va])
        m = photo_fit(x[tr], y[tr])
        original[va] = visual_predict(m, x[va])
        pred[va] = visual_predict(m, actual[va])
        base[va] = y[tr].mean()
        control[va] = visual_predict(
            photo_fit(x[tr], rng.permutation(y[tr])), actual[va]
        )
        folds.append(
            dict(
                n=len(va),
                overlap=0,
                mean=regression(y[va], base[va])["rmse"],
                **regression(y[va], pred[va]),
            )
        )
    assert abs(regression(y, original)["rmse"] - ref["model"]["rmse"]) < 1e-10
    n = np.bincount(g)
    sums = np.column_stack(
        [np.bincount(g, weights=(y - a) ** 2) for a in (base, pred, control)]
    )
    draws = []
    for _ in range(2000):
        take = rng.integers(len(n), size=len(n))
        rmse = np.sqrt(sums[take].sum(0) / n[take].sum())
        draws.append(rmse[1:] - rmse[0])
    report = {
        "rows": len(g),
        "groups": len(n),
        "offline": True,
        "chromium": version,
        "weights_sha256": sha256(weights).hexdigest(),
        "image_digest": digest,
        "shared_input_score_max_abs": diff,
        "mean": regression(y, base),
        "browser_input": regression(y, pred),
        "shuffle": regression(y, control),
        "folds": folds,
        "delta_rmse_ci95": np.quantile(draws, [0.025, 0.975], axis=0).T.tolist(),
    }
    (MATERIALS / "photo-check.json").write_text(
        json.dumps(report, indent=2, allow_nan=False) + "\n"
    )
    print(report["browser_input"], report["delta_rmse_ci95"])


if __name__ == "__main__":
    with threadpool_limits(limits=1):
        photos = load()[1]
        uploads, version = measure(photos)
        audit(photos, visual_data(photos), uploads, version)
