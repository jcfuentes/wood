import contextlib
import io
import json
import unittest

from common.cutting_order import cutting_order
from common.guide_common import warning_kinds
import golden_ratio
from golden_ratio import GOLDEN, MARGIN, check
import shoe_shelf


def shelf(*options):
    return shoe_shelf.parse_arguments(options)


def choices(found):
    """{(view, changed size): the new value of the setting, or the reason why there is none}"""
    return {(c["view"], c["change"]): c.get("reason") or c["changes"][0]["to"] for c in found["choices"]}


class GoldenRatioTests(unittest.TestCase):
    def test_the_golden_ratio_repeats_itself(self):
        self.assertAlmostEqual(GOLDEN, 1.618034, 6)
        self.assertAlmostEqual(GOLDEN, 1 + 1 / GOLDEN)      # what is left after cutting off a square

    def test_each_side_of_the_default_shelf_is_compared(self):
        now = check(shelf())["now"]
        self.assertEqual([(name, view["sizes"], round(view["ratio"], 2), round(view["difference"]))
                          for name, view in now["views"].items()],
                         [("Front", [1000, 740], 1.35, -16), ("Side", [320, 740], 2.31, 43), ("Top", [1000, 320], 3.12, 93)])

    def test_the_longer_size_is_divided_by_the_shorter_one(self):
        front = check(shelf("-w", "500", "--height", "809"))["now"]["views"]["Front"]
        self.assertEqual((front["sizes"], front["ratio"], front["golden"]), ([500, 809], 1.618, True))

    def test_each_size_is_changed_while_the_other_one_is_kept(self):
        found = check(shelf())
        self.assertEqual([(c["view"], c["change"], c["keep"]) for c in found["choices"]],
                         [("Front", "width", "height"), ("Front", "height", "width"),
                          ("Side", "depth", "height"), ("Side", "height", "depth")])
        chosen = choices(found)
        self.assertEqual(chosen["Front", "width"], 1192)    # two slats still fit on a board; 1197 mm needs one more
        self.assertEqual(chosen["Front", "height"], 189)    # the clear height that makes it 618 mm high
        self.assertEqual(chosen["Side", "depth"], 457)
        self.assertEqual(chosen["Side", "height"], "The height would have to be about 518 mm. "
                         "Clear height between levels is only 139 mm: low shoes only.")

    def test_views_that_are_already_golden_need_no_change(self):
        found = check(shelf("--clear", "189"))
        self.assertEqual({c["view"] for c in found["choices"]}, {"Side"})
        self.assertEqual(check(shelf("--clear", "189", "-d", "382"))["choices"], [])

    def test_the_setting_that_decides_the_height_is_changed(self):
        for options, name in (([], "clear"), (["--height", "750"], "height"),
                              (["-n", "1", "-w", "500", "--robot", "300"], "robot"),
                              (["-n", "1", "-w", "500", "--height", "340"], "height")):
            with self.subTest(options=options):
                choice = next(c for c in check(shelf(*options))["choices"] if c["change"] == "height")
                self.assertEqual([change["name"] for change in choice["changes"]], [name])

    def test_every_choice_can_be_built_as_described(self):
        for options in ([], ["-n", "4"], ["-w", "500", "-n", "4"], ["-w", "800"], ["--height", "750"], ["-t", "18.5"],
                        ["-w", "1500", "-n", "4", "--diagonal"], ["-w", "800", "-n", "5"], ["-w", "2000", "-n", "8"]):
            before = shoe_shelf.make_design(shelf(*options))
            possible = [c for c in check(shelf(*options))["choices"] if "changes" in c]
            self.assertTrue(possible, options)
            for c in possible:
                with self.subTest(options=options, view=c["view"], change=c["change"]):
                    changed = shelf(*options)
                    [change] = c["changes"]
                    self.assertEqual(change["to"] % 1, 0, "not a practical size")
                    self.assertEqual(getattr(changed, change["name"]), change["from"])
                    setattr(changed, change["name"], change["to"])
                    design = shoe_shelf.make_design(changed)
                    boards = design.board_pieces()
                    old, new = (dict(zip(("width", "depth", "height"), d.outside)) for d in (before, design))
                    self.assertEqual({size for size in old if old[size] != new[size]}, {c["change"]})
                    self.assertEqual((c["from"], c["to"]), (old[c["change"]], new[c["change"]]))
                    self.assertEqual(c["outside"], design.outside)
                    pair = new[c["change"]], new[c["keep"]]
                    self.assertAlmostEqual(max(pair) / min(pair) / GOLDEN, 1, delta=MARGIN)
                    self.assertEqual((c["settings"], c["boards"]), (len(cutting_order(boards, design.cut_first)), len(boards)))
                    self.assertLessEqual(warning_kinds(design.warn), warning_kinds(before.warn))

    def test_impractical_changes_get_a_reason(self):
        bench = choices(check(shelf("-n", "1")))                            # 1000 x 160 mm
        self.assertEqual(bench["Front", "width"], "The width would have to be about 259 mm, which changes it by more than 50%.")
        self.assertIn("about 618 mm, which changes it by more than 50%", bench["Front", "height"])
        short = choices(check(shelf("--stock", "1100")))                    # a wider shelf needs longer boards
        self.assertIn("about 1197 mm. Longest piece (1197 mm) is longer than the stock board", short["Front", "width"])

    def test_command_line(self):
        def run(*argv):
            out, err = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                code = golden_ratio.main(list(argv))
            return code, out.getvalue(), err.getvalue()

        text = run()[1]
        self.assertIn("| Front (width and height) | 1000 × 740 mm | 1.35 | 16% below |", text)
        self.assertIn("| front | width 1000 to 1192, keep the height | --width 1192 | 1192 × 320 × 740 mm |", text)
        self.assertIn("Not practical for the side, keeping the depth: The height would have to be about 518 mm.", text)
        self.assertIn("already have the golden ratio", run("--clear", "189", "-d", "382")[1])
        code, out, _ = run("--json", "--height", "750")
        self.assertEqual((code, json.loads(out)["now"]["outside"]), (0, [1000, 320, 750]))
        code, _, err = run("-d", "100")
        self.assertEqual(code, 1)
        self.assertIn("Cannot build this design", err)


if __name__ == "__main__":
    unittest.main()
