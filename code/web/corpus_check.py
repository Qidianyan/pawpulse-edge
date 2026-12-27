"""Local parity check. Send numeric feature columns to an offline blank page only."""

import json
import sys
from subprocess import check_output

from harness import MATERIALS, ROOT, browser

sys.path.insert(0, str(ROOT.parent / "ml"))
from pipeline import extended, features, infer, load, np, threadpool_limits

bundle = check_output(
    ["node_modules/.bin/esbuild", "src/engine.ts", "--bundle", "--global-name=Edge"],
    cwd=ROOT,
    text=True,
)
with threadpool_limits(limits=1):
    d = load()[0]
    m = json.loads((ROOT / "src/weights.json").read_bytes())
    x = extended(d)
    expected = np.column_stack([infer(m, x), infer(m["basic"], features(d))])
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
                """rows=>rows.map(([species,age,gender,size,health,quantity,fur,broad,second])=>{
        const pet={age,cat:species===2,sex:["","Male","Female","Mixed"][gender],size,health,quantity}
        return [Edge.wait({...pet,fur,broad,second}).p, Edge.wait(pet).p]
        })""",
                part.tolist(),
            )
        )
    assert np.shape(actual) == expected.shape == (14993, 2)
    errors = np.abs(expected - actual).max(axis=0)
    assert np.all(errors < 1e-12)
    report = {
        "chromium": b.version,
        "rows": len(d),
        "extended_max_abs": float(errors[0]),
        "six_max_abs": float(errors[1]),
        "offline": True,
    }
    (MATERIALS / "corpus-check.json").write_text(json.dumps(report, indent=2) + "\n")
    print(report)
