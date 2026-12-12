#!/usr/bin/env python3
"""Browser demo server (stdlib only, no login).

Run:  python3 demo/server.py          -> http://localhost:8765
      python3 demo/server.py 9000     -> custom port
"""

from __future__ import annotations

import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from bounty_radar.core import Criteria, rank_bounties
from bounty_radar.data import sample_bounties

INDEX = Path(__file__).with_name("index.html")


def scan(params: dict) -> dict:
    def one(name, default=""):
        return (params.get(name) or [default])[0]

    criteria = Criteria(
        min_prize=float(one("min_prize", "10") or 10),
        free_only=one("free_only", "1") == "1",
        category=one("category") or None,
        max_submissions=int(one("max_submissions")) if one("max_submissions") else None,
        limit=max(1, min(10, int(one("limit", "5") or 5))),
    )
    result = rank_bounties(sample_bounties(), criteria)

    def row(s, extra=None):
        b = dict(s.bounty)
        b.update(score=s.score, breakdown=s.breakdown)
        if extra:
            b.update(extra)
        return b

    return {
        "simulated": True,
        "scanned": result["scanned"],
        "total_matches": result["total_matches"],
        "matches": [row(s) for s in result["matches"]],
        "alternate": row(result["alternate"], {"failed": result["alternate"].failed})
        if result["alternate"]
        else None,
    }


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        url = urlparse(self.path)
        if url.path == "/api/scan":
            body = json.dumps(scan(parse_qs(url.query))).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
        elif url.path in ("/", "/index.html"):
            body = INDEX.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
        else:
            body = b"not found"
            self.send_response(404)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):  # keep the demo terminal clean
        pass


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8765
    print(f"Bounty Radar demo: http://localhost:{port}  (simulated data, Ctrl-C to stop)")
    ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()
