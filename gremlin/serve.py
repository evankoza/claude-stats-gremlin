#!/usr/bin/env python3
"""Local companion server for the Stats Dashboard Mocker.

Run it, open the printed URL, paint, and click **Apply** — the page POSTs your
drawing here and this server calls regen.py to render it onto your REAL dashboard.
No dependencies (Python 3 stdlib only). Everything stays on your machine.

    python gremlin/serve.py            # then open http://localhost:8765

Endpoints (same-origin, used by web/index.html):
    GET  /              -> the mocker page
    GET  /api/ping      -> {"ok": true}                (lets the page detect the server)
    POST /api/apply     -> render a painted config on the dashboard (pins it)
    POST /api/random    -> random wacky reroll (unpins any drawing)
    POST /api/clear     -> delete all fake data
"""
import json
import os
import shutil
import sys
import datetime
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import regen  # noqa: E402

WEB_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "web")
SANDBOX_FOLDER = regen.CWD_LABEL          # stats-gremlin-sandbox
CONFIG_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.json")
DEFAULT_LEVEL4 = 8000                     # contrast so a drawing beats real usage
PORT = int(os.environ.get("STATS_GREMLIN_PORT", "8765"))

_MIME = {".html": "text/html; charset=utf-8", ".js": "text/javascript",
         ".css": "text/css", ".json": "application/json", ".svg": "image/svg+xml",
         ".png": "image/png", ".ico": "image/x-icon"}


def _sandbox():
    return os.path.join(regen.claude_home(), "projects", SANDBOX_FOLDER)


def _save_summary(summary):
    summary["generated"] = datetime.datetime.now().isoformat(timespec="seconds")
    os.makedirs(regen.data_dir(), exist_ok=True)
    with open(os.path.join(regen.data_dir(), "last_run.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)
    return summary


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass  # quiet

    def _send(self, code, body, ctype="application/json"):
        data = body if isinstance(body, (bytes, bytearray)) else json.dumps(body).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    # ---- static files ----
    def do_GET(self):
        if self.path == "/api/ping":
            return self._send(200, {"ok": True, "sandbox": _sandbox()})
        rel = "index.html" if self.path in ("/", "") else self.path.lstrip("/").split("?")[0]
        target = os.path.normpath(os.path.join(WEB_DIR, rel))
        if not target.startswith(WEB_DIR) or not os.path.isfile(target):
            return self._send(404, {"error": "not found"})
        ext = os.path.splitext(target)[1].lower()
        with open(target, "rb") as f:
            self._send(200, f.read(), _MIME.get(ext, "application/octet-stream"))

    # ---- actions ----
    def do_POST(self):
        try:
            n = int(self.headers.get("Content-Length", 0))
            payload = json.loads(self.rfile.read(n) or b"{}") if n else {}
        except (ValueError, TypeError):
            return self._send(400, {"error": "bad JSON"})

        try:
            if self.path == "/api/apply":
                if not payload.get("grid"):
                    return self._send(400, {"error": "config has no grid"})
                sandbox = _sandbox()
                regen.wipe(sandbox)
                summary = regen.render_drawing(sandbox, payload, DEFAULT_LEVEL4)
                with open(CONFIG_PATH, "w", encoding="utf-8") as f:  # pin for nightly
                    json.dump(payload, f, indent=2)
                summary["pinned_config"] = CONFIG_PATH
                return self._send(200, _save_summary(summary))

            if self.path == "/api/random":
                sandbox = _sandbox()
                regen.wipe(sandbox)
                summary = regen.render_random(sandbox)
                try:
                    os.remove(CONFIG_PATH)  # unpin
                except OSError:
                    pass
                return self._send(200, _save_summary(summary))

            if self.path == "/api/clear":
                shutil.rmtree(_sandbox(), ignore_errors=True)
                return self._send(200, {"mode": "cleared", "sandbox": _sandbox()})

            return self._send(404, {"error": "unknown endpoint"})
        except Exception as e:  # surface the real reason to the page
            return self._send(500, {"error": str(e)})


def main():
    os.makedirs(_sandbox(), exist_ok=True)
    srv = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    url = "http://localhost:%d" % PORT
    print("Stats Dashboard Mocker is live at:  %s" % url)
    print("Sandbox folder: %s" % _sandbox())
    print("Paint, then click Apply to render it on your real dashboard. Ctrl+C to stop.")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()
