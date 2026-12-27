"""Loopback-only gzip server for the actual Vite output."""

import gzip
import mimetypes
import threading
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent
DIST = ROOT / "dist"
MATERIALS = ROOT.parents[1] / "materials"


class Static(BaseHTTPRequestHandler):
    timeout = 1

    def log_message(self, *args):
        pass

    def do_GET(self):
        path = urlsplit(self.path).path
        if path.startswith("/pawpulse-edge/"):
            path = path[len("/pawpulse-edge") :]
        if getattr(self.server, "disconnected", False):
            self.server.denied.append(path)
            return self.send_error(503)
        file = (DIST / (path.lstrip("/") or "index.html")).resolve()
        if not file.is_relative_to(DIST) or not file.is_file():
            return self.send_error(404)
        body = file.read_bytes()
        self.send_response(200)
        self.send_header(
            "Content-Type", mimetypes.guess_type(file)[0] or "application/octet-stream"
        )
        self.send_header(
            "Cache-Control",
            "no-cache"
            if file.name in ("sw.js", "index.html")
            else "public, max-age=600",
        )
        if file.suffix in (".html", ".css", ".js") and "gzip" in self.headers.get(
            "Accept-Encoding", ""
        ):
            body = gzip.compress(body, compresslevel=6, mtime=0)
            self.send_header("Content-Encoding", "gzip")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)
        self.server.log.append(
            {"file": path, "bytes": len(body), "raw": file.stat().st_size}
        )


@contextmanager
def browser(*, server_info=False):
    assert (DIST / "index.html").exists()
    with HTTPServer(("127.0.0.1", 0), Static) as server, sync_playwright() as w:
        server.log = []
        server.denied = []
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            b = w.chromium.launch(
                args=[
                    "--disable-gpu",
                    "--renderer-process-limit=2",
                    "--num-raster-threads=1",
                    "--js-flags=--single-threaded",
                ]
            )
            try:
                base = f"http://127.0.0.1:{server.server_port}/"
                yield (b, base, server) if server_info else (b, base)
            finally:
                b.close()
        finally:
            server.shutdown()
            thread.join()
