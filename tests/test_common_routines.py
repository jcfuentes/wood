import math
import unittest
import xml.etree.ElementTree as ET

from common.boards import BoardPlan, Part, cut_list
from common.drawing import INK, Isometric, Svg, cutting_plan, label_column
from common.guide_common import check_sizes, svg_document
from common.strength import SCREW_LENGTHS, longest_screw, most_force, most_post_force, round_down, sag, shortest_screw


def parts(*lengths, code="S"):
    return [Part(f"{code}{number}", code, length) for number, length in enumerate(lengths, 1)]


class BoardTests(unittest.TestCase):
    def test_parts_fill_the_boards_longest_first(self):
        plan = BoardPlan(parts(300, 500, 200, 480), stock=1000, kerf=3, trim=10)
        self.assertEqual(plan.board_pieces(), [[("S2", 500), ("S4", 480)], [("S1", 300), ("S3", 200)]])
        self.assertEqual([plan.free(board) for board in plan.boards], [4, 484])

    def test_a_part_may_use_a_whole_board_but_no_more(self):
        self.assertEqual(BoardPlan(parts(1000), 1000, 3, 0).free(parts(1000)), 0)
        self.assertEqual(len(BoardPlan(parts(987), 1000, 3, 10).boards), 1)
        with self.assertRaisesRegex(ValueError, "leaves 987 mm after the end trim"):
            BoardPlan(parts(988), 1000, 3, 10)

    def test_cut_list_groups_equal_parts(self):
        rows = cut_list(parts(300, 300, 250) + parts(90, code="E"), {"E": "End", "S": "Slat", "X": "Not used"})
        self.assertEqual(rows, [("E", "End", 90, 1, "E1"), ("S", "Slat", 300, 2, "S1 ... S2"), ("S", "Slat", 250, 1, "S3")])
        with self.assertRaisesRegex(ValueError, "no name for the parts with code S"):
            cut_list(parts(300), {"E": "End"})


class CheckTests(unittest.TestCase):
    def test_sizes(self):
        check_sizes([("width", 100, 60), ("hole", 5, 0)], [("kerf", 0)])
        for sizes, allowances, problem in (
            ([("width", 0, 60)], [], "width must be positive"),
            ([("width", 18, 60)], [], "did you mean 180"),
            ([("width", math.nan, 60)], [], "width must be a finite number"),
            ([], [("kerf", -1)], "kerf must not be negative"),
            ([], [("kerf", math.inf)], "kerf must be a finite number"),
        ):
            with self.subTest(problem=problem), self.assertRaisesRegex(ValueError, problem):
                check_sizes(sizes, allowances)

    def test_screws(self):
        self.assertEqual((longest_screw(40), shortest_screw(50), shortest_screw(50.5)), (35, 50, 60))
        self.assertIsNone(shortest_screw(SCREW_LENGTHS[-1] + 1))

    def test_sag(self):
        new, later, limit = sag(600, 0.05, 50, 20)              # 5 q L^4 / 384 E I, with I = 50 * 20^3 / 12
        self.assertAlmostEqual(new, 5 * 0.05 * 600 ** 4 / (384 * 9000 * 50 * 8000 / 12))
        self.assertEqual((later, limit), (2 * new, 2))
        self.assertAlmostEqual(sag(1200, 0.05, 50, 20)[0], 16 * new)

    def test_most_force(self):
        # 5.538 N/mm2 (18 * 0.6 / 1.3 / 1.5) on 50 * 20^2 / 6 mm3, 1 m long with the load in the middle
        self.assertAlmostEqual(most_force(250, 0.5, 50, 20), 5.53846 * 3333.333 / 250, places=2)
        self.assertAlmostEqual(most_force(250, 0.5, 50, 20, holes=10), 0.8 * most_force(250, 0.5, 50, 20))
        self.assertAlmostEqual(most_force(1, 0.5, 50, 20), 0.70092 * 1000 / 0.75, places=1)       # very short: shear
        self.assertAlmostEqual(most_post_force(10, 50, 20), 5538, delta=10)                         # very short: crushed
        self.assertAlmostEqual(most_post_force(3000, 50, 20), 3.14159 ** 2 * 1846.15 * 33333.3 / 9e6, delta=2)    # buckles
        self.assertEqual(most_post_force(500, 50, 20), most_post_force(500, 20, 50))
        self.assertEqual([round_down(kg) for kg in (0.9, 9.9, 10, 76.4, 80)], [0, 9, 10, 75, 80])


class DrawingTests(unittest.TestCase):
    def test_exploded_view_fits_its_frame(self):
        boxes = [(0, 400, 0, 20, 0, 90, "leg"), (0, 400, 100, 120, 0, 90, "leg"), (0, 20, 30, 90, 0, 90, "rail")]
        place = Isometric(boxes, 300, 200, 40, 50)
        for x0, x1, y0, y1, z0, z1, _ in boxes:
            for corner in ((x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)):
                px, py = place(*corner)
                self.assertTrue(40 - 1e-6 <= px <= place.right + 1e-6 and 50 - 1e-6 <= py <= place.bottom + 1e-6)
        self.assertLessEqual(place.right, 340 + 1e-6)
        self.assertLessEqual(place.bottom, 250 + 1e-6)
        svg = Svg(place.right + 100, place.bottom + 40, "Test view")
        place.draw(svg, boxes)
        self.assertEqual(ET.fromstring(svg.render().encode()).tag, "{http://www.w3.org/2000/svg}svg")
        self.assertEqual(len(svg.items), 9)                     # three visible sides of each box

    def test_labels_do_not_overlap(self):
        svg = Svg(200, 200, "Labels")
        label_column(svg, 100, [("low", (10, 52)), ("high", (10, 50))])
        texts = [ET.fromstring(item) for item in svg.items if item.startswith("<text")]
        self.assertEqual([text.text for text in texts], ["high", "low"])
        self.assertGreaterEqual(float(texts[1].get("y")) - float(texts[0].get("y")), 19)
        self.assertEqual(texts[0].get("fill"), INK)

    def test_cutting_plan_shows_every_part(self):
        plan = BoardPlan(parts(700, 600, 300), stock=1000, kerf=3, trim=10)
        text = cutting_plan(plan, {"S": "slat"}, [("slat", "S slats")]).render()
        for shown in (">S1<", ">S2<", ">S3<", ">Board 2<", ">end trim<", ">S slats<"):
            self.assertIn(shown, text)


class SharpDrawingTests(unittest.TestCase):
    def test_only_level_and_upright_lines_are_drawn_on_whole_pixels(self):
        def sharp(shape):
            return "crispEdges" in svg_document(10, 10, shape)

        self.assertTrue(sharp('<line x1="0" y1="2" x2="9" y2="2"/>'))
        self.assertTrue(sharp('<line x1="2" y1="0" x2="2" y2="9"/>'))
        self.assertTrue(sharp('<rect x="1" y="1" width="5" height="5" rx="0"/>'))
        self.assertFalse(sharp('<line x1="0" y1="0" x2="9" y2="5"/>'))
        self.assertFalse(sharp('<rect x="1" y="1" width="5" height="5" rx="2"/>'))


if __name__ == "__main__":
    unittest.main()
