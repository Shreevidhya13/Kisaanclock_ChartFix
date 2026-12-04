"""Kisaanclock backend. No pip install needed (Python 3.9+).

    python server.py          ->  http://localhost:8000/user/   and   http://localhost:8000/admin/
"""
import json, mimetypes, os, sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    from dotenv import load_dotenv
    load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env"))
except Exception:
    pass
import core, db as dbinit                      # noqa: E402
import user.routes, admin.routes, market_routes, marketplace  # noqa: E402,F401

FRONTEND = os.path.join(os.path.dirname(core.BASE_DIR), "frontend")


class Handler(BaseHTTPRequestHandler):
    def _cors(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, DELETE, OPTIONS")

    def _send(self, status, payload):
        data = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self._cors()
        self.end_headers()
        self.wfile.write(data)

    def _api(self, method):
        n = int(self.headers.get("Content-Length") or 0)
        body = self.rfile.read(n) if n else b""
        status, payload = core.dispatch(method, self.path, self.headers, body)
        self._send(status, payload)

    def _static(self):
        path = self.path.split("?")[0]
        if path == "/":
            self.send_response(302); self.send_header("Location", "/user/"); self.end_headers(); return
        full = os.path.normpath(os.path.join(FRONTEND, path.lstrip("/")))
        if not full.startswith(FRONTEND):
            return self._send(403, {"error": "Forbidden"})
        if os.path.isdir(full):
            if not path.endswith("/"):
                self.send_response(302); self.send_header("Location", path + "/"); self.end_headers(); return
            full = os.path.join(full, "index.html")
        if not os.path.isfile(full):
            return self._send(404, {"error": "Not found"})
        with open(full, "rb") as f:
            data = f.read()
        self.send_response(200)
        self.send_header("Content-Type", mimetypes.guess_type(full)[0] or "application/octet-stream")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_OPTIONS(self):
        self.send_response(204); self._cors(); self.end_headers()

    def do_GET(self):
        self._api("GET") if self.path.startswith("/api/") else self._static()

    def do_POST(self):
        self._api("POST")

    def do_DELETE(self):
        self._api("DELETE")

    def log_message(self, fmt, *args):
        pass


if __name__ == "__main__":
    dbinit.init()
    try:
        marketplace.seed()
        print("  MongoDB marketplace connected; sample crop and market data ready.")
    except Exception as e:
        print("  MongoDB marketplace not connected:", e)
        print("  Configure backend/.env using .env.example; legacy planner still runs.")
    port = int(os.environ.get("PORT", 8000))
    print(f"\n  Kisaanclock running\n  Farmer app : http://localhost:{port}/user/\n  Admin app  : http://localhost:{port}/admin/\n")
    ThreadingHTTPServer(("0.0.0.0", port), Handler).serve_forever()
