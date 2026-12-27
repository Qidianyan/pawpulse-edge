"""Local parity check. Send numeric feature columns to an offline blank page only."""

import json
import sys
from subprocess import check_output

from harness import MATERIALS, ROOT, browser

sys.path.insert(0, str(ROOT.parent / "ml"))
from pipeline import (
    context_inputs,
    extended,
    features,
    infer,
    load,
    local_design,
    local_prob,
    np,
    threadpool_limits,
    visual,
    visual_predict,
)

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
with threadpool_limits(limits=1):
    d = load()[0]
    m = json.loads((ROOT / "src/weights.json").read_bytes())
    x = extended(d)
    expected = np.column_stack(
        [
            infer(m, x),
            infer(m["basic"], features(d)),
            local_prob(m["local"], local_design(d)),
        ]
    )
    data = np.column_stack(
        [
            d.Type,
            d.Age,
            d.Gender,
            d.MaturitySize,
            d.Health,
            d.Quantity,
            d.FurLength,
            x[:, 11:13],
            *context_inputs(d),
        ]
    ).astype(int)
with browser() as (b, _):
    p = b.new_page()
    p.context.set_offline(True)
    p.add_script_tag(content=bundle)
    actual = []
    for part in np.array_split(data, 30):
        actual.extend(
            p.evaluate(
                """rows=>rows.map(([species,age,gender,size,health,quantity,fur,broad,second,area,primary,other,coat])=>{
        const pet={age,cat:species===2,sex:["","Male","Female","Mixed"][gender],size,health,quantity}
        return [Edge.wait({...pet,fur,broad,second}).p, Edge.wait(pet).p,Edge.wait({...pet,fur,broad,second,area,primary,other,coat}).p]
        })""",
                part.tolist(),
            )
        )
    assert np.shape(actual) == expected.shape == (14993, 3)
    errors = np.abs(expected - actual).max(axis=0)
    assert np.all(errors < 1e-12)
    rng = np.random.default_rng(42)
    delta = []
    for ratio in [0.5, 1, 1.75]:
        rgb = rng.integers(0, 256, (64, 64, 3), dtype=np.uint8)
        exp = visual(rgb, ratio)
        got = p.evaluate(
            """([bytes,ratio])=>{
        const rgba=new Uint8ClampedArray(4096*4)
        bytes.forEach((v,i)=>rgba[i+Math.floor(i/3)]=v)
        const x=Edge.visual(rgba,ratio)
        return [x,Edge.photoGuide(x).score]}""",
            [rgb.ravel().tolist(), ratio],
        )
        delta.extend(
            [
                max(abs(exp - got[0])),
                abs(float(visual_predict(m["coach"], exp[None])[0]) - got[1]),
            ]
        )
    assert max(delta) < 1e-10, delta
    report = {
        "weights_sha256": __import__("hashlib")
        .sha256((ROOT / "src/weights.json").read_bytes())
        .hexdigest(),
        "local_max_abs": float(errors[2]),
        "photo_rgb_probes": 3,
        "photo_rgb_max_abs": float(max(delta)),
        "chromium": b.version,
        "rows": len(d),
        "extended_max_abs": float(errors[0]),
        "six_max_abs": float(errors[1]),
        "offline": True,
    }
    (MATERIALS / "corpus-check.json").write_text(json.dumps(report, indent=2) + "\n")
    print(report)
