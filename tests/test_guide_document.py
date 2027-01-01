import unittest
import xml.etree.ElementTree as ET

from common.guide_document import Guide, to_html, to_markdown, to_page

SVG = '<?xml version="1.0"?>\n<svg xmlns="http://www.w3.org/2000/svg"><text>A</text></svg>'


def sample():
    guide = Guide()
    guide.heading(1, "Box <1>")
    guide.text("Use **20 x 50** boards & `--fit`, 2 * 3 * 4.")
    guide.bullet("one")
    guide.bullet("two")
    guide.step("first")
    guide.check("saw")
    guide.table(["Part", "Qty"], [("a|b", 4)])
    guide.note("Warnings", ["too **thin**"])
    guide.code("run <x>")
    guide.figure("Front view", "front.svg", SVG)
    return guide


class GuideDocumentTests(unittest.TestCase):
    def test_markdown(self):
        self.assertEqual(to_markdown(sample()), "\n\n".join([
            "# Box <1>",
            "> Keep this file and the `.svg` files in the same folder so the images show up.",
            "Use **20 x 50** boards & `--fit`, 2 * 3 * 4.",
            "- one\n- two", "1. first", "- [ ] saw",
            "| Part | Qty |\n|---|---|\n| a\\|b | 4 |",
            "> **Warnings**\n>\n> - too **thin**",
            "```\nrun <x>\n```",
            "![Front view](front.svg)"]) + "\n")

    def test_embedded_drawings_need_no_files(self):
        text = to_markdown(sample(), embed=True)
        self.assertIn("\n<svg ", text)
        for unwanted in ("front.svg", "Keep this file", "<?xml"):
            self.assertNotIn(unwanted, text)

    def test_html(self):
        html = to_html(sample())
        for expected in ("<h1>Box &lt;1&gt;</h1>",
                         "<p>Use <strong>20 x 50</strong> boards &amp; <code>--fit</code>, 2 * 3 * 4.</p>",
                         "<li>one</li>\n<li>two</li>", "<ol>\n<li>first</li>", "<td>a|b</td>",
                         "<li>too <strong>thin</strong></li>", "<pre>run &lt;x&gt;</pre>", "<svg "):
            self.assertIn(expected, html)
        self.assertNotIn("<?xml", html)

    def test_index_links_to_every_section(self):
        guide = Guide()
        guide.heading(1, "Box")
        guide.index()
        for level, text in ((2, "1. Parts & tools"), (3, "1.1 Top"), (3, "Top view"), (2, "Checks"), (2, "Checks")):
            guide.heading(level, text)
        self.assertIn("**Contents**\n\n- [1. Parts & tools](#1-parts--tools)\n  - [1.1 Top](#11-top)\n  - [Top view](#top-view)\n"
                      "- [Checks](#checks)\n- [Checks](#checks-1)\n", to_markdown(guide))
        page = ET.fromstring(f"<body>{to_html(guide)}</body>")
        links = [(link.get("href"), link.text) for link in page.iterfind(".//nav//a")]
        self.assertEqual(links, [("#" + h.get("id"), h.text) for h in page if h.tag in ("h2", "h3")])
        self.assertEqual(len(page.findall("nav/ul/li")), 3)
        self.assertEqual(len(page.findall("nav/ul/li/ul/li")), 2)

    def test_no_names_without_an_index(self):
        self.assertNotIn(" id=", to_html(sample()))

    def test_page_is_complete(self):
        page = to_page(sample(), "A & B")
        self.assertTrue(page.startswith("<!doctype html>"))
        self.assertIn("<title>A &amp; B</title>", page)
        body = page[page.index("<body>"):page.index("</body>")] + "</body>"
        ET.fromstring(body.replace('type="checkbox">', 'type="checkbox"/>'))      # balanced markup


if __name__ == "__main__":
    unittest.main()
