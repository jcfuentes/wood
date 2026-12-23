"""Request-level tests: a real server on a free port, spoken to over HTTP."""

import http.client
import json
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

import gui_server


class GuiHttpTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        log = mock.patch.object(gui_server.GuiHandler, "log_message")
        log.start()
        cls.addClassCleanup(log.stop)
        cls.server = gui_server.make_server(0)
        cls.port = cls.server.server_port
        thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        thread.start()
        cls.addClassCleanup(thread.join)
        cls.addClassCleanup(cls.server.server_close)
        cls.addClassCleanup(cls.server.shutdown)

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.out = Path(folder.name)

    def request(self, method, path, body=None, headers=None):
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=60)
        self.addCleanup(connection.close)
        connection.request(method, path, body=body, headers=headers or {})
        response = connection.getresponse()
        return response.status, response.headers, response.read().decode("utf-8")

    def generate(self, payload, headers=None):
        body = payload if isinstance(payload, str) else json.dumps(payload)
        status, _, text = self.request("POST", "/generate", body,
                                       {"Content-Type": "application/json", **(headers or {})})
        return status, json.loads(text)

    # --- pages ---------------------------------------------------------------
    def test_serves_the_page(self):
        status, headers, text = self.request("GET", "/?from=bookmark")
        self.assertEqual(status, 200)
        self.assertEqual(headers["Content-Type"], "text/html; charset=utf-8")
        self.assertEqual(headers["Cache-Control"], "no-store")
        self.assertEqual(headers["X-Content-Type-Options"], "nosniff")
        self.assertIn('<form data-script="birdhouse">', text)

    def test_unknown_paths_are_not_found(self):
        self.assertEqual(self.request("GET", "/gui_server.py")[0], 404)
        self.assertEqual(self.request("GET", "/../README.md")[0], 404)
        self.assertEqual(self.request("POST", "/", "{}")[0], 404)

    def test_summary(self):
        with mock.patch.object(gui_server, "configuration_summary", return_value="# Höhe\n"):
            status, headers, text = self.request("GET", "/configurations.md")
        self.assertEqual((status, text), (200, "# Höhe\n"))
        self.assertEqual(headers["Content-Type"], "text/markdown; charset=utf-8")

    def test_summary_reports_unreadable_files(self):
        with mock.patch.object(gui_server, "configuration_summary", side_effect=PermissionError("denied")):
            status, _, text = self.request("GET", "/configurations.md")
        self.assertEqual(status, 500)
        self.assertIn("Could not read saved configurations", text)

    # --- generating ----------------------------------------------------------
    def test_generates_both_guides(self):
        for script in ("birdhouse", "shoe_shelf"):
            with self.subTest(script=script):
                status, result = self.generate(
                    {"script": script, "params": {"name": script, "out": str(self.out)}},
                    {"Origin": f"http://127.0.0.1:{self.port}"})
                self.assertEqual(status, 200, result)
                self.assertTrue(result["ok"])
                self.assertTrue(list(self.out.rglob(f"{script}-guide.md")))

    def test_impossible_design_is_unprocessable(self):
        status, result = self.generate(
            {"script": "birdhouse", "params": {"width": 100, "out": str(self.out)}})
        self.assertEqual(status, 422)
        self.assertFalse(result["ok"])
        self.assertEqual(list(self.out.iterdir()), [])

    def test_failures_are_readable(self):
        blocked = self.out / "file"
        blocked.write_text("")
        for script, params, expected in (
            ("shoe_shelf", {"width": -3}, "Width must be positive."),
            ("shoe_shelf", {"diagonal": True, "no_brace": True}, "not allowed with argument"),
            ("birdhouse", {"width": 100}, "Inside width would be only"),
            ("birdhouse", {"out": str(blocked)}, "Cannot write to the output folder"),
        ):
            with self.subTest(params=params), mock.patch("sys.stderr"):
                status, result = self.generate(
                    {"script": script, "params": {"out": str(self.out), **params}})
                self.assertEqual(status, 422)
                self.assertIn(expected, result["message"])
                for noise in ("usage:", "Traceback", ".py"):
                    self.assertNotIn(noise, result["message"])

    def test_crashes_are_not_shown_on_the_page(self):
        message = gui_server.failure_message("Traceback (most recent call last):\n  File ...\nKeyError: 'x'")
        self.assertIn("stopped unexpectedly", message)
        self.assertNotIn("KeyError", message)

    def test_rejects_malformed_requests(self):
        for label, payload in (
            ("broken JSON", "{"),
            ("not an object", []),
            ("unknown generator", {"script": "table"}),
            ("unknown parameter", {"script": "birdhouse", "params": {"colour": "red"}}),
            ("not a number", {"script": "birdhouse", "params": {"width": "wide"}}),
            ("infinite", {"script": "birdhouse", "params": {"width": "inf"}}),
            ("fractional levels", {"script": "shoe_shelf", "params": {"levels": 2.5}}),
            ("unsafe name", {"script": "birdhouse", "params": {"name": "../escape"}}),
            ("empty body", ""),
            ("oversized body", " " * 16_385),
        ):
            with self.subTest(label), mock.patch.object(gui_server.subprocess, "run") as run:
                status, result = self.generate(payload)
                self.assertEqual(status, 400)
                self.assertTrue(result["error"])
                run.assert_not_called()

    def test_rejects_other_content_types(self):
        self.assertEqual(self.generate({"script": "birdhouse"}, {"Content-Type": "text/plain"})[0], 400)

    def test_rejects_other_sites(self):
        for headers in ({"Host": "evil.example"}, {"Host": f"evil.example:{self.port}"},
                        {"Host": "127.0.0.1:1"}, {"Host": "127.0.0.1:port"},
                        {"Origin": "https://evil.example"}, {"Origin": "null"}):
            with self.subTest(headers=headers), mock.patch.object(gui_server.subprocess, "run") as run:
                self.assertEqual(self.generate({"script": "birdhouse"}, headers)[0], 403)
                run.assert_not_called()

    def test_other_host_names_cannot_read_anything(self):
        for path in ("/", "/configurations.md"):
            with self.subTest(path=path):
                self.assertEqual(self.request("GET", path, headers={"Host": "evil.example"})[0], 403)
                self.assertEqual(self.request("GET", path, headers={"Host": f"localhost:{self.port}"})[0], 200)

    def test_reports_a_generator_that_cannot_run(self):
        for error in (gui_server.subprocess.TimeoutExpired("x", 120), OSError("no python")):
            with self.subTest(error=error), mock.patch.object(gui_server.subprocess, "run", side_effect=error):
                status, result = self.generate({"script": "birdhouse"})
                self.assertEqual(status, 500)
                self.assertTrue(result["error"])


if __name__ == "__main__":
    unittest.main()
