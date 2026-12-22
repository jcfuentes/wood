import contextlib
import io
import os
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

import birdhouse_guide
import shoe_shelf
from guide_common import fmt, markdown_table
from shoe_shelf_model import Params, Shelf


class SharedHelperTests(unittest.TestCase):
    def test_formatting_and_markdown_table(self):
        self.assertEqual(fmt(12.0), "12")
        self.assertEqual(fmt(-0.01, 1), "0")
        self.assertEqual(
            markdown_table(["Part", "Qty"], [("leg", 4)]),
            "| Part | Qty |\n|---|---|\n| leg | 4 |",
        )


class ShoeShelfGuideTests(unittest.TestCase):
    def test_geometry_and_invalid_design(self):
        shelf = Shelf(Params())
        self.assertEqual(shelf.ncol, 3)
        self.assertEqual(len([part for part in shelf.pieces() if part[1] == "S"]), shelf.n * shelf.ns)
        with self.assertRaisesRegex(ValueError, "levels must be"):
            Shelf(Params(levels=0))

    def test_brace_modes_and_stock_limit(self):
        diagonal = Shelf(Params(diagonal=True))
        self.assertIsNotNone(diagonal.diag)
        self.assertIn("K", [part[1] for part in diagonal.pieces()])

        no_brace = Shelf(Params(no_brace=True))
        self.assertNotIn("K", [part[1] for part in no_brace.pieces()])
        with self.assertRaisesRegex(ValueError, "longest piece"):
            Shelf(Params(stock=10)).packing()

    def test_cli_writes_linked_xml_svgs_and_inline_guide(self):
        with tempfile.TemporaryDirectory() as output:
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(shoe_shelf.main(["--out", output, "--name", "test-shelf"]), 0)
            files = {path.name: path for path in Path(output).iterdir()}
            guide = files["test-shelf-guide.md"].read_text()
            self.assertIn("![Front view](test-shelf-01_front.svg)", guide)
            svg_names = [name for name in files if name.endswith(".svg")]
            self.assertEqual(len(svg_names), 14)
            for name in svg_names:
                root = ET.parse(files[name]).getroot()
                self.assertEqual(root.tag, "{http://www.w3.org/2000/svg}svg")

        with tempfile.TemporaryDirectory() as output:
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(shoe_shelf.main(["--out", output, "--inline"]), 0)
            guide = next(Path(output).glob("*-guide.md")).read_text()
            self.assertIn("<svg", guide)
            self.assertFalse(list(Path(output).glob("*.svg")))


class BirdhouseGuideTests(unittest.TestCase):
    def test_design_rejects_entrance_too_close_to_floor(self):
        with self.assertRaisesRegex(ValueError, "entrance would be only"):
            birdhouse_guide.Design(18, 120, 2, 20, "gable", 3, 1, 28)

    def test_both_roofs_render_valid_svg_and_markdown_table(self):
        for roof, name in (("gable", "gable-house"), ("flat", "flat-house")):
            with self.subTest(roof=roof), tempfile.TemporaryDirectory() as output:
                with contextlib.redirect_stdout(io.StringIO()):
                    self.assertEqual(
                        birdhouse_guide.main(["--roof", roof, "--out", output, "--name", name]),
                        0,
                    )
                files = {path.name: path for path in Path(output).iterdir()}
                guide = files[f"{name}-guide.md"].read_text()
                self.assertIn(f"![Cutting plan]({name}-cut-plan.svg)", guide)
                self.assertIn("| Piece | Qty | Length (cm) | Width (cm) | Board |", guide)
                for svg_name in (f"{name}-cut-plan.svg", f"{name}-views.svg"):
                    root = ET.parse(files[svg_name]).getroot()
                    self.assertEqual(root.tag, "{http://www.w3.org/2000/svg}svg")


class DefaultOutputDirectoryTests(unittest.TestCase):
    def test_both_generators_default_to_artifacts_directory(self):
        with tempfile.TemporaryDirectory() as working_dir:
            original_dir = os.getcwd()
            try:
                os.chdir(working_dir)
                with contextlib.redirect_stdout(io.StringIO()):
                    self.assertEqual(shoe_shelf.main(["--name", "shelf"]), 0)
                    self.assertEqual(birdhouse_guide.main(["--name", "house"]), 0)

                artifacts = Path(".artifacts")
                self.assertTrue((artifacts / "shelf-guide.md").is_file())
                self.assertTrue((artifacts / "shelf-01_front.svg").is_file())
                self.assertTrue((artifacts / "house-guide.md").is_file())
                self.assertTrue((artifacts / "house-cut-plan.svg").is_file())
                self.assertTrue((artifacts / "house-views.svg").is_file())
            finally:
                os.chdir(original_dir)


if __name__ == "__main__":
    unittest.main()
