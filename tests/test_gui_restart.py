"""The restart button: a copy of the real server is started, changed on disk and restarted."""

import http.client
import json
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class RestartTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.copy = Path(folder.name)
        for name in ("src", "resources", "docs"):
            shutil.copytree(ROOT / name, self.copy / name, ignore=shutil.ignore_patterns("__pycache__"))
        with socket.socket() as free:
            free.bind(("127.0.0.1", 0))
            self.port = free.getsockname()[1]
        self.change("gui_server.py", "PORT = 8765", f"PORT = {self.port}")
        self.process = subprocess.Popen([sys.executable, str(self.copy / "src" / "gui_server.py")],
                                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.addCleanup(self.process.wait, 20)
        self.addCleanup(self.stop)

    def stop(self):
        """Restart with code that stops at once. Unlike a signal, this works the same on Windows."""
        self.change("gui_server.py", "        server.serve_forever()\n", "        pass\n")
        self.request("POST", "/restart", "{}")

    def change(self, name, old, new):
        path = self.copy / "src" / name
        text = path.read_text(encoding="utf-8")
        self.assertIn(old, text)
        path.write_text(text.replace(old, new), encoding="utf-8")

    def request(self, method, path, body=None, headers=None):
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=30)
        try:
            connection.request(method, path, body=body, headers={"Content-Type": "application/json", **(headers or {})})
            response = connection.getresponse()
            return response.status, response.read().decode("utf-8")
        finally:
            connection.close()

    def server_id(self):
        return json.loads(self.request("GET", "/server.json")[1])["server"]

    def button(self):
        return re.search(r'<button type="submit">(.*?)</button>', self.request("GET", "/")[1])[1]

    def wait_for(self, answer):
        end = time.monotonic() + 30
        while time.monotonic() < end:
            try:
                if result := answer():
                    return result
            except (OSError, http.client.HTTPException):
                pass                                        # nothing answers while the server starts
            time.sleep(0.1)
        self.fail("the server did not answer")

    def test_restart_loads_the_code_on_disk(self):
        first = self.wait_for(self.server_id)
        made = "Generate"
        for attempt in ("Make", "Build a"):                 # a restarted server can restart again
            with self.subTest(attempt=attempt):
                old = self.server_id()
                self.change("gui_form.py", f">{made} {{name}} guide<", f">{attempt} {{name}} guide<")
                self.assertEqual(self.button(), f"{made} birdhouse guide")
                status, text = self.request("POST", "/restart", "{}")
                self.assertEqual((status, json.loads(text)), (200, {"ok": True, "server": old}))
                self.wait_for(lambda: self.server_id() != old)
                self.assertEqual(self.button(), f"{attempt} birdhouse guide")
                made = attempt
        self.assertNotEqual(self.server_id(), first)

    def test_keeps_the_old_server_when_the_new_code_is_broken(self):
        old = self.wait_for(self.server_id)
        self.change("gui_form.py", "def page():", "def page(:")
        status, text = self.request("POST", "/restart", "{}")
        self.assertEqual(status, 422)
        self.assertRegex(json.loads(text)["message"], r"SyntaxError: .* \(gui_form\.py, line \d+\)\. ")
        self.assertEqual(self.server_id(), old)
        self.change("gui_form.py", "def page(:", "def page():")

    def test_other_websites_cannot_restart_it(self):
        old = self.wait_for(self.server_id)
        self.assertEqual(self.request("POST", "/restart", "{}", {"Origin": "http://example.com"})[0], 403)
        self.assertEqual(self.request("POST", "/restart", "{}", {"Host": f"example.com:{self.port}"})[0], 403)
        self.assertEqual(self.server_id(), old)
