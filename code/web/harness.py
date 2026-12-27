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
    def log_message(self, *args):
        pass

    def do_GET(self):
        path = urlsplit(self.path).path
        file = (DIST / (path.lstrip("/") or "index.html")).resolve()
        if not file.is_relative_to(DIST) or not file.is_file():
            return self.send_error(404)
        body = file.read_bytes()
        self.send_response(200)
        self.send_header(
            "Content-Type", mimetypes.guess_type(file)[0] or "application/octet-stream"
        )
        self.send_header("Cache-Control", "public, max-age=600")
        if file.suffix in (".html", ".css", ".js") and "gzip" in self.headers.get(
            "Accept-Encoding", ""
        ):
            body = gzip.compress(body, compresslevel=6, mtime=0)
            self.send_header("Content-Encoding", "gzip")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


@contextmanager
def browser():
    assert (DIST / "index.html").exists()
    with HTTPServer(("127.0.0.1", 0), Static) as server, sync_playwright() as w:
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
                yield b, f"http://127.0.0.1:{server.server_port}/"
            finally:
                b.close()
        finally:
            server.shutdown()
            thread.join()
