import json
import threading
import unittest
from http.server import ThreadingHTTPServer
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from demo import Handler, PLAYER, LOCK


class PreviewHTTPTest(unittest.TestCase):
    def setUp(self):
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.url = "http://127.0.0.1:" + str(self.server.server_port)
        self.server.allowed_origins = {self.url}
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()
        with LOCK:
            PLAYER.stop()
            PLAYER.drain()

    def post(self, content_type="application/json", origin=None, **body):
        headers = {"Content-Type": content_type}
        if origin:
            headers["Origin"] = origin
        return urlopen(Request(self.url+"/api/control", data=json.dumps(body).encode(), headers=headers), timeout=2)

    def test_web_and_control(self):
        with urlopen(self.url, timeout=2) as r:
            self.assertIn(b"groove", r.read())
        with urlopen(self.url+"/api/health", timeout=2) as r:
            self.assertEqual(json.load(r), {"status":"ok","mode":"demo"})
        with self.post(origin=self.url, action="play") as r:
            self.assertEqual(json.load(r)["state"],"playing")
        with self.post(origin=self.url, action="stop") as r:
            self.assertEqual(json.load(r)["state"],"stopped")

    def test_reject_cross_origin_and_non_json(self):
        for code, args in ((403, {"origin":"https://example.invalid"}), (415, {"content_type":"text/plain"})):
            with self.assertRaises(HTTPError) as raised:
                self.post(action="play", **args)
            self.assertEqual(raised.exception.code, code)
