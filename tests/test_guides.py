import contextlib
import io
import json
import os
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

import birdhouse_guide
from common.drawing import paint_order
from common.guide_common import fmt, markdown_table
from common.guide_document import to_markdown
from common.cutting_order import HINTS
from fewer_settings import EXPLANATION
from shelf.shoe_shelf_model import VERSION as SHELF_VERSION, Params, Shelf, block_screws
from shelf.shoe_shelf_views import exploded_boxes
import shoe_shelf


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
            Shelf(Params(stock=900)).plan()

    def test_cli_writes_linked_xml_svgs_and_inline_guide(self):
        with tempfile.TemporaryDirectory() as output:
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(shoe_shelf.main(["--out", output, "--name", "test-shelf"]), 0)
            files = {path.name: path for path in Path(output).rglob("*") if path.is_file()}
            guide = files["test-shelf-guide.md"].read_text()
            self.assertIn("![Front view](test-shelf-01_front.svg)", guide)
            svg_names = [name for name in files if name.endswith(".svg")]
            self.assertEqual(len(svg_names), 15)
            for name in svg_names:
                root = ET.parse(files[name]).getroot()
                self.assertEqual(root.tag, "{http://www.w3.org/2000/svg}svg")

        with tempfile.TemporaryDirectory() as output:
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(shoe_shelf.main(["--out", output, "--inline"]), 0)
            guide = next(Path(output).rglob("*-guide.md")).read_text()
            self.assertIn("<svg", guide)
            self.assertFalse(list(Path(output).rglob("*.svg")))


    def test_exploded_parts_do_not_intersect_and_are_drawn_back_to_front(self):
        for options in ({}, {"levels": 1}, {"levels": 5, "clear": 60}, {"width": 500, "no_brace": True},
                        {"width": 2000, "depth": 600, "diagonal": True}, {"t": 40.0, "w": 70.0, "depth": 400}):
            with self.subTest(options=options):
                boxes = exploded_boxes(Shelf(Params(**options)))
                for i, a in enumerate(boxes):
                    for b in boxes[i + 1:]:
                        self.assertTrue(any(a[k + 1] <= b[k] + 1e-6 or b[k + 1] <= a[k] + 1e-6
                                            for k in (0, 2, 4)), (a, b))
                order = paint_order(boxes)
                self.assertCountEqual(order, boxes)

                def depth_range(a, b):
                    """Ray offsets (1, -1, 1) from a that reach b, sampled over a grid of a's points."""
                    for u in (.05, .35, .65, .95):
                        for v in (.05, .35, .65, .95):
                            for q in (.05, .35, .65, .95):
                                x, y, z = (a[0] + u * (a[1] - a[0]), a[2] + v * (a[3] - a[2]),
                                           a[4] + q * (a[5] - a[4]))
                                lo = max(b[0] - x, y - b[3], b[4] - z)
                                hi = min(b[1] - x, y - b[2], b[5] - z)
                                if lo < hi - 1e-6:
                                    yield lo
                for i, a in enumerate(order):
                    for b in order[i + 1:]:
                        self.assertTrue(all(d >= -1e-6 for d in depth_range(a, b)), (a, b))

    def test_marking_sheet_and_hardware_list_agree_on_block_screws(self):
        for options in ({}, {"diagonal": True}, {"no_brace": True}, {"levels": 1}, {"levels": 5},
                        {"clear": 150}, {"width": 2000, "levels": 4, "diagonal": True}):
            with self.subTest(options=options):
                shelf = Shelf(Params(**options))
                marked = len(shelf.legs) * sum(len(block_screws(z1 - z0)) for _, z0, z1 in shelf.blocks)
                left_out = sum(len(legs) for _, legs in shelf.skipped_screws())
                self.assertEqual(marked - left_out, shelf.screws()["block"])
        self.assertEqual(Shelf(Params()).skipped_screws(), [(565.0, ["L4", "L5", "L6"])])
        self.assertEqual(Shelf(Params(no_brace=True)).skipped_screws(), [])

    def test_rejects_impossible_values(self):
        for options in ({"max_span": 0}, {"max_span": 40}, {"slat_gap": -50}, {"kerf": -1},
                        {"fit": 400}, {"width": float("nan")}):
            with self.subTest(options=options), self.assertRaises(ValueError):
                Shelf(Params(**options))

    def test_sizes_that_look_like_centimetres_are_explained(self):
        for options in ({"width": 100}, {"depth": 32}, {"clear": 25}, {"height": 40}, {"t": 2}, {"w": 5},
                        {"max_span": 60}, {"stock": 240}):
            with self.subTest(options=options), self.assertRaisesRegex(ValueError, "Sizes are in millimetres"):
                Shelf(Params(**options))
        with self.assertRaisesRegex(ValueError, "did you mean 180"):
            birdhouse_guide.Design(18, 120, 2, 24, "gable", 3, 1, 28)

    def test_brace_options_are_mutually_exclusive(self):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            shoe_shelf.main(["--diagonal", "--no-brace"])

    def test_guide_repeats_exact_inputs_and_hides_the_output_folder(self):
        with tempfile.TemporaryDirectory() as output:
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(shoe_shelf.main(["-t", "18.55", "--inline", "--name", "exact", "--out", output]), 0)
                self.assertEqual(birdhouse_guide.main(["-t", "18.55", "--name", "house", "--out", output]), 0)
            saved = "".join(path.read_text() for path in Path(output).rglob("*.json"))
            self.assertEqual(saved.count('"thickness": 18.55'), 2)
            self.assertNotIn(output, saved)
            shelf = (Path(output) / "shoe-shelf/exact/exact-guide.md").read_text()
            house = (Path(output) / "birdhouse/house/house-guide.md").read_text()
            self.assertIn("--thickness 18.55 ", shelf)
            self.assertIn("--inline --name exact", shelf)
            self.assertIn("| Board thickness | 18.55 mm |", house)
            self.assertNotIn(output, shelf + house)

    def test_screw_lengths_follow_the_stock_thickness(self):
        for t, expected in ((20, (35, 50, 50)), (18, (30, 50, 50)), (12, (20, 45, 30)), (27, (50, 60, 60))):
            with self.subTest(t=t):
                shelf = Shelf(Params(t=t))
                self.assertEqual((shelf.block_screw, shelf.rail_screw, shelf.brace_screw), expected)
                self.assertLessEqual(shelf.block_screw + 4, 2 * t)
                self.assertLessEqual(shelf.brace_screw + 4, 3 * t)
        with self.assertRaisesRegex(ValueError, "too thin"):
            Shelf(Params(t=8))

    def test_end_trim_is_allowed_for_on_every_board(self):
        def used(shelf, board):
            return sum(length for _, _, length in board) + shelf.p.kerf * (len(board) - 1)

        default, untrimmed = Shelf(Params()), Shelf(Params(trim=0))
        self.assertEqual((default.p.trim, default.plan().start, untrimmed.plan().start), (10, 13, 0))
        for shelf in (default, untrimmed, Shelf(Params(trim=60, width=1500, levels=4))):
            plan = shelf.plan()
            for board in plan.boards:
                self.assertLessEqual(plan.start + used(shelf, board), shelf.p.stock + 1e-6)
        self.assertEqual(len(default.plan().boards), len(untrimmed.plan().boards))
        Shelf(Params(stock=1013)).plan()                         # room for the trim, its cut and one slat
        with self.assertRaisesRegex(ValueError, "longest piece .* after the end trim"):
            Shelf(Params(stock=1012)).plan()
        Shelf(Params(stock=1000, trim=0)).plan()
        with self.assertRaisesRegex(ValueError, "end trim must not be negative"):
            Shelf(Params(trim=-1))

        for trim, expected in (("12", "Cut 12 mm off one end of every board"), ("0", "no allowance for trimming")):
            args = shoe_shelf.parse_arguments(["--trim", trim])
            guide = shoe_shelf.build(shoe_shelf.make_design(args), args)
            text = to_markdown(guide)
            self.assertIn(expected, text)
            self.assertIn(f"| End trim | {trim} mm |", text)
            self.assertIn(f" --trim {trim} ", text)
            self.assertEqual("end trim" in guide.figures()["shoe-shelf-14_cutting_plan.svg"], trim != "0")

    def test_guide_text_uses_the_real_stock_and_clearance(self):
        with tempfile.TemporaryDirectory() as output:
            with contextlib.redirect_stdout(io.StringIO()):
                shoe_shelf.main(["-t", "18", "--stock-width", "45", "-n", "1", "--height", "400",
                                 "--inline", "--out", output])
            guide = next(Path(output).rglob("*-guide.md")).read_text()
        self.assertIn("laminated 18x45 legs", guide)
        self.assertIn("| 364 mm (derived from the total height) |", guide)
        for wrong in ("2x5", "20x50", "4x35", "4 x 35"):
            self.assertNotIn(wrong, guide)

    def test_wall_anchors_stay_on_low_shelves(self):
        for robot in (10, 30, 120):
            for no_brace in (True, False):
                shelf = Shelf(Params(levels=1, robot=robot, no_brace=no_brace))
                self.assertTrue(0 < shelf.anchor_z < shelf.H)


