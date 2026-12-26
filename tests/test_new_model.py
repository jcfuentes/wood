"""Follow docs/new-model.md in a copy of the project, and use the new model everywhere."""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class NewModelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        cls.project = Path(folder.name)
        for name in ("docs", "resources", "src"):
            shutil.copytree(ROOT / name, cls.project / name)
        shutil.copy(ROOT / "examples" / "tray.py", cls.project / "src")

        models = (cls.project / "src" / "models.py").read_text(encoding="utf-8")
        added = models.replace("\nMODELS", "from tray import TRAY\n\nMODELS").replace("    SHOE_SHELF,\n", "    SHOE_SHELF,\n    TRAY,\n")
        steps = (ROOT / "docs" / "new-model.md").read_text(encoding="utf-8").replace("\n   ", "\n")
        if added[added.index("from tray"):].strip() not in steps:
            raise AssertionError("docs/new-model.md shows another models.py")
        (cls.project / "src" / "models.py").write_text(added, encoding="utf-8")

    def run_python(self, *arguments, code=0):
        result = subprocess.run([sys.executable, *arguments], cwd=self.project, capture_output=True, text=True, timeout=60,
                                env={**os.environ, "PYTHONPATH": str(self.project / "src")})
        self.assertEqual(result.returncode, code, result.stderr)
        return result.stdout if code == 0 else result.stderr

    def test_the_command_writes_a_complete_guide(self):
        self.assertIn("board(s) of 3000 mm needed", self.run_python("src/tray.py", "--name", "tea", "--depth", "320"))
        design = self.project / ".artifacts" / "tray" / "tea"
        self.assertEqual({path.name for path in design.iterdir()}, {
            "tea-guide.md", "tea-guide.html", "tea-settings.json", "fewer-settings.html",
            "tea-exploded-view.svg", "tea-top-view.svg", "tea-cutting-plan.svg"})
        guide = (design / "tea-guide.md").read_text(encoding="utf-8")
        for expected in ("| Outer depth | 320 mm |", "| E | End | 284 | 2 | E1 ... E2 |", "**How this is calculated**"):
            self.assertIn(expected, guide)
        for drawing in design.glob("*.svg"):
            self.assertIn("Tray model 1.0", "".join(ET.parse(drawing).getroot().itertext()))

    def test_problems_are_explained(self):
        self.assertIn("at least two slats", self.run_python("src/tray.py", "--depth", "150", code=1))
        self.assertIn("--width must be positive", self.run_python("src/tray.py", "--width", "0", code=2))

    def test_the_board_finder_and_the_settings_search_know_it(self):
        found = json.loads(self.run_python("src/lumber.py", "tray", "--json"))
        self.assertIn((18, 93), {(board["thickness"], board["width"]) for board in found["matches"]})
        found = json.loads(self.run_python("src/fewer_settings.py", "tray", "--json", "--limit", "250"))
        self.assertEqual((len(found["now"]["settings"]), len(found["suggestions"][0]["settings"])), (2, 1))

    def test_the_browser_page_has_a_form_for_it(self):
        html = self.run_python("-c", "from gui_form import page; print(page())")
        self.assertIn('id="tray-tab"', html)
        form = re.search(r'<form data-script="tray"[^>]*>(.*?)</form>', html, re.DOTALL).group(1)
        self.assertIn('name="stock_width"', form)
        self.assertIn("Generate tray guide", form)
        balloons = set(re.findall(r'class="balloon" id="([^"]+)"', html))
        self.assertLessEqual(set(re.findall(r'popovertarget="([^"]+)"', html)), balloons)
        answer = json.loads(self.run_python("-c", "import json; from gui_server import run_generator; "
                                                  "print(json.dumps(run_generator('tray', {'name': 'web'})))"))
        self.assertEqual((answer["ok"], answer["guide"]), (True, "/guides/tray/web/web-guide.html"))


if __name__ == "__main__":
    unittest.main()
