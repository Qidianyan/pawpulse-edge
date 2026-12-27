"""Capture real browser states and scrolls. Edit timing, then add an English text track."""

import json
import os
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from harness import MATERIALS, ROOT, browser

FPS = 10
out = MATERIALS / "PawPulse-walkthrough.mp4"
srt = MATERIALS / "PawPulse-walkthrough.srt"


def clock(n):
    return f"00:{n // (60 * FPS):02}:{n // FPS % 60:02},{n % FPS * 100:03}"


with TemporaryDirectory() as tmp:
    folder = Path(tmp)
    segments = []
    frames = []
    with browser() as (b, url):
        a = b.new_page(viewport={"width": 1280, "height": 636}, reduced_motion="reduce")
        a.goto(url, wait_until="networkidle")
        p = a

        def button(name):
            return p.get_by_role("button", name=name, exact=True)

        def clip(message):
            segments.append((len(frames), message))

        def snap(n=1):
            path = folder / f"{len(frames):04d}.png"
            p.screenshot(path=path)
            frames.extend([path] * n)

        def press(name):
            button(name).click()

        def scroll(y, dialog=False, steps=9):
            selector = "dialog" if dialog else "html"
            target = p.locator(selector)
            start, end = target.evaluate(
                "(el,y)=>[el.scrollTop,Math.min(y,el.scrollHeight-el.clientHeight)]", y
            )
            for i in range(1, steps + 1):
                f = i / steps
                target.evaluate(
                    "(el,y)=>el.scrollTop=y",
                    start + (end - start) * f * f * (3 - 2 * f),
                )
                snap()

        def field(label):
            return p.get_by_label(label, exact=True)

        clip(
            "PawPulse Edge  /  Can one RM 39 bill be shared without losing track of promises?"
        )
        snap(26)
        press("Start with a photo")
        snap(8)
        p.locator("dialog input[type=file]").set_input_files(ROOT / "public/luna.webp")
        p.get_by_text("Photo ready").wait_for()
        clip("Start with a photo and intake facts. Café is a practice entry.")
        snap(12)
        field("Name").fill("Café")
        snap(8)
        field("State / city").fill("Penang")
        snap(8)
        field("Age in months").fill("30")
        clip(
            "Add coat and breed details if known. Missing facts keep the six-field model."
        )
        p.get_by_label("Fur length").select_option("1")
        p.get_by_label("Primary breed group").select_option("1")
        p.get_by_label("Second breed listed").select_option("0")
        snap(10)
        p.get_by_label("Fur length").evaluate("el=>el.scrollIntoView({block:'center'})")
        snap(32)
        field("Public story").fill(
            "Training exercise • Review a clinic plan before sharing this notice. Confirm all costs with the rescuer."
        )
        scroll(9999, True, 14)
        field("Medical care").fill("39")
        clip("The rescuer sets the expense. The model only guides outreach.")
        snap(28)
        press("Save profile")
        p.locator(".studio").wait_for()
        scroll_start = p.locator(".studio").evaluate("el=>el.offsetTop-18")
        p.evaluate("(y)=>window.scrollTo(0,y)", scroll_start)
        clip("The browser ranks open plans using 14,993 historical PetFinder listings.")
        snap(33)
        press("How it’s scored")
        clip("31 slopes, then calibration. Check the reasons. Never deny care.")
        snap(32)
        scroll(9999, True)
        clip(
            "Five rescuer-disjoint folds. AUC 0.718. Brier 0.1769 vs 0.1884 with six fields."
        )
        snap(42)
        press("Close")
        clip("Only 243 seniors. Their calibration error is higher. Keep human review.")
        snap(36)
        scroll(p.locator(".composition").evaluate("e=>e.offsetTop-12"))
        clip("Try twelve manual photo tags. The app recalculates locally.")
        field("Eyes").check()
        field("Near").check()
        field("Blur").check()
        snap(42)
        clip("Removing blur adds 3.63 model points. Extra views are unproven.")
        field("Blur").uncheck()
        snap(42)
        clip(
            "Across 9,912 photos, RMSE failed to beat the mean. Keep this exploratory."
        )
        snap(45)
        scroll(scroll_start)
        press("Create fundraising card")
        snap(15)
        clip("A RM 39 expense can be split into smaller commitments.")
        scroll(275, True)
        snap(24)
        press("Pledge")
        p.get_by_text("RM 34 still open").wait_for()
        scroll(0, True)
        clip("A RM 5 pledge leaves RM 34 open. No money has moved.")
        snap(40)
        scroll(680, True)
        press("Undo pledge")
        clip("Undo restores the balance. Share only public details with permission.")
        snap(24)
        press("Copy campaign link")
        link = field("Campaign URL").input_value()
        button("Download campaign file").scroll_into_view_if_needed()
        snap(26)
        recipient = b.new_page(
            viewport={"width": 1280, "height": 636}, reduced_motion="reduce"
        )
        p = recipient
        p.goto(link, wait_until="networkidle")
        p.get_by_text("Care for Café").wait_for()
        clip(
            "A second browser opens the snapshot. Links and files work without an account."
        )
        snap(40)
        scroll(260, True)
        press("Set Medical care to RM 15")
        snap(17)
        press("Pledge")
        code = p.get_by_label("Return code").input_value()
        clip("The supporter sends a return code for RM 15 to the organiser.")
        scroll(590, True)
        snap(40)
        p = a
        clip("The organiser reviews the amount and category before accepting.")
        field("Review a return code").fill(code)
        button("Accept intent").scroll_into_view_if_needed()
        snap(36)
        press("Accept intent")
        field("Review a return code").fill(code)
        p.get_by_text("Already recorded.").scroll_into_view_if_needed()
        clip("Reusing the same code is blocked. An intent is never a payment receipt.")
        snap(38)
        scroll(600, True)
        p.locator("summary").click()
        button("Export register CSV").scroll_into_view_if_needed()
        clip(
            "The shelter can match references to its own statement. No donor names required."
        )
        snap(42)
        with p.expect_download() as download:
            press("Export register CSV")
        statement = download.value.path().read_text().replace("pending", "settled")
        assert code.split(".")[2] in statement

        def reconcile(text):
            field("Import statement CSV").set_input_files(
                {"name": "sandbox.csv", "mimeType": "text/csv", "buffer": text.encode()}
            )

        reconcile(statement.replace("MYR", "USD"))
        p.get_by_text("Check reference", exact=False).scroll_into_view_if_needed()
        clip("A sandbox statement in the wrong currency is rejected.")
        snap(38)
        reconcile(statement)
        total = p.get_by_text("Statement total · RM 15")
        total.scroll_into_view_if_needed()
        clip(
            "A matching test row marks RM 15. The shelter must verify funds separately."
        )
        snap(41)
        reconcile(statement)
        p.get_by_text(
            "No changes. Statement already applied."
        ).scroll_into_view_if_needed()
        clip("Import the same file twice. The total stays at RM 15.")
        snap(35)
        scroll(9999, True)
        clip(
            "A separate link leads to SPCA Selangor’s general fund. No affiliation or credit here."
        )
        snap(43)
        press("Close")
        scroll(0)
        press("Paw Challenge")
        scroll(270)
        clip("A daily photo challenge invites a match. Votes and pledges stay local.")
        press("Check & enter")
        p.get_by_text("Challenge entered locally", exact=False).wait_for()
        snap(32)
        press("Vote")
        press("Check & enter")
        p.get_by_text("Duplicate or similar", exact=False).wait_for()
        clip("The same image is rejected. This browser cannot police other devices.")
        snap(42)
        scroll(0)
        press("Care Pass")
        scroll(285)
        clip(
            "The proposed USD 2.99 pass includes a calendar and poster. Both are free to try."
        )
        p.locator("input[type=date]").fill("2027-01-16")
        snap(26)
        press("Add to calendar")
        button("Export open dates").wait_for()
        snap(27)
        with p.expect_download() as d:
            press("Export poster · 1600 × 2000")
        d.value.save_as(folder / "poster.png")
        clip("Here is the actual 1600 × 2000 download. The pass has no live checkout.")
        p.goto((folder / "poster.png").as_uri())
        snap(42)
        p = b.new_page(viewport={"width": 1280, "height": 636}, reduced_motion="reduce")
        p.goto(url, wait_until="networkidle")
        press("On device")
        cold = json.loads((MATERIALS / "benchmark.json").read_text())[
            "cold_body_bytes"
        ][0]
        p.get_by_text(f"{cold:,} encoded bytes", exact=False).wait_for(timeout=4000)
        clip(
            "Six cold loads each for 1,000 users. Pooled traffic costs about five US cents."
        )
        snap(40)
        p.locator("dialog select").select_option("12")
        clip(
            "Double the traffic. Hosted inference still costs zero. Delivery is a projection."
        )
        snap(42)
        press("Close")
        p = a
        p.goto(url, wait_until="networkidle")
        scroll(335)
        clip("A pilot would track verified gifts after refunds per eligible visitor.")
        snap(42)
        recipient.close()
    assert len(frames) < 180 * FPS
    blocks = []
    for i, (start, line) in enumerate(segments):
        end = segments[i + 1][0] if i + 1 < len(segments) else len(frames)
        blocks.append(f"{i + 1}\n{clock(start)} --> {clock(end)}\n{line}\n")
    script = "\n".join(blocks)
    (folder / "notes.srt").write_text(script)
    for i, frame in enumerate(frames):
        os.link(frame, folder / f"frame-{i:05}.png")
    filters = "pad=1280:720:0:0:color=0x2B2027,subtitles=notes.srt:force_style='FontName=Arial,FontSize=13,PrimaryColour=&H00FFFFFF,Outline=0,Shadow=0,MarginV=14,MarginL=5,MarginR=5,Alignment=2'"
    subprocess.run(
        [
            "ffmpeg",
            "-loglevel",
            "error",
            "-threads",
            "1",
            "-framerate",
            str(FPS),
            "-i",
            "frame-%05d.png",
            "-filter_threads",
            "1",
            "-vf",
            filters,
            "-c:v",
            "libx264",
            "-threads",
            "2",
            "-preset",
            "veryfast",
            "-crf",
            "17",
            "-pix_fmt",
            "yuv420p",
            "-an",
            "-movflags",
            "+faststart",
            "walkthrough.mp4",
        ],
        cwd=folder,
        check=True,
    )
    out.write_bytes((folder / "walkthrough.mp4").read_bytes())
    srt.write_text(script)
    print(len(frames) / FPS, "seconds", len(segments), "captions")
