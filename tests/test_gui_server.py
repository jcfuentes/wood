import re
import tempfile
import unittest
from pathlib import Path

from gui_server import PARAMETERS, InvalidRequest, build_command, run_generator


class GuiServerTests(unittest.TestCase):
    def test_page_has_wood_branding_and_sourcing_section(self):
        html = (Path(__file__).resolve().parents[1] / "index.html").read_text()
        self.assertIn('id="wood-logo-title"', html)
        self.assertIn('id="wood-sources-title"', html)
        self.assertEqual(html.count("Retailer links coming soon"), 3)

    def test_html_forms_expose_every_supported_parameter(self):
        html = (Path(__file__).resolve().parents[1] / "index.html").read_text()
        for script, parameters in PARAMETERS.items():
            with self.subTest(script=script):
                form = re.search(
                    rf'<form data-script="{re.escape(script)}">(.*?)</form>',
                    html,
                    re.DOTALL,
                )
                self.assertIsNotNone(form)
                names = set(re.findall(r'\bname="([^"]+)"', form.group(1)))
                self.assertEqual(names, set(parameters))

    def test_command_includes_numeric_and_boolean_options(self):
        command = build_command("shoe_shelf", {
            "width": 90,
            "levels": 4,
            "height": 110,
            "robot_height": 8,
            "diagonal": True,
            "no_brace": True,
            "inline": True,
        })
        for flag, value in (
            ("-w", "90.0"),
            ("-n", "4"),
            ("--clear", "25.0"),
            ("--height", "110.0"),
            ("--robot-height", "8.0"),
        ):
            with self.subTest(flag=flag):
                index = command.index(flag)
                self.assertEqual(command[index + 1], value)
        self.assertIn("--diagonal", command)
        self.assertIn("--no-brace", command)
        self.assertIn("--inline", command)

    def test_run_generators_with_custom_options(self):
        with tempfile.TemporaryDirectory() as output:
            birdhouse = run_generator("birdhouse", {
                "roof": "flat",
                "out": output,
                "name": "flat-house",
            })
            self.assertTrue(birdhouse["ok"], birdhouse["stderr"])
            self.assertTrue((Path(output) / "flat-house-guide.md").is_file())
            self.assertTrue((Path(output) / "flat-house-cut-plan.svg").is_file())

        with tempfile.TemporaryDirectory() as output:
            shelf = run_generator("shoe_shelf", {
                "out": output,
                "name": "test-shelf",
                "robot_height": 20,
                "inline": True,
            })
            self.assertTrue(shelf["ok"], shelf["stderr"])
            guide = Path(output) / "test-shelf-guide.md"
            self.assertTrue(guide.is_file())
            self.assertIn("Robot clearance is less than robot height + 1 cm.", guide.read_text())
            self.assertEqual(list(Path(output).glob("*.svg")), [])

    def test_rejects_unknown_options_and_unsafe_file_prefixes(self):
        with self.assertRaisesRegex(InvalidRequest, "Unsupported parameter"):
            build_command("birdhouse", {"unknown": "value"})
        with self.assertRaisesRegex(InvalidRequest, "name must contain"):
            build_command("birdhouse", {"name": "../outside"})


if __name__ == "__main__":
    unittest.main()
