"""The calculations of the tray that would go wrong in the workshop."""

import unittest

from common.brand import RESOURCES
from common.guide_common import fmt
from tray import EDGE, SCREW_CLEARANCE, SCREW_SPACING, TRAY


def make(*options):
    return TRAY.make_design(TRAY.parse_arguments(options))


SIZES = ((), ("--depth", "191"), ("--depth", "420", "--stock-width", "120"), ("--stock-width", "74"),
         ("--thickness", "27", "--stock-width", "95"), ("--thickness", "12", "--slat-gap", "0"))


class TrayTests(unittest.TestCase):
    def test_the_parts_add_up_to_the_outside_size(self):
        for options in SIZES:
            with self.subTest(options=options):
                tray = make(*options)
                lengths = {part.id: part.length for part in tray.parts}
                self.assertAlmostEqual(lengths["E1"] + 2 * tray.t, tray.D)
                self.assertAlmostEqual(tray.slats * tray.w + (tray.slats - 1) * tray.gap, tray.D)
                self.assertEqual(tray.outside, (lengths["F1"], tray.D, tray.w + tray.t))

    def test_screws_do_not_meet_or_come_out(self):
        for options in SIZES:
            with self.subTest(options=options):
                tray = make(*options)
                low, high = tray.corner_screws
                self.assertGreaterEqual(low - (tray.screw - tray.t), SCREW_CLEARANCE)     # above the upright screws
                self.assertGreaterEqual(high - low, SCREW_SPACING)
                self.assertGreaterEqual(tray.w - high, EDGE)
                upright = [y for slat in range(tray.slats) for y in tray.slat_screws(slat)]
                self.assertEqual(upright, sorted(upright))
                self.assertGreater(min(b - a for a, b in zip(upright, upright[1:])), 10)
                self.assertGreaterEqual(upright[0] - tray.t, 10)                          # inside the end, not the front
                self.assertGreaterEqual(tray.D - tray.t - upright[-1], 10)
                self.assertEqual(tray.screws, 8 + 2 * len(upright))

    def test_the_default_tray_needs_one_board(self):
        self.assertEqual(len(make().board_pieces()), 1)

    def test_help_drawings_show_the_default_sizes(self):
        tray = make()
        for name, texts in (("tray-size", (f"width {fmt(tray.W)} mm", f"{fmt(tray.D)} mm")),
                            ("tray-slat-gap", (f"at least 5 mm, here {fmt(tray.gap)} mm",)), ("tray-load", ("10 kg",))):
            drawing = (RESOURCES / "help" / f"{name}.svg").read_text(encoding="utf-8")
            for text in texts:
                self.assertIn(text, drawing)

    def test_impossible_trays_are_refused_with_a_reason(self):
        for options, reason in ((("--depth", "190"), "at least two slats, so 191 mm"),
                                (("--stock-width", "73"), "at least 74 mm"),
                                (("--thickness", "10"), "at least 12 mm")):
            with self.subTest(options=options), self.assertRaisesRegex(ValueError, reason):
                make(*options)

    def test_a_heavy_load_gives_a_warning(self):
        self.assertEqual(make().warn, [])
        self.assertIn("use thicker boards", make("--width", "1500", "--load", "60").warn[0])


if __name__ == "__main__":
    unittest.main()
