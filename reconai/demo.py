"""Serve immutable demo responses. No file paths, queries or uploads from clients."""

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from .engine import compare
from .fixtures import CATEGORIES, generate
from .inputs import csv_bytes, parse


def assets():
    root = Path(__file__).with_name("web")
    routes = {}
    for name, mime in [
        ("index.html", "text/html"),
        ("app.js", "text/javascript"),
        ("app.css", "text/css"),
    ]:
        routes["/" if name == "index.html" else "/" + name] = (mime, (root / name).read_bytes())
    routes["/health"] = ("application/json", b'{"status":"ok"}')
    for domain in CATEGORIES:
        for clean in (False, True):
            key = f"{domain}-{'clean' if clean else 'incident'}"
            pair = generate(domain, clean=clean)
            report = compare(*(parse(csv_bytes(rows)) for rows in pair))
            routes[f"/api/reports/{key}"] = (
                "application/json",
                json.dumps(report, indent=2).encode(),
            )
    return routes


def server(port=8765, container=False):
    routes = assets()

    class Handler(BaseHTTPRequestHandler):
        timeout = 5

        def do_GET(self):
            if self.path not in routes:
                self.send_error(404)
                return
            mime, content = routes[self.path]
            self.send_response(200)
            self.send_header("Content-Type", mime + "; charset=utf-8")
            self.send_header("Content-Length", str(len(content)))
            self.send_header(
                "Content-Security-Policy",
                "default-src 'self'; base-uri 'none'; frame-ancestors 'none'; object-src 'none'",
            )
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(content)

    return ThreadingHTTPServer(("0.0.0.0" if container else "127.0.0.1", port), Handler)
