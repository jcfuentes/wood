import unittest

import birdhouse_guide
from common.cutting_order import add_cutting_order, cutting_order, stop_settings
from common.guide_document import Guide, to_markdown
from shelf.shoe_shelf_model import Params, Shelf


def designs():
    """(name, pieces per board, all piece lengths, usable board length, kerf after a board's last piece, length cut first)"""
    for options in ({}, {"width": 1500, "levels": 4, "diagonal": True}, {"width": 500, "levels": 1, "no_brace": True},
                    {"stock": 3000, "kerf": 2.5}, {"stock": 1000, "trim": 0}, {"trim": 40}, {"levels": 5, "clear": 200},
                    {"spacer_sets": 6}, {"spacer_sets": 0}, {"robot": 90, "spacer_sets": 2}):
        shelf = Shelf(Params(**options))
        yield f"shelf {options}", shelf.board_pieces(), [p[2] for p in shelf.pieces()], shelf.p.stock - shelf.plan().start, shelf.p.kerf, 0, shelf.cut_first
    for args in ((180, 1200, 20, 240, "gable", 3, 10, 28), (160, 1500, 20, 240, "flat", 3, 10, 28),
                 (180, 600, 20, 240, "gable", 3, 10, 28), (180, 3000, 18, 240, "flat", 3, 0, 28)):
        box = birdhouse_guide.Design(*args)
        usable = box.L - box.trim - box.kerf
        yield f"birdhouse {args}", box.board_pieces(), [p.length for p in box.pieces], usable, box.kerf, box.kerf, None


class CuttingOrderTests(unittest.TestCase):
    def test_lengths_are_cut_from_all_boards_longest_first(self):
        boards = [[("A", 500), ("B", 200)], [("C", 500), ("D", 300), ("E", 200), ("F", 200)]]
        self.assertEqual(cutting_order(boards), [
            (500, [(1, ["A"]), (2, ["C"])]), (300, [(2, ["D"])]), (200, [(1, ["B"]), (2, ["E", "F"])])])
        self.assertEqual(stop_settings(boards), {500: 1, 300: 2, 200: 3})
        with self.assertRaisesRegex(ValueError, "board 1 is not filled"):
            cutting_order([[("A", 200), ("B", 500)]])

    def test_one_length_can_go_before_the_longest(self):
        boards = [[("P", 200), ("A", 500), ("B", 300)], [("C", 500)]]
        self.assertEqual(cutting_order(boards, 200), [(200, [(1, ["P"])]), (500, [(1, ["A"]), (2, ["C"])]), (300, [(1, ["B"])])])
        self.assertEqual(stop_settings(boards, 200), {200: 1, 500: 2, 300: 3})
        with self.assertRaisesRegex(ValueError, "board 1 is not filled"):
            cutting_order(boards)

    def test_following_the_order_makes_every_piece_from_the_planned_boards(self):
        for name, boards, lengths, usable, kerf, last_kerf, first in designs():
            with self.subTest(design=name):
                stages = cutting_order(boards, first)
                settings = [length for length, _ in stages]
                longest = sorted({round(length, 2) for length in lengths}, reverse=True)
                self.assertEqual(settings, [first, *(n for n in longest if n != first)] if first else longest)
                left, cut = [usable + kerf - last_kerf] * len(boards), []
                for length, cuts in stages:
                    for board, names in cuts:
                        for _ in names:
                            left[board - 1] -= length + kerf
                            self.assertGreaterEqual(left[board - 1], -0.05, f"board {board} is too short")
                            cut.append(length)
                self.assertEqual(sorted(cut), sorted(round(length, 2) for length in lengths))

    def test_guide_names_each_setting_and_piece(self):
        guide = Guide()
        add_cutting_order(guide, [[("Side", 270), ("Side", 270), ("Floor", 120.5)]], width=320, thickness=20, kerf=3,
                          first="Square the ends.")
        text = to_markdown(guide)
        self.assertIn("**2 settings**", text)
        self.assertIn("**Setting 1: 270 mm** (2 pieces)\n\n- [ ] Board 1: 2 × Side", text)
        self.assertIn("**Setting 2: 120.5 mm** (1 piece)\n\n- [ ] Board 1: Floor", text)
        self.assertIn("too large for that jig", text)
        self.assertNotIn("angled", text)
        self.assertIn("Short pieces: setting 2 (120.5 mm)", text)
        self.assertIn("(cutting-hints.html)", text)

    def test_long_pieces_need_no_hint_about_short_ones(self):
        guide = Guide()
        add_cutting_order(guide, [[("Side", 500), ("End", 200)]], width=50, thickness=20, kerf=3, first="Square the ends.")
        self.assertNotIn("Short pieces", to_markdown(guide).replace("Cutting hints: short pieces", ""))


if __name__ == "__main__":
    unittest.main()
