"""Serveur du MVP DARQA (bibliotheque standard Python uniquement).

Lancement : python app.py            -> http://127.0.0.1:8000
Variables : HOST (defaut 127.0.0.1), PORT (defaut 8000), DARQA_DISABLE_LLM=1 pour forcer le moteur a regles.
"""
from __future__ import annotations

import json
import os
import threading
import time
from collections import defaultdict, deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from darqa import __version__
from darqa.coach import analyze
from darqa.scan import scan

STATIC = Path(__file__).parent / "static"
MAX_BODY = 8 * 1024
RATE = {"/api/scan": (6, 60), "/api/message": (30, 60)}  # (requetes, fenetre en secondes) par IP
_hits: dict[tuple[str, str], deque] = defaultdict(deque)
_lock = threading.Lock()

SECURITY_HEADERS = {
    "Content-Security-Policy": "default-src 'self'; style-src 'self' 'unsafe-inline'; script-src 'self' 'unsafe-inline'; frame-ancestors 'none'",
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
    "Cache-Control": "no-store",
}


def allowed(ip: str, path: str) -> bool:
    limit, window = RATE[path]
    now = time.monotonic()
    with _lock:
        q = _hits[(ip, path)]
        while q and now - q[0] > window:
            q.popleft()
        if len(q) >= limit:
            return False
        q.append(now)
        return True


ASSET_TYPES = {".css": "text/css; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".svg": "image/svg+xml"}


def static_asset(path: str) -> tuple[bytes, str] | None:
    """Fichier de static/ servi sous /static/..., limite aux types listes et sans sortie du dossier."""
    rel = path[len("/static/"):]
    if not rel or "\\" in rel or rel.startswith("/") or any(part in ("", ".", "..") for part in rel.split("/")):
        return None
    root = STATIC.resolve()
    target = (root / rel).resolve()
    if root not in target.parents or target.suffix not in ASSET_TYPES or not target.is_file():
        return None
    return target.read_bytes(), ASSET_TYPES[target.suffix]


class Handler(BaseHTTPRequestHandler):
    server_version = f"Darqa/{__version__}"

    def log_message(self, fmt, *args):  # journal minimal, sans contenu des messages
        print(f"{self.address_string()} {self.command} {urlparse(self.path).path} {args[1] if len(args) > 1 else ''}")

    def _send(self, code: int, body: bytes, ctype: str):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        for k, v in SECURITY_HEADERS.items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def _json(self, code: int, obj):
        self._send(code, json.dumps(obj, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")

    def do_GET(self):
        url = urlparse(self.path)
        if url.path in ("/", "/index.html"):
            return self._send(200, (STATIC / "index.html").read_bytes(), "text/html; charset=utf-8")
        if url.path.startswith("/static/"):
            asset = static_asset(url.path)
            if asset is None:
                return self._json(404, {"error": "Introuvable"})
            return self._send(200, asset[0], asset[1])
        if url.path == "/api/health":
            return self._json(200, {"status": "ok", "version": __version__})
        if url.path == "/api/scan":
            if not allowed(self.client_address[0], url.path):
                return self._json(429, {"error": "Trop de requêtes, réessayez dans une minute."})
            domain = (parse_qs(url.query).get("domain") or [""])[0]
            try:
                return self._json(200, scan(domain))
            except ValueError as e:
                return self._json(400, {"error": str(e)})
            except Exception:
                return self._json(502, {"error": "Analyse impossible pour le moment (DNS ou réseau)."})
        self._json(404, {"error": "Introuvable"})

    def do_POST(self):
        url = urlparse(self.path)
        if url.path != "/api/message":
            return self._json(404, {"error": "Introuvable"})
        if not allowed(self.client_address[0], url.path):
            return self._json(429, {"error": "Trop de requêtes, réessayez dans une minute."})
        length = int(self.headers.get("Content-Length") or 0)
        if length <= 0 or length > MAX_BODY:
            return self._json(413, {"error": "Message vide ou trop long (8 Ko maximum)."})
        try:
            text = json.loads(self.rfile.read(length)).get("text", "")
        except (ValueError, AttributeError):
            return self._json(400, {"error": "JSON invalide"})
        if not isinstance(text, str) or not text.strip():
            return self._json(400, {"error": "Collez un message à analyser."})
        self._json(200, analyze(text))


def main():
    host = os.environ.get("HOST", "127.0.0.1")
    port = int(os.environ.get("PORT", "8000"))
    print(f"DARQA {__version__} : http://{host}:{port}")
    ThreadingHTTPServer((host, port), Handler).serve_forever()


if __name__ == "__main__":
    main()
