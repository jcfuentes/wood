"""Compare complete generated guides with the approved copies in tests/golden/.

After an intended change, update the copies and review the diff:

    python3 -m tests.test_golden --update
"""

import contextlib
import io
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

import birdhouse_guide
import shoe_shelf
import tray
from common.cutting_order import HINTS
from fewer_settings import EXPLANATION
from models import MODELS

GOLDEN = Path(__file__).resolve().parent / "golden"
CASES = {
    "birdhouse-gable": (birdhouse_guide.main, []),
    "birdhouse-flat": (birdhouse_guide.main, ["--width", "160", "--length", "1500", "--roof", "flat"]),
    "shelf-default": (shoe_shelf.main, []),
    "shelf-diagonal": (shoe_shelf.main, ["--width", "1500", "--levels", "4", "--diagonal"]),
    "shelf-one-level": (shoe_shelf.main, ["--width", "500", "--levels", "1", "--no-brace"]),
    "tray-default": (tray.TRAY.main, []),
    "tray-wide-boards": (tray.TRAY.main, ["--width", "600", "--depth", "420", "--stock-width", "120"]),
}


def generate(case, folder):
    """Return {file name: text} of everything a case writes."""
    main, arguments = CASES[case]
    with contextlib.redirect_stdout(io.StringIO()):
        if main([*arguments, "--name", case, "--out", str(folder)]) != 0:
            raise RuntimeError(f"{case} could not be generated")
    design, = Path(folder).glob("*/" + case)
    files = read(design)
    for shared in (EXPLANATION, HINTS):                                            # the same for every design
        if files.pop(shared.name) != shared.read_text(encoding="utf-8"):
            raise RuntimeError(f"{case} has another copy of {shared.name}")
    return files


def read(folder):
    return {path.relative_to(folder).as_posix(): path.read_text(encoding="utf-8")
            for path in sorted(Path(folder).rglob("*")) if path.is_file()}


class GoldenTests(unittest.TestCase):
    def test_guides_match_the_approved_copies(self):
        for case in CASES:
            with tempfile.TemporaryDirectory() as folder:
                actual = generate(case, folder)
            expected = read(GOLDEN / case)
            self.assertEqual(sorted(actual), sorted(expected), case)
            for name, text in actual.items():
                with self.subTest(file=name):
                    self.assertNotRegex(text, r"\{\w+[.(]", "unformatted placeholder")
                    self.assertTrue(text == expected[name],
                                    f"{name} changed. If intended: python3 -m tests.test_golden --update")

    def test_every_guide_has_a_working_index(self):
        for model in MODELS.values():
            with self.subTest(model=model.key), tempfile.TemporaryDirectory() as folder, contextlib.redirect_stdout(io.StringIO()):
                model.main(["--out", folder])
                page, = (text for name, text in read(folder).items() if name.endswith("-guide.html"))
                names = re.findall(r'\sid="([^"]+)"', page)
                self.assertEqual(len(names), len(set(names)))
                links = re.findall(r'<a href="#([^"]+)"', page)
                self.assertEqual(links, re.findall(r'<h[23] id="([^"]+)"', page))
                self.assertGreater(len(links), 3)

    def test_embedded_drawings_have_unique_ids(self):
        with tempfile.TemporaryDirectory() as folder, contextlib.redirect_stdout(io.StringIO()):
            shoe_shelf.main(["--inline", "--out", folder])
            files = read(folder)
        for suffix in ("-guide.md", "-guide.html"):
            text, = (text for name, text in files.items() if name.endswith(suffix))
            ids = re.findall(r'<marker id="([^"]+)"', text)
            self.assertEqual((len(ids), len(set(ids))), (15, 15), suffix)


def update():
    for case in CASES:
        shutil.rmtree(GOLDEN / case, ignore_errors=True)
        (GOLDEN / case).mkdir(parents=True)
        with tempfile.TemporaryDirectory() as folder:
            for name, text in generate(case, folder).items():
                (GOLDEN / case / name).write_text(text, encoding="utf-8")
        print("updated", case)


if __name__ == "__main__":
    if "--update" in sys.argv:
        update()
    else:
        unittest.main()
