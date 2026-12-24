"""The server as Render runs it: public, behind a proxy that handles HTTPS."""

import http.client
import json
import os
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

import gui_server

HOST = "wood-test.onrender.com"


class HostedTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.out = Path(folder.name) / "hosted"
        for patch in (mock.patch.object(gui_server, "HOSTED_ARTIFACTS", self.out),
                      mock.patch.object(gui_server.GuiHandler, "log_message"),
                      mock.patch.dict(os.environ, {"RENDER": "true"}),
                      mock.patch("sys.stderr")):
            patch.start()
            self.addCleanup(patch.stop)
        self.server = gui_server.make_hosted_server(HOST, 0)
        thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(thread.join)
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)

    def request(self, method, path, body=None, headers=None):
        connection = http.client.HTTPConnection("127.0.0.1", self.server.server_port, timeout=60)
        self.addCleanup(connection.close)
        connection.request(method, path, body, {"Host": HOST, **(headers or {})})
        response = connection.getresponse()
        return response.status, response.headers, response.read().decode("utf-8")

    def post(self, path, script, params, headers=None):
        status, _, text = self.request("POST", path, json.dumps({"script": script, "params": params}),
                                       {"Content-Type": "application/json", "Origin": f"https://{HOST}", **(headers or {})})
        return status, json.loads(text)

    def test_page_leaves_out_local_features(self):
        status, headers, text = self.request("GET", "/")
        self.assertEqual((status, headers["X-Robots-Tag"]), (200, "noindex"))
        self.assertIn('<body class="hosted">', text)
        self.assertEqual(self.request("GET", "/configurations.html")[0], 404)
        self.assertEqual(self.request("GET", "/configurations.md")[0], 404)

    def test_health_check_works_with_any_host_name(self):
        self.assertEqual(self.request("GET", "/healthz", headers={"Host": "10.0.0.1:10000"})[0], 200)
        status, _, text = self.request("HEAD", "/")
        self.assertEqual((status, text), (200, ""))

    def test_other_hosts_and_sites_are_refused(self):
        self.assertEqual(self.request("GET", "/", headers={"Host": "evil.example"})[0], 403)
        for origin in ("https://evil.example", f"http://{HOST}", "null"):
            with self.subTest(origin=origin):
                self.assertEqual(self.post("/generate", "birdhouse", {}, {"Origin": origin})[0], 403)

    def test_guides_are_private_and_stay_in_their_folder(self):
        elsewhere = self.out.parent / "elsewhere"
        guides = []
        for script in ("birdhouse", "shoe_shelf"):
            status, result = self.post("/generate", script, {"name": "mine", "out": str(elsewhere)})
            self.assertEqual(status, 200, result)
            self.assertNotIn(str(self.out), result["message"])
            self.assertNotIn("wrote", result["message"])
            self.assertIn("<svg", self.request("GET", result["guide"])[2])
            guides.append(result["guide"])
        self.assertFalse(elsewhere.exists())
        self.assertNotEqual(guides[0].split("/")[2], guides[1].split("/")[2])
        token = guides[0].split("/")[2]
        for path in ("/guides/birdhouse/mine/mine-guide.html", f"/guides/{'0' * 32}/birdhouse/mine/mine-guide.html",
                     f"/guides/{token}/birdhouse/mine/mine-settings.json", f"/guides/{token}/../../secret", "/guides/"):
            with self.subTest(path=path):
                self.assertEqual(self.request("GET", path)[0], 404)

    def test_boards_and_settings_work(self):
        for path in ("/boards", "/settings"):
            self.assertEqual(self.post(path, "shoe_shelf", {})[0], 200)

    def test_oldest_guides_are_deleted(self):
        with mock.patch.object(gui_server, "HOSTED_DESIGNS", 2):
            guides = [self.post("/generate", "birdhouse", {})[1]["guide"] for _ in range(3)]
        self.assertEqual([self.request("GET", guide)[0] for guide in guides], [404, 200, 200])

    def test_refuses_more_calculations_than_it_can_run(self):
        started, release = threading.Barrier(gui_server.HOSTED_AT_ONCE + 1), threading.Event()

        def slow(command):
            started.wait(10)
            release.wait(10)
            raise RuntimeError("stopped")

        with mock.patch.object(gui_server, "_run", slow):
            running = [threading.Thread(target=self.post, args=("/boards", "birdhouse", {}))
                       for _ in range(gui_server.HOSTED_AT_ONCE)]
            for thread in running:
                thread.start()
            started.wait(10)
            status, result = self.post("/boards", "birdhouse", {})
            release.set()
            for thread in running:
                thread.join()
        self.assertEqual(status, 503)
        self.assertIn("busy", result["error"])
        self.assertEqual(self.post("/boards", "birdhouse", {})[0], 200)      # places are free again

    @unittest.skipUnless(sys.platform == "linux", "macOS has no memory limit for processes")
    def test_enormous_designs_are_stopped(self):
        for params in ({"width": 1e7, "stock": 1e8, "max_span": 100}, {"depth": 1e8, "stock": 1e9}):
            with self.subTest(params=params):
                begin = time.monotonic()
                status, result = self.post("/generate", "shoe_shelf", params)
                self.assertEqual(status, 422)
                self.assertIn("too large to calculate", result["message"])
                self.assertLess(time.monotonic() - begin, 60)


if __name__ == "__main__":
    unittest.main()
