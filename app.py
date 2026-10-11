"""Tiny stdlib HTTP service: /health, /ready, /api/sum?a=1&b=2. Writes nothing to disk."""
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, body):
        data = json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        url = urlparse(self.path)
        if url.path == "/health":
            self._send(200, {"status": "ok"})
        elif url.path == "/ready":
            ready = self.server.ready
            self._send(200 if ready else 503, {"ready": ready})
        elif url.path == "/api/sum":
            q = parse_qs(url.query)
            try:
                total = int(q["a"][0]) + int(q["b"][0])
            except (KeyError, ValueError):
                return self._send(400, {"error": "a and b must be integers"})
            self._send(200, {"sum": total})
        else:
            self._send(404, {"error": "not found"})

    def log_message(self, *args):
        pass


def make_server(port=0, ready=True):
    server = ThreadingHTTPServer(("127.0.0.1" if port == 0 else "0.0.0.0", port), Handler)
    server.ready = ready
    return server


if __name__ == "__main__":
    make_server(int(os.environ.get("PORT", "8080"))).serve_forever()
