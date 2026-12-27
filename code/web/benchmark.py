"""Measure local cold traffic and warm inference using the shipped TS engine."""

import json
import platform
from hashlib import sha256
from subprocess import check_output

from harness import DIST, MATERIALS, ROOT, browser


def fingerprint(path):
    return sha256(path.read_bytes()).hexdigest()


def measure_load(p, url):
    p.goto(url, wait_until="networkidle")
    p.get_by_text("One photo. A clear way to help.").wait_for()
    p.evaluate("document.fonts.ready")
    rows = p.evaluate(
        """()=>[...performance.getEntriesByType("navigation"),...performance.getEntriesByType("resource")].filter(e=>e.name.startsWith(location.origin)&&!e.name.endsWith("favicon.ico")).map(e=>({file:new URL(e.name).pathname,bytes:e.encodedBodySize,raw:e.decodedBodySize,transfer:e.transferSize}))"""
    )
    assert len(rows) >= 6 and all(r["bytes"] > 0 for r in rows), rows
    assert all(
        (DIST / (r["file"][1:] or "index.html")).stat().st_size == r["raw"]
        for r in rows
    )
    return rows


bundle = check_output(
    [
        "node_modules/.bin/esbuild",
        "src/bench-entry.ts",
        "--bundle",
        "--minify",
        "--global-name=Edge",
    ],
    cwd=ROOT,
    text=True,
)
probes = json.loads((ROOT / "src/parity.json").read_text())
with browser(server_info=True) as (b, url, server):
    measurements = []
    for _ in range(3):
        page = b.new_page()
        server.log.clear()
        first = measure_load(page, url)
        page.wait_for_function("!!navigator.serviceWorker.controller")
        page.wait_for_timeout(500)
        rows = list(server.log)
        assert any(r["file"] == "/sw.js" for r in rows)
        measurements.append(sum(r["bytes"] for r in rows))
        page.close()
    assert len(set(measurements)) == 1, (measurements, rows)
    page = b.new_page()
    page.add_script_tag(content=bundle)
    result = page.evaluate(
        """tests=>{
      const cases=tests.map(({row:r})=>({age:r.Age,fur:r.FurLength,broad:+[264,265,266,307].includes(r.Breed1),second:+(r.Breed2>0),cat:r.Type===2,quantity:r.Quantity,sex:["","Male","Female","Mixed"][r.Gender],size:r.MaturitySize,health:r.Health}))
      let checksum=0,err=0
      const coeff=cases.map((c,i)=>{const v=Edge.wait(c).p;err=Math.max(err,Math.abs(v-tests[i].p),Math.abs(Edge.photoScore(tests[i].flags)-tests[i].score));return v})
      const rich=cases.map(c=>({...c,area:3,primary:2,other:0,coat:5,fur:1,broad:1,second:0}))
      const n=1400, raw=[]
      for(let i=0;i<120;i++){
         const t=performance.now()
         for(let j=0;j<n;j++) {const idx=(j+i)%cases.length;checksum+=Edge.wait(rich[idx]).p}
         const elapsed=performance.now()-t
         if(i>=20) raw.push(elapsed*1000/n)
      }
      const sorted=raw.slice().sort((a,b)=>a-b)
      return {unit:"context risk inference", max_error:err,checksum,runs_per_batch:n,warmup_batches:20,batch_mean_us:raw,p50_us:(sorted[49]+sorted[50])/2,p95_us:sorted[94],p99_us:sorted[98]}
    }""",
        probes,
    )
    assert result["max_error"] < 1e-12 and result["p50_us"] > 0
    # Time file read through decoded pixels. No file is sent over HTTP.
    page.goto(url, wait_until="networkidle")
    page.add_script_tag(content=bundle)
    page.evaluate("""()=>{
      const input=document.createElement('input')
      input.type='file';input.id='bench'; document.body.appendChild(input)
    }""")
    page.locator("#bench").set_input_files(ROOT / "public/luna.webp")
    images = page.evaluate("""async()=>{
       const times=[]
       for(let i=0;i<33;i++){
          const t=performance.now(),im=new Image()
          im.src=await Edge.upload(document.getElementById("bench").files[0])
          await im.decode()
          const stats=Edge.visual(Edge.draw(im,64,64).data(),im.width/im.height); if(!Number.isFinite(Edge.photoGuide(stats).score))throw Error()
          if(!stats.every(Number.isFinite)) throw Error()
          if(i>=3)times.push(performance.now()-t)
       }
       times.sort((a,b)=>a-b)
       return {p50_ms:(times[14]+times[15])/2,p95_ms:times[28],samples_ms:times}
    }""")
    assets = {
        str(f.relative_to(DIST)): fingerprint(f) for f in DIST.rglob("*") if f.is_file()
    }
    cost = []
    for count in [1, 6, 12]:
        gb = measurements[0] * 1000 * count / 1e9
        cost.append(
            {
                "loads": count,
                "GB": gb,
                "pooled_USD": gb * 0.03,
                "standalone_USD": max(1, gb * 0.03),
                "static_pages_USD": 0,
                "hosted_inference_USD": 0,
            }
        )
    report = {
        "platform": platform.system() + " " + platform.machine(),
        "chromium": b.version,
        "dist": assets,
        "weights_sha256": fingerprint(ROOT / "src/weights.json"),
        "cold_body_bytes": measurements,
        "resources": rows,
        "page_only_bytes": sum(r["bytes"] for r in first),
        "scoring": result,
        "image": images,
        "per_thousand": cost,
    }
    (MATERIALS / "benchmark.json").write_text(json.dumps(report, indent=2) + "\n")
    print(b.version, measurements, rows)
    print(
        result["p50_us"],
        result["p95_us"],
        result["p99_us"],
        images["p50_ms"],
        images["p95_ms"],
        cost,
    )
