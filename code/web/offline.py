"""Smoke test the packaged app under a Pages subpath and deny origin access."""

import hashlib
import json

from harness import DIST, MATERIALS, ROOT, browser
from PIL import Image


def run(b, url, server, width, height):
    server.disconnected = False
    server.denied = []
    c = b.new_context(
        viewport={"width": width, "height": height},
        has_touch=width < 500,
        is_mobile=width < 500,
    )
    p = c.new_page()
    p.set_default_timeout(25000)
    failures = []
    responses = []
    audits = {}
    c.on(
        "response", lambda r: responses.append(r) if r.url.startswith("http") else None
    )
    c.on("requestfailed", lambda q: failures.append(q.failure))
    p.on("pageerror", lambda exc: failures.append(type(exc).__name__))
    c.on(
        "console", lambda m: failures.append(m.text[:80]) if m.type == "error" else None
    )

    def check(view):
        p.evaluate("document.fonts.ready")
        assert p.evaluate(
            """()=>[document.documentElement,...document.querySelectorAll('dialog[open]')].every(n=>n.scrollWidth<=n.clientWidth+1)"""
        ), view
        if not p.evaluate("!!window.axe"):
            p.add_script_tag(path=ROOT / "node_modules/axe-core/axe.min.js")
        audits[view] = p.evaluate(
            """async()=> (await axe.run({runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']}})).violations.map(v=>[v.id,v.nodes.map(n=>n.target)])"""
        )
        print(width, view, audits[view], flush=True)

    def click(label):
        btn = p.get_by_role("button", name=label, exact=True)
        if width < 500:
            btn.tap()
        else:
            btn.click()

    assert p.goto(url).status == 200
    p.wait_for_function("!!navigator.serviceWorker.controller")
    p.get_by_text("Offline ready").wait_for()
    dev = c.new_cdp_session(p)
    install = dev.send("Page.getInstallabilityErrors")["installabilityErrors"]
    assert not install, install
    dev.detach()
    assets = p.evaluate(
        """async paths=>{
        const out={}
        for (const path of paths) {
            const r=await fetch("./"+path)
            out[path]=r.status
            await r.arrayBuffer()
        }
        return out
    }""",
        sorted(str(f.relative_to(DIST)) for f in DIST.rglob("*") if f.is_file()),
    )
    assert set(assets.values()) == {200}
    cache = p.evaluate(
        """async()=>{const c=await caches.open((await caches.keys())[0]);return Promise.all((await c.keys()).map(async r=>[new URL(r.url).pathname,(await c.match(r)).status]))}"""
    )
    expected = {
        "/pawpulse-edge/" + str(f.relative_to(DIST))
        for f in DIST.rglob("*")
        if f.is_file() and f.name not in ("sw.js", "NOTICE.txt")
    }
    assert set(dict(cache)) == expected and set(dict(cache).values()) == {200}
    assert p.evaluate("navigator.serviceWorker.controller.scriptURL") == url + "sw.js"
    manifest = p.evaluate(
        "async()=>await (await fetch('./manifest.webmanifest')).json()"
    )
    assert manifest["display"] == "standalone"
    for icon in manifest["icons"]:
        with Image.open(DIST / icon["src"]) as im:
            assert f"{im.width}x{im.height}" == icon["sizes"]
    p.locator(".practice summary").click()
    images = p.locator("img").evaluate_all(
        "async els=>Promise.all(els.map(async e=>{await e.decode();return [new URL(e.src).pathname,e.naturalWidth]}))"
    )
    assert len(images) == 2 and all(
        path == "/pawpulse-edge/kopi.webp" and w > 0 for path, w in images
    )
    click("Bahasa Melayu")
    check("home-ms")
    server.disconnected = True
    c.set_offline(True)

    def reload():
        r = p.reload(wait_until="networkidle")
        assert (
            r.status == 200
            and r.from_service_worker
            and not p.evaluate("navigator.onLine")
        )
        assert p.locator("html").get_attribute("lang") == "ms"

    reload()
    click("Mula dengan foto")
    p.locator("dialog input[type=file]").set_input_files(ROOT / "public/luna.webp")
    p.get_by_text("Foto sedia").wait_for()
    for label, value in [
        ("Nama", "Café"),
        ("Negeri / bandar", "Penang"),
        ("Umur dalam bulan", "30"),
        ("Rawatan perubatan", "60"),
        ("Vaksinasi", "15"),
    ]:
        p.get_by_label(label, exact=True).fill(value)
    for label, value in [
        ("Panjang bulu", "1"),
        ("Kumpulan baka utama", "1"),
        ("Baka kedua disenaraikan", "0"),
    ]:
        p.get_by_label(label).select_option(value)
    p.locator("dialog .more summary").click()
    p.get_by_label("Wilayah pendaftaran").select_option("3")
    p.get_by_label("Kategori utama iklan").select_option("2")
    p.get_by_label("Hitam", exact=True).check()
    check("intake-ms")
    click("Simpan profil")
    p.get_by_text("Anggaran setempat", exact=False).wait_for()
    score = p.locator(".dial div").text_content()
    guide = float(p.locator("[data-photo-score]").inner_text())
    assert 1 <= guide <= 100
    p.locator(".coach summary").click()
    check("studio-ms")
    p.evaluate("window.scrollTo({top:0, behavior:'instant'})")
    p.screenshot(
        path=MATERIALS / f"Studio-MS-{width}.png", full_page=True, animations="disabled"
    )
    click("English")
    assert p.locator(".dial div").text_content() == score
    click("How it’s scored")
    p.get_by_text("Context model", exact=False).wait_for()
    click("Close")
    click("Bahasa Melayu")
    click("Buat kad kutipan dana")
    p.get_by_label("RM untuk Rawatan perubatan", exact=True).fill("5")
    p.locator("form").filter(has_text="Rawatan perubatan").get_by_role(
        "button", name="Berikrar", exact=True
    ).click()
    p.get_by_text("RM 70 masih diperlukan").wait_for()
    check("pledge-ms")
    sizes = []
    for label, dim in zip(
        ["WhatsApp", "Instagram Story", "Cetak · A4"],
        [(1080, 1350), (1080, 1920), (2160, 3056)],
    ):
        with p.expect_download(timeout=45000) as event:
            click(label)
        with Image.open(event.value.path()) as im:
            im.load()
            assert im.format == "PNG" and im.size == dim
            assert im.convert("L").getextrema()[0] < 70
        sizes.append(dim)
        if width == 390:
            event.value.save_as(MATERIALS / event.value.suggested_filename)
    click("Batalkan ikrar")
    p.get_by_text("RM 75 masih diperlukan").wait_for()
    click("Tutup")
    reload()
    assert p.locator(".dial div").text_content() == score
    click("Cabaran")
    check("challenge-ms")
    click("Pas Jagaan")
    check("pass-ms")
    assert not failures and not any(audits.values()), (failures, audits)
    assert all(r.url.startswith(url) and r.status == 200 for r in responses)
    assert all(path == "/sw.js" for path in server.denied), server.denied
    c.close()
    return {
        "viewport": [width, height],
        "installability_errors": install,
        "online_assets": assets,
        "offline_reloads": 2,
        "offline_browser_sw_update_attempts": len(server.denied),
        "offline_origin_assets_served": 0,
        "cache": dict(cache),
        "kopi": images,
        "score": score,
        "photo_score": guide,
        "pledge_RM": [75, 70, 75],
        "poster_sizes": sizes,
        "axe": audits,
        "errors": failures,
        "http_errors": 0,
        "overflow": 0,
    }


with browser(server_info=True) as (b, base, server):
    runs = [
        run(b, base + "pawpulse-edge/", server, *pair)
        for pair in [(390, 844), (1440, 900)]
    ]
    (MATERIALS / "offline-qa.json").write_text(
        json.dumps(
            {
                "chromium": b.version,
                "subpath": "/pawpulse-edge/",
                "sw_sha256": hashlib.sha256((DIST / "sw.js").read_bytes()).hexdigest(),
                "runs": runs,
            },
            indent=2,
        )
        + "\n"
    )