def birdhouse_text(*options):
    args = birdhouse_guide.parse_arguments(options)
    return to_markdown(birdhouse_guide.guide_content(birdhouse_guide.make_design(args), args))


class ShoeShelfLoadTests(unittest.TestCase):
    @staticmethod
    def shelf(*argv):
        return shoe_shelf.make_design(shoe_shelf.parse_arguments(argv))

    def test_standard_shelf(self):
        shelf = self.shelf()
        limits = shelf.load_limits()
        # Middle rail: 5/8 of the level, 260 mm between its supports, slats on 240 mm, 42 of 50 mm without screw holes.
        rail = 5.53846 * 42 * 400 / 6 / (260 / 4 - 240 / 8)
        self.assertAlmostEqual(limits["rails"], rail / (1.25 * 475 / 1000) / 9.81, places=2)
        self.assertEqual((min(limits, key=limits.get), shelf.max_load, shelf.max_slat_load), ("rails", 75, 10))

    def test_the_slats_may_bend_up_to_the_limit(self):
        shelf = self.shelf("--max-span", "1000")
        most = shelf.load_limits()["slats"]
        _, bent, limit = self.shelf("--max-span", "1000", "--load", str(most)).sag(shelf.span)
        self.assertAlmostEqual(bent, limit)

    def test_follows_the_design(self):
        standard = self.shelf()
        self.assertGreater(self.shelf("--thickness", "25").max_load, standard.max_load)
        self.assertLess(self.shelf("--depth", "600").max_load, standard.max_load)
        tall = self.shelf("--clear", "1500", "--levels", "2").load_limits()
        self.assertEqual(min(tall, key=tall.get), "legs")

    def test_warns_when_more_is_expected(self):
        self.assertEqual(self.shelf("--load", "75").warn, [])
        self.assertIn("estimated maximum (75 kg)", self.shelf("--load", "76").warn[0])


