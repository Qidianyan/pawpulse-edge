"""Measure real production interactions. Keep the inputs and browser state local."""

import json
from math import ceil

from harness import MATERIALS, ROOT, browser

with browser() as (b, base):
    context = b.new_context(
        viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True
    )
    page = context.new_page()
    page.set_default_timeout(20000)
    page.goto(base, wait_until="networkidle")

    def button(name):
        return page.get_by_role("button", name=name, exact=True)

    def add(name, age, gap):
        button("Add pet").tap()
        page.locator("dialog input[type=file]").set_input_files(
            ROOT / "public/luna.webp"
        )
        page.get_by_text("Photo ready").wait_for()
        page.get_by_label("Name", exact=True).fill(name)
        page.get_by_label("State / city").fill("Penang")
        page.get_by_label("Age in months").fill(str(age))
        page.get_by_label("Medical care", exact=True).fill(str(gap))
        button("Save profile").tap()
        page.get_by_text("Long-stay risk").wait_for()

    add("Young", 2, 10)
    add("Adult", 30, 40)

    def queue():
        return page.locator(".pets button").all_text_contents()

    assert queue() == ["Adult", "Young"]

    def timing(label, target):
        return button(label).evaluate(
            """async (btn,selector)=>{
            const start=performance.now()
            btn.click()
            await new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)))
            if(!document.querySelector(selector))throw Error("Expected DOM change")
            return performance.now()-start
        }""",
            target,
        )

    scores = []
    for i in range(35):
        label = "Young" if i % 2 == 0 else "Adult"
        duration = timing(label, ".studio .dial")
        assert page.locator(".caption h2").text_content() == label
        current = int(page.locator(".dial div").inner_text().replace("%", "").strip())
        assert current < 25 if label == "Young" else current >= 40, current
        if i >= 5:
            scores.append(duration)
    cards = []
    for i in range(35):
        duration = timing("Create fundraising card", "dialog[open] progress")
        if i >= 5:
            cards.append(duration)
        button("Close").tap()
    button("Adult").tap()
    button("Create fundraising card").tap()
    button("Set Medical care to RM 40").tap()
    button("Pledge").tap()
    button("Close").tap()
    assert queue() == ["Young", "Adult"]
    # Use real quota exhaustion in this disposable origin. No API interception.
    full = page.evaluate("""()=>{
       try{for(let i=0;i<70;i++)localStorage.setItem('fill'+i,'a'.repeat(100000))}
       catch(e){
          for(const size of [10000,1000,100,10,1]){
             try{for(let j=0;j<100;j++)localStorage.setItem('s'+size+'-'+j,'x'.repeat(size))}catch(e){}
          }
          return e.name
       }
    }""")
    assert full == "QuotaExceededError"
    button("Young").tap()
    button("Create fundraising card").tap()
    button("Pledge").tap()
    page.get_by_role("alert").wait_for()
    page.get_by_text("RM 10 still open").wait_for()
    context.close()

    def stats(x):
        a = sorted(x)
        return {
            "p50_ms": (a[14] + a[15]) / 2,
            "p95_ms": a[ceil(0.95 * len(a)) - 1],
            "ms": x,
        }

    report = {
        "chromium": b.version,
        "viewport": [390, 844],
        "switch": stats(scores),
        "card": stats(cards),
        "method": "DOM click to second animation frame; 5 warmups then 30 observations",
        "queue_reordered": True,
        "storage_quota": full,
    }
    (MATERIALS / "interaction.json").write_text(json.dumps(report, indent=2) + "\n")
    print(
        "mobile interaction",
        report["switch"]["p50_ms"],
        report["switch"]["p95_ms"],
        report["card"]["p50_ms"],
        report["card"]["p95_ms"],
        full,
    )
