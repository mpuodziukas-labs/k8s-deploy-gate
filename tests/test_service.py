import json
import pathlib
import sys
import threading
import unittest
import urllib.error
import urllib.request

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import app


def get(port, path):
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}{path}", timeout=5) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())


# covers: R2
class ServiceTest(unittest.TestCase):
    def serve(self, ready=True):
        server = app.make_server(0, ready=ready)
        threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        return server.server_address[1]

    def test_health(self):
        self.assertEqual(get(self.serve(), "/health"), (200, {"status": "ok"}))

    def test_ready_true(self):
        self.assertEqual(get(self.serve(), "/ready"), (200, {"ready": True}))

    def test_ready_false_is_503(self):
        self.assertEqual(get(self.serve(ready=False), "/ready"), (503, {"ready": False}))

    def test_sum(self):
        self.assertEqual(get(self.serve(), "/api/sum?a=2&b=40"), (200, {"sum": 42}))

    def test_sum_bad_input_is_400(self):
        self.assertEqual(get(self.serve(), "/api/sum?a=x&b=1")[0], 400)

    def test_unknown_is_404(self):
        self.assertEqual(get(self.serve(), "/nope")[0], 404)


if __name__ == "__main__":
    unittest.main()
