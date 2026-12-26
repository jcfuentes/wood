import unittest
import xml.etree.ElementTree as ET

from common.brand import STRIP, sign_drawing
from common.guide_common import svg_document
from common.guide_document import Guide, to_markdown, to_page

SVG = "{http://www.w3.org/2000/svg}"


class BrandTests(unittest.TestCase):
    def test_mark_is_below_the_drawing(self):
        root = ET.fromstring(sign_drawing(svg_document(300, 200, '<circle r="5"/>'), "Box model 1.0").encode())
        self.assertEqual(root.get("viewBox"), f"0 0 300 {200 + STRIP}")
        self.assertEqual(root.get("height"), str(200 + STRIP))
        icon = root.find(SVG + "svg")
        self.assertGreaterEqual(float(icon.get("y")), 200)
        self.assertIsNotNone(root.find(SVG + "circle"))
        self.assertEqual("".join(root.find(SVG + "text").itertext()), "Wood · Box model 1.0")

    def test_other_text_is_refused(self):
        with self.assertRaises(ValueError):
            sign_drawing("<svg></svg>", "Box model 1.0")

    def test_guides_carry_the_icon(self):
        guide = Guide()
        guide.heading(1, "Box")
        page = to_page(guide, "Box")
        self.assertIn('<link rel="icon"', page)
        self.assertIn("<title>Wood woodpecker</title>", page)
        self.assertIn("<title>Wood woodpecker</title>", to_markdown(guide, embed=True))


if __name__ == "__main__":
    unittest.main()
