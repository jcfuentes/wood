import unittest

import shoe_shelf
from common.guide_document import to_markdown
from shelf.shoe_shelf_guide import build


def shelf(*options):
    return shoe_shelf.make_design(shoe_shelf.parse_arguments(list(options)))


def guide(*options):
    args = shoe_shelf.parse_arguments(list(options))
    return to_markdown(build(shoe_shelf.make_design(args), args))


def spacers(design):
    return [part.length for part in design.pieces() if part.code == "P"]


class SpacerTests(unittest.TestCase):
    def test_a_set_has_one_spacer_for_each_pocket_of_a_leg(self):
        self.assertEqual(spacers(shelf()), [120] * 3)
        self.assertEqual(len(spacers(shelf("-n", "4", "--spacer-sets", "2"))), 8)
        self.assertEqual(spacers(shelf("--spacer-sets", "0")), [])
        for sets in ("-1", "7"):
            with self.assertRaisesRegex(ValueError, "spacer sets must be from 0 to 6"):
                shelf("--spacer-sets", sets)

    def test_spacers_share_a_setting_when_a_part_has_a_safe_length(self):
        for options, length in (((), 120), (("--robot", "90"), 120), (("--robot", "150"), 150), (("--robot", "40", "--clear", "100"), 120)):
            with self.subTest(options=options):
                self.assertEqual(shelf(*options).spacer_len, length)
        self.assertEqual(shelf("--robot", "60", "-d", "200").spacer_len, 159)

    def test_spacers_are_cut_from_a_long_board_before_the_rest(self):
        for options in ((), ("--spacer-sets", "6"), ("--robot", "90")):
            design = shelf(*options)
            for board in design.plan().boards:
                codes = [part.code for part in board]
                if "P" in codes:
                    before = board[:codes.index("P")]
                    self.assertTrue(all(part.length == design.spacer_len for part in before))

    def test_the_guide_cuts_and_checks_them_first(self):
        text = guide()
        self.assertIn("| P | Spacer (a helper, not part of the shelf) | 120 | 3 | P1 ... P3 |", text)
        self.assertIn("**Setting 1: 120 mm** (9 pieces)", text)
        self.assertLess(text.index("**Stop here and check the spacers**"), text.index("**Setting 2: 1000 mm**"))
        self.assertIn("5 settings", text)                  # as many as without spacers
        self.assertIn("--spacer-sets 1", text)
        self.assertNotIn("Stop here and check", guide("--spacer-sets", "0"))

    def test_the_guide_says_when_spacers_need_another_board(self):
        self.assertEqual(shelf().boards_for_spacers(), 0)
        self.assertNotIn("Extra wood for the spacers", guide())
        self.assertEqual(shelf("--spacer-sets", "6").boards_for_spacers(), 1)
        self.assertIn("this plan has 1 more board.", guide("--spacer-sets", "6"))


if __name__ == "__main__":
    unittest.main()
