"""Request-level tests: a real server on a free port, spoken to over HTTP."""

import http.client
import json
import os
import re
import tempfile
import threading
import unittest
import xml.etree.ElementTree as ET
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
        self.assertIn('<form data-script="birdhouse"', text)
        self.assertIn('target="_blank" rel="noopener" hidden>Open the guide in a new tab</a>', text)

    def test_serves_the_icon(self):
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=60)
        self.addCleanup(connection.close)
        for path, kind, start in (("/icon.svg", "image/svg+xml", b"<svg"), ("/icon.png", "image/png", b"\x89PNG")):
            with self.subTest(path=path):
                connection.request("GET", path)
                response = connection.getresponse()
                body = response.read()
                self.assertEqual((response.status, response.headers["Content-Type"]), (200, kind))
                self.assertTrue(body.startswith(start))

    def test_every_balloon_drawing_is_served_and_used(self):
        html = (gui_server.RESOURCES / "index.html").read_text(encoding="utf-8")
        used = set(re.findall(r'<img src="(/help/[^"]+)"', html))
        self.assertEqual(used, {path for path in gui_server.IMAGES if path.startswith("/help/")})
        for path in sorted(used):
            with self.subTest(path=path):
                status, headers, text = self.request("GET", path)
                self.assertEqual((status, headers["Content-Type"]), (200, "image/svg+xml"))
                self.assertEqual(ET.fromstring(text).get("viewBox"), "0 0 360 210")
        self.assertEqual(self.request("GET", "/help/../woodpecker.svg")[0], 404)

    def test_shows_a_drawing_of_every_model(self):
        page = self.request("GET", "/")[2]
        for model in gui_server.MODELS.values():
            with self.subTest(model=model.key):
                address = f"/preview/{model.folder}.svg"
                self.assertIn(f'<img src="{address}"', page)
                status, headers, text = self.request("GET", address)
                self.assertEqual((status, headers["Content-Type"]), (200, "image/svg+xml"))
                ET.fromstring(text)
        self.assertEqual(self.request("GET", "/preview/table.svg")[0], 404)

    def test_the_drawing_follows_the_form(self):
        def draw(params):
            status, _, text = self.request("POST", "/preview", json.dumps({"script": "shoe_shelf", "params": params}),
                                           {"Content-Type": "application/json"})
            return status, json.loads(text)

        status, standard = draw({"name": "rack"})
        self.assertEqual((status, standard["svg"].strip()),
                         (200, self.request("GET", "/preview/shoe-shelf.svg")[2].strip()))
        status, larger = draw({"levels": 4})
        self.assertEqual(status, 200)
        ET.fromstring(larger["svg"])
        self.assertNotEqual(larger["svg"], standard["svg"])
        self.assertIn("about 75 kg per level, 225 kg on the whole shelf", standard["note"])
        self.assertIn(standard["note"], self.request("GET", "/")[2])
        self.assertIn("300 kg on the whole shelf", larger["note"])
        self.assertEqual(gui_server.draw_preview("tray", {})["note"], "")
        flat = gui_server.draw_preview("birdhouse", {"roof": "flat"})["svg"]
        self.assertTrue(flat.isascii(), "other characters can break on Windows")
        self.assertIn("&#216;28 mm", flat)
        self.assertEqual(draw({"width": -3}), (422, {"ok": False, "message": "Width must be positive."}))
        self.assertIn("longer than the stock", draw({"width": 9000})[1]["message"])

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

    def test_summary_page_escapes_saved_text(self):
        folder = self.out / "birdhouse" / "box"
        folder.mkdir(parents=True)
        (folder / "box-guide.html").write_text("")
        (folder / "box-settings.json").write_text(json.dumps({
            "format": 1, "generator": "birdhouse", "title": "<img src=x onerror=alert(1)>", "name": "box",
            "settings": [{"label": "Roof", "value": "<script>", "unit": ""}]}))
        summary = gui_server.to_html(gui_server.configuration_guide(self.out, for_page=True))
        self.assertIn("&lt;img src=x", summary)
        self.assertIn("<td>&lt;script&gt;</td>", summary)
        self.assertIn('<a href="/guides/birdhouse/box/box-guide.html">Open guide</a>', summary)
        self.assertNotIn("<script", summary)
        self.assertNotIn("<img", summary)

    def test_opens_generated_guides_only(self):
        with mock.patch.object(gui_server, "ARTIFACTS", self.out), \
                mock.patch.object(gui_server.guide_file, "__defaults__", (self.out,)):
            _, result = self.generate({"script": "shoe_shelf", "params": {"name": "rack", "out": str(self.out)}})
            self.assertEqual(result["guide"], "/guides/shoe-shelf/rack/rack-guide.html")
            status, headers, text = self.request("GET", result["guide"])
            self.assertEqual(status, 200)
            self.assertIn("default-src 'none'", headers["Content-Security-Policy"])
            self.assertIn("<svg", text)
            secret = self.out / "secret.html"
            secret.write_text("secret")
            (self.out / "shoe-shelf" / "link").mkdir()
            (self.out / "shoe-shelf" / "link" / "link-guide.html").symlink_to(secret)
            for path in ("/guides/shoe-shelf/rack/rack-settings.json", "/guides/shoe-shelf/rack/other-guide.html",
                         "/guides/shoe-shelf/../secret.html", "/guides/shoe-shelf/%2e%2e/secret.html",
                         "/guides/table/rack/rack-guide.html", "/guides/shoe-shelf/link/link-guide.html",
                         "/guides/shoe-shelf/missing/missing-guide.html"):
                with self.subTest(path=path):
                    self.assertEqual(self.request("GET", path)[0], 404)

    def test_lists_saved_guides_newest_first(self):
        for name, made in (("old", 1000), ("new_80", 2000)):
            guide = self.out / "shoe-shelf" / name / f"{name}-guide.html"
            guide.parent.mkdir(parents=True)
            guide.write_text("")
            os.utime(guide, (made, made))
        (self.out / "shoe-shelf" / "old" / "other-guide.html").write_text("")
        with mock.patch.object(gui_server, "ARTIFACTS", self.out):
            status, _, text = self.request("GET", "/guides.json")
        self.assertEqual((status, json.loads(text)), (200, {"birdhouse": [], "tray": [], "shoe_shelf": [
            {"name": "new_80", "guide": "/guides/shoe-shelf/new_80/new_80-guide.html", "made": 2000000},
            {"name": "old", "guide": "/guides/shoe-shelf/old/old-guide.html", "made": 1000000}]}))
        page = self.request("GET", "/")[2]
        for key in gui_server.MODELS:
            self.assertIn(f'<nav class="saved-guides" data-script="{key}"', page)
        self.assertEqual(page.count('<input class="open-guide" type="checkbox" checked>'), len(gui_server.MODELS))
        self.assertEqual(gui_server.saved_guides(self.out / "missing"), {"birdhouse": [], "tray": [], "shoe_shelf": []})

    def delete(self, script, name):
        status, _, text = self.request("POST", "/delete", json.dumps({"script": script, "params": {"name": name}}),
                                       {"Content-Type": "application/json"})
        return status, json.loads(text)

    def test_deletes_a_saved_guide_and_nothing_else(self):
        for name in ("rack", "rack-2", "mine"):
            self.generate({"script": "shoe_shelf", "params": {"name": name, "out": str(self.out)}})
        shelves = self.out / "shoe-shelf"
        (shelves / "mine" / "photo.jpg").write_text("")
        (shelves / "mine" / "mine-notes.txt").write_text("")
        with mock.patch.object(gui_server, "ARTIFACTS", self.out):
            self.assertEqual(self.delete("shoe_shelf", "rack"), (200, {"ok": True, "message": "rack is deleted."}))
            self.assertEqual(sorted(path.name for path in shelves.iterdir()), ["mine", "rack-2"])
            self.assertTrue((shelves / "rack-2" / "rack-2-guide.html").is_file())
            status, result = self.delete("shoe_shelf", "mine")
            self.assertEqual((status, result["ok"]), (200, True))
            self.assertIn("also holds mine-notes.txt, photo.jpg", result["message"])
            self.assertEqual(sorted(path.name for path in (shelves / "mine").iterdir()), ["mine-notes.txt", "photo.jpg"])
            before = sorted(self.out.rglob("*"))
            for script, name, expected in (("shoe_shelf", "rack", 422), ("shoe_shelf", "../shoe-shelf/rack-2", 422),
                                           ("tray", "rack-2", 422), ("table", "rack-2", 400), ("shoe_shelf", None, 400),
                                           (["shoe_shelf"], "rack-2", 400)):
                with self.subTest(script=script, name=name):
                    self.assertEqual(self.delete(script, name)[0], expected)
            self.assertEqual(self.request("POST", "/delete", "{}", {"Origin": "https://evil.example"})[0], 403)
            with mock.patch.object(Path, "unlink", side_effect=PermissionError(13, "in use")):
                status, result = self.delete("shoe_shelf", "rack-2")
            self.assertEqual(status, 422)
            self.assertIn("could not be deleted completely: in use", result["message"])
            self.assertEqual(sorted(self.out.rglob("*")), before)

    def test_no_guide_link_for_other_folders(self):
        _, result = self.generate({"script": "birdhouse", "params": {"out": str(self.out)}})
        self.assertNotIn("guide", result)

    # --- generating ----------------------------------------------------------
    def test_generates_every_guide(self):
        for script in ("birdhouse", "shoe_shelf", "tray"):
            with self.subTest(script=script):
                status, result = self.generate(
                    {"script": script, "params": {"name": script, "out": str(self.out)}},
                    {"Origin": f"http://127.0.0.1:{self.port}"})
                self.assertEqual(status, 200, result)
                self.assertTrue(result["ok"])
                self.assertTrue(list(self.out.rglob(f"{script}-guide.md")))

    def test_finds_boards_for_the_form(self):
        for script, params in (("birdhouse", {"roof": "flat"}), ("shoe_shelf", {"width": 800}), ("tray", {"depth": 400})):
            with self.subTest(script=script):
                status, _, text = self.request("POST", "/boards", json.dumps({"script": script, "params": params}),
                                               {"Content-Type": "application/json"})
                result = json.loads(text)
                self.assertEqual(status, 200, result)
                self.assertTrue(result["ok"] and result["matches"])
        status, _, text = self.request("POST", "/boards", json.dumps({"script": "shoe_shelf", "params": {"width": -3}}),
                                       {"Content-Type": "application/json"})
        self.assertEqual((status, json.loads(text)["message"]), (422, "Width must be positive."))

    def test_explains_the_fewer_settings_search(self):
        for address in ("/fewer-settings.html", "/guides/shoe-shelf/any-design/fewer-settings.html"):
            status, headers, text = self.request("GET", address)
            self.assertEqual(status, 200, address)
            self.assertIn("How fewer saw settings are found", text)
        self.assertEqual(self.request("GET", "/guides/other/any-design/fewer-settings.html")[0], 404)

    def test_gives_cutting_hints(self):
        for address in ("/cutting-hints.html", "/guides/tray/any-design/cutting-hints.html"):
            status, _, text = self.request("GET", address)
            self.assertEqual(status, 200, address)
            self.assertIn("Cutting hints", text)

    def test_suggests_sizes_for_the_form(self):
        for script, expected in (("birdhouse", {"height": 260}), ("shoe_shelf", {"depth": 311})):
            with self.subTest(script=script):
                status, _, text = self.request("POST", "/settings", json.dumps({"script": script, "params": {}}),
                                               {"Content-Type": "application/json"})
                result = json.loads(text)
                self.assertEqual((status, result["ok"]), (200, True))
                self.assertEqual({c["name"]: c["to"] for c in result["suggestions"][0]["changes"]}, expected)
                _, _, text = self.request("POST", "/settings", json.dumps({"script": script, "params": {"limit": 5}}),
                                          {"Content-Type": "application/json"})
                self.assertEqual((json.loads(text)["limit"], json.loads(text)["suggestions"]), (5, []))
        status, _, text = self.request("POST", "/settings", json.dumps({"script": "shoe_shelf", "params": {"width": -3}}),
                                       {"Content-Type": "application/json"})
        self.assertEqual((status, json.loads(text)["message"]), (422, "Width must be positive."))

    def test_golden_ratio_is_checked_for_the_shelf_only(self):
        json_type = {"Content-Type": "application/json"}
        status, _, text = self.request("POST", "/golden", json.dumps({"script": "shoe_shelf", "params": {}}), json_type)
        result = json.loads(text)
        self.assertEqual((status, result["ok"], round(result["now"]["views"]["Front"]["ratio"], 2)), (200, True, 1.35))
        self.assertEqual(len(result["choices"]), 4)
        status, _, text = self.request("POST", "/golden", json.dumps({"script": "shoe_shelf", "params": {"width": -3}}), json_type)
        self.assertEqual((status, json.loads(text)["message"]), (422, "Width must be positive."))
        status, _, text = self.request("POST", "/golden", json.dumps({"script": "birdhouse", "params": {}}), json_type)
        self.assertEqual((status, json.loads(text)["error"]), (400, "The golden ratio is only checked for the shoe shelf"))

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
        for path in ("/", "/configurations.md", "/configurations.html", "/guides.json"):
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
