import contextlib
import io
import unittest

import lumber
from models import MODELS


class LumberTests(unittest.TestCase):
    def sizes(self, boards):
        return {(board["thickness"], board["width"]) for board in boards}

    def test_every_match_can_be_built_as_stated(self):
        for generator, names in (
            ("birdhouse", ("--thickness", "--width", "--length")),
            ("shoe_shelf", ("--thickness", "--stock-width", "--stock")),
            ("tray", ("--thickness", "--stock-width", "--stock")),
        ):
            model = MODELS[generator]
            found = lumber.find_boards(generator, [])
            self.assertTrue(found["matches"])
            for board in found["matches"]:
                sizes = [board["thickness"], board["width"], board["length"]]
                options = [text for name, size in zip(names, sizes) for text in (name, str(size))]
                design = model.make_design(model.parse_arguments(options))
                count = len(design.board_pieces())
                self.assertEqual(board["count"], count)
                self.assertAlmostEqual(board["total"], count * board["price"])
            self.assertEqual(self.sizes(found["matches"]) | self.sizes(found["rejected"]), set(lumber.BOARDS))
            self.assertFalse(self.sizes(found["matches"]) & self.sizes(found["rejected"]))
            totals = [board["total"] for board in found["matches"]]
            self.assertEqual(totals, sorted(totals))

    def test_narrow_boards_are_rejected_with_a_reason(self):
        rejected = {(r["thickness"], r["width"]): r["reason"] for r in lumber.find_boards("birdhouse", [])["rejected"]}
        self.assertIn("at least 156 mm", rejected[18, 143])
        self.assertIn("at least 174 mm", rejected[27, 170])
        self.assertNotIn((18, 170), rejected)

    def test_boards_that_add_a_warning_are_not_matches(self):
        found = lumber.find_boards("shoe_shelf", [])
        self.assertIn((18, 120), self.sizes(found["rejected"]))
        self.assertTrue(all(not board["warnings"] for board in found["matches"]))
        # A warning about your own settings does not rule every board out.
        low = lumber.find_boards("shoe_shelf", ["--clear", "120"])
        self.assertIn((18, 45), self.sizes(low["matches"]))

    def test_command(self):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            self.assertEqual(lumber.main(["birdhouse", "--roof", "flat"]), 0)
            self.assertEqual(lumber.main(["table"]), 2)
            self.assertEqual(lumber.main(["shoe_shelf", "-w", "3"]), 1)
        self.assertIn("| 18 x 170 | 1 x 3000 mm | 9.57 € | 9.57 € |", out.getvalue())
        self.assertIn("did you mean 30?", err.getvalue())


if __name__ == "__main__":
    unittest.main()
