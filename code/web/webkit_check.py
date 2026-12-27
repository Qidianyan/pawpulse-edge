"""Second engine acceptance of the same static files in a mobile viewport."""

import json
import os
import threading
from http.server import HTTPServer

from harness import MATERIALS, ROOT, Static
from playwright.sync_api import sync_playwright


# WebKit may keep speculative connections idle on a single-worker server.
class ShortIdle(Static):
    timeout = 0.5


with HTTPServer(("127.0.0.1", 0), ShortIdle) as server, sync_playwright() as w:
    url = f"http://127.0.0.1:{server.server_port}/"
    b = w.webkit.launch(headless=True, executable_path=os.getenv("PAWPULSE_WEBKIT"))
    server.log = []
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        errors = []

        def create():
            page = b.new_page(
                viewport={"width": 375, "height": 812},
                is_mobile=True,
                has_touch=True,
                reduced_motion="reduce",
            )
            page.set_default_timeout(25000)
            page.set_default_navigation_timeout(20000)
            page.on("pageerror", lambda e: errors.append(type(e).__name__))
            page.on(
                "request",
                lambda r: (
                    errors.append("external")
                    if r.url.startswith("http") and not r.url.startswith(url)
                    else None
                ),
            )
            return page

        def tap(page, name):
            page.get_by_role("button", name=name, exact=True).tap()

        def fits(page):
            assert page.evaluate(
                """()=>[document.documentElement,...document.querySelectorAll('dialog[open]')].every(n=>n.scrollWidth<=n.clientWidth+1)"""
            )

        a = create()
        a.goto(url, wait_until="networkidle")
        fits(a)
        tap(a, "Add pet")
        a.locator("dialog input[type=file]").set_input_files(ROOT / "public/kopi.webp")
        a.get_by_text("Photo ready").wait_for()
        a.get_by_label("Name", exact=True).fill("Paws")
        a.get_by_label("State / city").fill("Penang")
        a.get_by_label("Species").select_option("Dog")
        a.get_by_label("Age in months").fill("2")
        a.get_by_label("Food", exact=True).fill("17")
        fits(a)
        tap(a, "Save profile")
        a.get_by_text("Long-stay risk").wait_for()
        fits(a)
        tap(a, "Create fundraising card")
        tap(a, "Copy campaign link")
        card = a.get_by_label("Campaign URL").input_value()
        visitor = create()
        visitor.goto(card, wait_until="domcontentloaded")
        visitor.get_by_text("Care for Paws").wait_for()
        fits(visitor)
        tap(visitor, "Set Food to RM 15")
        tap(visitor, "Pledge")
        code = visitor.get_by_label("Return code").input_value()
        a.get_by_label("Review a return code").fill(code)
        tap(a, "Accept intent")
        a.get_by_text("RM 2 still open").wait_for()
        a.reload(wait_until="networkidle")
        tap(a, "Create fundraising card")
        a.get_by_text("RM 2 still open").wait_for()
        tap(a, "Undo pledge")
        a.get_by_text("RM 17 still open").wait_for()
        tap(a, "Close")
        tap(a, "Paw Challenge")
        tap(a, "Check & enter")
        a.get_by_text("Challenge entered locally", exact=False).wait_for()
        tap(a, "Check & enter")
        a.get_by_text("Duplicate or similar", exact=False).wait_for()
        fits(a)
        assert not errors, errors
        summary = {
            "webkit": b.version,
            "viewport": [375, 812],
            "touch": True,
            "upload": True,
            "return_code": True,
            "reload": True,
            "undo": True,
            "duplicate_rejected": True,
            "errors": errors,
        }
        (MATERIALS / "webkit.json").write_text(json.dumps(summary, indent=2) + "\n")
        print(summary)
    finally:
        b.close()
        server.shutdown()
        thread.join()
