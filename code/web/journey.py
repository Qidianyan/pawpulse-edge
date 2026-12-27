"""Run from the web folder after building. No network dependency or checkout."""

import json

from harness import MATERIALS, ROOT, browser
from PIL import Image
from playwright.sync_api import expect

GALLERY = MATERIALS / "gallery"
GALLERY.mkdir(exist_ok=True)
WIDTHS = [320, 360, 390, 430, 768, 1024, 1280, 1440]
AXE = ROOT / "node_modules/axe-core/axe.min.js"
errors = []
audits = {}
with browser() as (b, base):

    def page(width):
        p = b.new_context(
            viewport={"width": width, "height": 1050},
            reduced_motion="reduce",
            has_touch=width < 700,
        ).new_page()
        p.set_default_timeout(20000)
        p.on("pageerror", lambda e: errors.append(type(e).__name__))
        p.on(
            "request",
            lambda r: (
                errors.append("external")
                if r.url.startswith("http") and not r.url.startswith(base)
                else None
            ),
        )
        return p

    def check(p, name, shot=None):
        p.evaluate("document.fonts.ready")
        for width in WIDTHS:
            p.set_viewport_size({"width": width, "height": 1050})
            overflow = p.evaluate(
                """()=>[document.documentElement,...document.querySelectorAll('dialog[open]')].filter(n=>n.scrollWidth>n.clientWidth+1).map(n=>[n.tagName,n.scrollWidth,n.clientWidth])"""
            )
            if overflow:
                errors.append([name, width, overflow])
            if width in [360, 1440]:
                if not p.evaluate("!!window.axe"):
                    p.add_script_tag(path=AXE)
                result = p.evaluate(
                    """async()=> (await axe.run({runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']}})).violations.map(v=>[v.id,v.nodes.map(n=>n.target)])"""
                )
                audits[name + str(width)] = result
                if result:
                    errors.append([name, width, result])
            if shot and width == 1440:
                capture(p, shot)
            if name == "studio" and width == 390:
                capture(p, "02-mobile")
        print(name, "issues", len(errors), flush=True)

    def capture(p, name):
        if not p.locator("dialog[open]").count():
            p.evaluate("window.scrollTo(0,0)")
        p.screenshot(
            path=GALLERY / (name + ".png"),
            full_page=not p.locator("dialog[open]").count(),
        )

    def press(name, p=None):
        (p or main).get_by_role("button", name=name, exact=True).click()

    def enter(p):
        press("Add pet", p)
        file = p.locator("dialog input[type=file]")
        file.set_input_files(
            {"name": "invalid.jpg", "mimeType": "image/jpeg", "buffer": b"bad"}
        )
        p.get_by_text("Try another", exact=False).wait_for()
        file.set_input_files(ROOT / "public/luna.webp")
        p.get_by_text("Photo ready").wait_for()
        p.get_by_label("Name", exact=True).fill("Café")
        p.get_by_label("State / city").fill("Penang")
        p.get_by_label("Age in months").fill("30")
        p.get_by_label("Fur length").select_option("1")
        p.get_by_label("Primary breed group").select_option("1")
        p.get_by_label("Second breed listed").select_option("0")
        p.get_by_label("Public story").fill(
            "Training exercise • Review a clinic plan before sharing this notice. Confirm all costs with the rescuer."
        )
        p.get_by_label("Medical care", exact=True).fill("39")

    main = page(1440)
    main.goto(base, wait_until="networkidle")
    check(main, "welcome", "00-cover")
    main.locator(".practice summary").click()
    slider = main.get_by_role("slider")
    before = main.locator(".case strong").inner_text()
    slider.press("End")
    assert before != main.locator(".case strong").inner_text()
    check(main, "practice")
    main.locator(".practice summary").click()
    enter(main)
    check(main, "editor")
    press("Save profile")
    main.get_by_text("Long-stay risk").wait_for()
    expect(main.get_by_text("Extended estimate", exact=False)).to_be_visible()
    flags = main.locator(".marks input")
    assert flags.count() == 12
    blur = main.get_by_label("Blur", exact=True)
    read = lambda: float(main.locator(".estimate strong").inner_text().split()[0])
    base_score = read()
    blur.check()
    assert abs(base_score - read() - 3.63) < 0.01
    main.get_by_text("Reset traits").click()
    assert base_score == read()
    check(main, "studio", "01-studio")
    press("How it’s scored")
    main.get_by_text("Baseline").wait_for()
    check(main, "explanation")
    main.keyboard.press("Escape")
    expect(main.get_by_role("button", name="How it’s scored")).to_be_focused()
    press("Create fundraising card")
    field = main.get_by_label("RM for Medical care", exact=True)
    field.fill("40")
    press("Pledge")
    expect(main.get_by_text("RM 39 still open")).to_be_visible()
    field.fill("5")
    press("Pledge")
    main.get_by_text("RM 34 still open").wait_for()
    check(main, "pledged", "03-pledge")
    press("Undo pledge")
    press("Copy campaign link")
    url = main.get_by_label("Campaign URL").input_value()
    with main.expect_download() as attachment:
        press("Download campaign file")
    body = attachment.value.path().read_bytes()
    assert body.decode() == url[url.index("#") :]
    q = page(320)
    q.set_viewport_size({"width": 320, "height": 568})
    q.goto(base)
    q.get_by_label("Open campaign file").set_input_files(
        {"name": "campaign.pawpulse", "mimeType": "text/plain", "buffer": body}
    )
    q.get_by_text("Care for Café").wait_for()
    press("Close", q)
    q.goto(url)
    q.get_by_text("Care for Café").wait_for()
    assert (
        q.locator("dialog img").evaluate(
            "async el=>{await el.decode();return el.naturalWidth}"
        )
        > 0
    )
    assert (
        q.locator("dialog a").get_attribute("href")
        == "https://www.spca.org.my/donation-form/"
    )
    q.get_by_role("button", name="Set Medical care to RM 15").tap()
    q.get_by_role("button", name="Pledge", exact=True).tap()
    code = q.get_by_label("Return code").input_value()
    check(q, "recipient")
    review = main.get_by_label("Review a return code")
    review.fill(code)
    press("Accept intent")
    main.get_by_text("RM 24 still open").wait_for()
    review.fill(code)
    main.get_by_text("Already recorded.").wait_for()
    main.get_by_text("Already recorded.").scroll_into_view_if_needed()
    capture(main, "07-return")
    main.locator("dialog summary").click()
    with main.expect_download() as register:
        press("Export register CSV")
    csv = register.value.path().read_text()
    assert code.split(".")[2] in csv and "pending" in csv and "Café" not in csv

    def statement(text):
        main.get_by_label("Import statement CSV").set_input_files(
            {
                "name": "reconciliation.csv",
                "mimeType": "text/csv",
                "buffer": text.encode(),
            }
        )

    statement(csv.replace("pending", "settled").replace("MYR", "USD"))
    main.get_by_text("Check reference", exact=False).wait_for()
    main.get_by_text("Statement total · RM 0", exact=True).wait_for()
    statement(csv.replace("pending", "settled"))
    main.get_by_text("Statement total · RM 15").wait_for()
    expect(main.get_by_role("button", name="Undo pledge")).to_be_disabled()
    statement(csv.replace("pending", "settled"))
    main.get_by_text("No changes. Statement already applied.").wait_for()
    check(main, "reconciliation")
    q.goto(base + "#card=invalid")
    q.get_by_text("This campaign link is incomplete or invalid.").wait_for()
    q.close()
    main.reload(wait_until="networkidle")
    press("Edit profile")
    main.get_by_label("Medical care", exact=True).fill("10")
    press("Save profile")
    main.get_by_role("alert").wait_for()
    press("Close")
    press("Paw Challenge")
    press("Check & enter")
    main.get_by_text("Challenge entered locally", exact=False).wait_for()
    press("Vote")
    expect(main.get_by_role("button", name="Voted")).to_be_disabled()
    press("Check & enter")
    main.get_by_text("Duplicate or similar", exact=False).wait_for()
    check(main, "challenge", "04-challenge")
    press("Care Pass")
    main.locator("input[type=date]").fill("2027-01-16")
    press("Add to calendar")
    press("Add to calendar")
    main.get_by_text("This date is already listed.").wait_for()
    press("Reserve pass · $2.99")
    main.reload(wait_until="networkidle")
    press("Care Pass")
    main.get_by_text("Vaccination · 2027-01-16", exact=False).wait_for()
    expect(main.get_by_role("button", name="Pass reserved locally")).to_be_disabled()
    check(main, "care", "05-care")
    with main.expect_download() as appt:
        press("Export open dates")
    ics = appt.value.path().read_bytes()
    assert (
        b"DTSTART;VALUE=DATE:20270116" in ics
        and b"END:VCALENDAR\r\n" in ics
        and "Café".encode() not in ics
    )
    main.locator("input[type=checkbox]").check()
    expect(main.locator("input[type=checkbox]")).to_be_checked()
    main.reload(wait_until="networkidle")
    press("Care Pass")
    expect(main.locator("input[type=checkbox]")).to_be_checked()
    assert main.get_by_text("Export open dates").count() == 0
    with main.expect_download() as download:
        press("Export poster · 1600 × 2000")
    target = GALLERY / "06-poster.png"
    download.value.save_as(target)
    with Image.open(target) as im:
        assert im.size == (1600, 2000)
        lo, hi = im.crop((100, 180, 1450, 1200)).convert("L").getextrema()
        assert hi - lo > 80
    main.locator("header .status").click()
    main.locator("dialog select").select_option("12")
    main.locator("dialog").get_by_text("encoded bytes", exact=False).wait_for()
    check(main, "cost")
    press("Close")
    press("Shelter Studio")
    press("Create fundraising card")
    main.get_by_text("RM 24 still open").wait_for()
    stale = main.context.new_page()
    stale.goto(base, wait_until="networkidle")
    press("Create fundraising card", stale)
    press("Set Medical care to RM 24")
    press("Pledge")
    main.get_by_text("RM 0 still open").wait_for()
    press("Pledge", stale)
    stale.get_by_role("alert").wait_for()
    stale.close()
    main.locator("dialog summary").click()
    statement(csv.replace("pending", "refunded"))
    main.get_by_text("RM 15 still open").wait_for()
    press("Close")
    main.set_viewport_size({"width": 320, "height": 700})
    press("Edit profile")
    main.get_by_label("Name", exact=True).fill("猫" * 32)
    main.get_by_label("State / city").fill("X" * 40)
    main.get_by_label("Public story").fill("Y" * 700)
    press("Save profile")
    check(main, "longText")
    press("Create fundraising card")
    check(main, "longCard")
    press("Close")
    main.get_by_label("Open campaign file").set_input_files(
        {"name": "empty.pawpulse", "mimeType": "text/plain", "buffer": b""}
    )
    main.get_by_text("This campaign link is incomplete or invalid.").wait_for()
    press("Close")
    assert not errors, errors
    (MATERIALS / "browser-checks.json").write_text(
        json.dumps(
            {
                "chromium": b.version,
                "widths": WIDTHS,
                "axe": main.evaluate("axe.version"),
                "violations": audits,
                "errors": errors,
            },
            indent=2,
        )
    )
    print("Browser checks passed", b.version)
