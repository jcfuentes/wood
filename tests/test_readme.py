import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class ReadmeTests(unittest.TestCase):
    def test_shows_the_logo_and_a_drawing_of_each_design(self):
        images = re.findall(r'<img src="([^"]+)"', (ROOT / "README.md").read_text(encoding="utf-8"))
        for start in ("resources/woodpecker", "tests/golden/birdhouse", "tests/golden/shelf", "tests/golden/tray"):
            self.assertTrue(any(image.startswith(start) for image in images), start)
        for image in images:
            self.assertTrue((ROOT / image).is_file(), image)


if __name__ == "__main__":
    unittest.main()