class BirdhouseGuideTests(unittest.TestCase):
    def test_rejects_impossible_values(self):
        for args in ((180, 1200, 20, 240, "gable", -1, 10, 28), (180, 1200, 20, 240, "gable", 3, -10, 28),
                     (180, 1200, 20, 240, "gable", 3, 10, -5), (180, 2000, 20, 600, "gable", 3, 10, 200)):
            with self.subTest(args=args), self.assertRaises(ValueError):
                birdhouse_guide.Design(*args)

    def test_design_rejects_entrance_too_close_to_floor(self):
        with self.assertRaisesRegex(ValueError, "entrance would be only"):
            birdhouse_guide.Design(180, 1200, 20, 200, "gable", 3, 10, 28)

    def test_cut_angles_are_shown_for_both_roofs(self):
        gable = birdhouse_guide.Design(180, 1200, 20, 240, "gable", 3, 10, 28)
        flat = birdhouse_guide.Design(160, 1500, 20, 240, "flat", 3, 10, 28)
        self.assertEqual(birdhouse_guide.svg_cut_plan(gable).count(">45°<"), 4)      # two panels, two slopes
        self.assertEqual(birdhouse_guide.svg_views(gable).count(">45°<"), 2)
        self.assertEqual(birdhouse_guide.svg_cut_plan(flat).count(">10.6° off square<"), 2)
        for options, angle in (((), "45°"), (("-w", "160", "-l", "1500", "--roof", "flat"), "10.6°")):
            text = birdhouse_text(*options)
            self.assertIn(f"Set it to **{angle}**", text)
            self.assertIn("KMA4100.html)", text)
            self.assertNotIn("too large for it", text)
        self.assertIn("too large for it", birdhouse_text("-w", "320", "-l", "2400", "--height", "400"))

    def test_flat_roof_front_panel_is_bevelled_to_the_side_slope(self):
        flat = birdhouse_guide.Design(160, 1500, 20, 240, "flat", 3, 10, 28)
        self.assertAlmostEqual(flat.bevel, 3.75)
        self.assertAlmostEqual(flat.roof_angle, 10.62, places=2)
        guide = birdhouse_text("-w", "160", "-l", "1500", "--roof", "flat")
        self.assertIn("**Bevelled top edge (front panel):**", guide)
        self.assertIn("**10.6°**", guide)
        self.assertEqual([p.length for p in flat.pieces if p.key == "front"], [240])

        gable = birdhouse_guide.Design(180, 1200, 20, 240, "gable", 3, 10, 28)
        self.assertEqual(gable.bevel, 0)
        self.assertNotIn("Bevelled", birdhouse_text())

    def test_both_roofs_render_valid_svg_and_markdown_table(self):
        for roof, name in (("gable", "gable-house"), ("flat", "flat-house")):
            with self.subTest(roof=roof), tempfile.TemporaryDirectory() as output:
                with contextlib.redirect_stdout(io.StringIO()):
                    self.assertEqual(
                        birdhouse_guide.main(["--roof", roof, "--out", output, "--name", name]),
                        0,
                    )
                files = {path.name: path for path in Path(output).rglob("*") if path.is_file()}
                guide = files[f"{name}-guide.md"].read_text()
                self.assertIn(f"![Cutting plan]({name}-cut-plan.svg)", guide)
                self.assertIn("| Piece | Qty | Length (mm) | Width (mm) | Board |", guide)
                for svg_name in (f"{name}-cut-plan.svg", f"{name}-views.svg"):
                    root = ET.parse(files[svg_name]).getroot()
                    self.assertEqual(root.tag, "{http://www.w3.org/2000/svg}svg")


