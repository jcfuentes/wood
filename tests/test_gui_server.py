import re
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path

import birdhouse_guide
import shoe_shelf
from gui_server import PARAMETERS, InvalidRequest, build_command, configuration_summary, run_generator


class GuiServerTests(unittest.TestCase):
    def test_page_has_wood_branding_and_sourcing_section(self):
        html = (Path(__file__).resolve().parents[1] / "index.html").read_text()
        self.assertIn('id="wood-logo-title"', html)
        self.assertIn('id="wood-sources-title"', html)
        self.assertEqual(html.count("Retailer links coming soon"), 3)
        self.assertIn('id="configurations-markdown"', html)
        self.assertIn('href="/configurations.md"', html)

    def test_configuration_summary_includes_saved_generator_parameters(self):
        with tempfile.TemporaryDirectory() as output:
            with redirect_stdout(StringIO()):
                self.assertEqual(
                    birdhouse_guide.main([
                        "--width", "190", "--roof", "flat", "--kerf", "2.5",
                        "--trim", "15", "--name", "custom-house", "--out", output,
                    ]),
                    0,
                )
                self.assertEqual(
                    shoe_shelf.main([
                        "--robot-height", "80", "--diagonal", "--inline",
                        "--name", "custom-shelf", "--out", output,
                    ]),
                    0,
                )

            summary = configuration_summary(output)
            self.assertIn("Found 2 Markdown guide(s)", summary)
            self.assertIn("Source: `birdhouse/custom-house/custom-house-guide.md`", summary)
            self.assertIn("Source: `shoe-shelf/custom-shelf/custom-shelf-guide.md`", summary)
            for setting in (
                "| Board width | 190 mm |",
                "| Roof | flat |",
                "| Saw kerf | 2.5 mm |",
                "| End trim | 15 mm |",
                "| Robot vacuum height | 80 |",
                "| Back brace | diagonal |",
                "| SVG output | embedded in Markdown |",
                "| File name prefix | custom-house |",
            ):
                with self.subTest(setting=setting):
                    self.assertIn(setting, summary)

    def test_configuration_summary_reads_older_birdhouse_guides(self):
        with tempfile.TemporaryDirectory() as output:
            guide = Path(output) / "older-guide.md"
            guide.write_text(
                "# Birdhouse for tits: build and maintenance guide\n\n"
                "Generated for boards **16 cm wide, 2 cm thick and 150 cm long**.\n\n"
                "|  |  |\n|---|---|\n| Roof | flat, tilted back by 3 cm |\n"
                "| Entrance | Ø28 mm, 20 cm from the bottom |\n\n"
                "The saw blade turns about **3 mm** of wood into sawdust.\n"
                "Board 1: first cut 1 cm off the end.\n",
                encoding="utf-8",
            )
            summary = configuration_summary(output)
            self.assertIn("| Stock boards | 16 cm wide, 2 cm thick and 150 cm long |", summary)
            self.assertIn("| Roof | flat, tilted back by 3 cm |", summary)
            self.assertIn("| Saw kerf | 3 mm |", summary)
            self.assertIn("| End trim | 1 cm |", summary)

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
            "width": 900,
            "levels": 4,
            "height": 1100,
            "robot_height": 80,
            "diagonal": True,
            "no_brace": True,
            "inline": True,
        })
        for flag, value in (
            ("-w", "900.0"),
            ("-n", "4"),
            ("--clear", "250.0"),
            ("--height", "1100.0"),
            ("--robot-height", "80.0"),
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
            self.assertTrue(birdhouse["ok"], birdhouse["message"])
            self.assertTrue((Path(output) / "birdhouse/flat-house/flat-house-guide.md").is_file())
            self.assertTrue((Path(output) / "birdhouse/flat-house/flat-house-cut-plan.svg").is_file())

        with tempfile.TemporaryDirectory() as output:
            shelf = run_generator("shoe_shelf", {
                "out": output,
                "name": "test-shelf",
                "robot_height": 200,
                "inline": True,
            })
            self.assertTrue(shelf["ok"], shelf["message"])
            guide = Path(output) / "shoe-shelf/test-shelf/test-shelf-guide.md"
            self.assertTrue(guide.is_file())
            self.assertIn("Robot clearance is less than robot height + 10 mm.", guide.read_text())
            self.assertEqual(list(Path(output).rglob("*.svg")), [])

    def test_rejects_unknown_options_and_unsafe_file_prefixes(self):
        with self.assertRaisesRegex(InvalidRequest, "Unsupported parameter"):
            build_command("birdhouse", {"unknown": "value"})
        with self.assertRaisesRegex(InvalidRequest, "name must contain"):
            build_command("birdhouse", {"name": "../outside"})


if __name__ == "__main__":
    unittest.main()