class ModelVersionTests(unittest.TestCase):
    def test_every_generated_file_names_the_model_version(self):
        cases = ((birdhouse_guide.main, f"Birdhouse model {birdhouse_guide.VERSION}", birdhouse_guide.VERSION),
                 (shoe_shelf.main, f"Shoe shelf model {SHELF_VERSION}", SHELF_VERSION))
        for main, label, version in cases:
            with tempfile.TemporaryDirectory() as output:
                with contextlib.redirect_stdout(io.StringIO()):
                    self.assertEqual(main(["--name", "box", "--out", output]), 0)
                for path in (path for path in Path(output).rglob("*") if path.is_file()):
                    if path.name in (EXPLANATION.name, HINTS.name):           # not about one model
                        continue
                    text = path.read_text(encoding="utf-8")
                    with self.subTest(file=path.name, model=label):
                        if path.suffix == ".json":
                            self.assertEqual(json.loads(text)["model_version"], version)
                        else:
                            self.assertIn(label, text)


class DefaultOutputDirectoryTests(unittest.TestCase):
    def test_names_that_are_not_plain_folder_names_are_rejected(self):
        for main in (shoe_shelf.main, birdhouse_guide.main):
            for name in ("../outside", "a b", "", ".hidden", "a/b"):
                with self.subTest(name=name), contextlib.redirect_stderr(io.StringIO()) as errors:
                    with self.assertRaises(SystemExit):
                        main(["--name", name])
                    self.assertIn("use letters", errors.getvalue())

    def test_both_generators_default_to_artifacts_directory(self):
        with tempfile.TemporaryDirectory() as working_dir:
            original_dir = os.getcwd()
            try:
                os.chdir(working_dir)
                with contextlib.redirect_stdout(io.StringIO()):
                    self.assertEqual(shoe_shelf.main(["--name", "shelf"]), 0)
                    self.assertEqual(birdhouse_guide.main(["--name", "house"]), 0)

                artifacts = Path(".artifacts")
                self.assertTrue((artifacts / "shoe-shelf/shelf/shelf-guide.md").is_file())
                self.assertTrue((artifacts / "shoe-shelf/shelf/shelf-01_front.svg").is_file())
                self.assertTrue((artifacts / "birdhouse/house/house-guide.md").is_file())
                self.assertTrue((artifacts / "birdhouse/house/house-cut-plan.svg").is_file())
                self.assertTrue((artifacts / "birdhouse/house/house-views.svg").is_file())
            finally:
                os.chdir(original_dir)


if __name__ == "__main__":
    unittest.main()
