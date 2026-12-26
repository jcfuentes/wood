import json
import re
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path

import birdhouse_guide
from common.brand import RESOURCES
from gui_form import page
from gui_server import InvalidRequest, build_command, configuration_summary, run_generator
import lumber
from models import MODELS
from shelf.shoe_shelf_model import Params, Shelf
import shoe_shelf


class GuiServerTests(unittest.TestCase):
    def test_page_has_wood_branding_and_sourcing_section(self):
        html = page()
        self.assertIn('class="brand-mark" src="/icon.svg"', html)
        self.assertIn('id="wood-sources-title"', html)
        self.assertEqual(html.count("Retailer links coming soon"), 2)
        self.assertIn(lumber.SHOP["url"], html)
        self.assertIn('id="configurations-summary"', html)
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
            self.assertIn("Found 2 saved design(s)", summary)
            self.assertIn("Source: `birdhouse/custom-house/custom-house-settings.json`", summary)
            self.assertIn("Source: `shoe-shelf/custom-shelf/custom-shelf-settings.json`", summary)
            for setting in (
                f"| Model version | {birdhouse_guide.VERSION} |",
                "| Board width | 190 mm |",
                "| Roof | flat |",
                "| Saw kerf | 2.5 mm |",
                "| End trim | 15 mm |",
                "| Robot vacuum height | 80 mm |",
                "| Back brace | diagonal |",
                "| Drawings | embedded in the guide |",
                "| Design name | custom-house |",
            ):
                with self.subTest(setting=setting):
                    self.assertIn(setting, summary)

    def test_configuration_summary_lists_guides_without_settings(self):
        with tempfile.TemporaryDirectory() as output:
            (Path(output) / "older-guide.md").write_text("# Birdhouse\n", encoding="utf-8")
            summary = configuration_summary(output)
        self.assertIn("## Older guides", summary)
        self.assertIn("- `older-guide.md`", summary)

    def test_configuration_summary_survives_damaged_and_unusual_files(self):
        with tempfile.TemporaryDirectory() as output:
            folder = Path(output)
            (folder / "broken-settings.json").write_text("{", encoding="utf-8")
            (folder / "binary-settings.json").write_bytes(b"\xff\xfe")
            (folder / "list-settings.json").write_text("[]", encoding="utf-8")
            (folder / "pipe-settings.json").write_text(json.dumps({
                "format": 1, "generator": "birdhouse", "title": "T", "name": "pipe",
                "settings": [{"label": "Roof|style", "value": "a|b", "unit": ""}]}), encoding="utf-8")
            summary = configuration_summary(output)
        self.assertEqual(summary.count("was skipped"), 3)
        self.assertIn("| Roof\\|style | a\\|b |", summary)
        self.assertIn("| Model version | not recorded |", summary)

    def test_empty_summary(self):
        with tempfile.TemporaryDirectory() as output:
            self.assertIn("Generate a birdhouse", configuration_summary(output))
            self.assertIn("Generate a birdhouse", configuration_summary(Path(output) / "missing"))

    def test_html_forms_expose_every_supported_parameter(self):
        html = page()
        for script, model in MODELS.items():
            with self.subTest(script=script):
                form = re.search(
                    rf'<form data-script="{re.escape(script)}"[^>]*>(.*?)</form>',
                    html,
                    re.DOTALL,
                )
                self.assertIsNotNone(form)
                names = set(re.findall(r'\bname="([^"]+)"', form.group(1)))
                self.assertEqual(names, {option.name for option in model.options})

    def test_forms_start_with_the_default_values(self):
        html = page()
        for value in ('id="shoe-shelf-stock-width" name="stock_width" type="number" step="any" value="50" required',
                      'id="shoe-shelf-levels" name="levels" type="number" step="1" value="3" required',
                      'name="height" type="number" step="any" placeholder="Use clear height"',
                      '<option value="gable" selected>', 'name="name" value="shoe-shelf"',
                      'data-board="{&quot;thickness&quot;: &quot;thickness&quot;, &quot;width&quot;: &quot;stock_width&quot;'):
            self.assertIn(value, html)
        self.assertEqual(html.count('type="checkbox" data-group="Back brace"'), 2)
        self.assertEqual(re.findall(r'aria-labelledby="[a-z-]+-tab"( hidden)?>', html), ["", " hidden", " hidden"])
        identifiers = re.findall(r' id="([^"]+)"', html)
        self.assertEqual(len(identifiers), len(set(identifiers)))

    def test_size_and_construction_settings_are_explained(self):
        html = page()
        balloons = re.findall(r'<div class="balloon" id="([^"]+)" popover', html)
        self.assertEqual(len(balloons), len(set(balloons)))
        self.assertEqual(set(re.findall(r'popovertarget="([^"]+)"', html)), set(balloons))
        for script, title, count in (("birdhouse", "Design and materials", 9), ("shoe_shelf", "Shelf dimensions", 7),
                                     ("shoe_shelf", "Stock and construction", 10), ("tray", "Tray dimensions", 3),
                                     ("tray", "Stock and construction", 7)):
            form = html[html.index(f'<form data-script="{script}"'):]
            section = re.search(rf'>{title}</h3>(.*?)<div class="divider">', form, re.DOTALL).group(1)
            fields = section.split('<div class="field">')[1:]
            self.assertEqual(len(fields), count)
            for field in fields:
                with self.subTest(field=re.search(r'name="([^"]+)"', field).group(1)):
                    self.assertIn('popovertarget="help-', field)
        self.assertIn('popovertarget="help-back-brace"', html)

    def test_shelf_drawings_show_the_default_sizes(self):
        shelf = Shelf(Params())
        for name, size in (("shelf-width", f"{shelf.W:g} mm"), ("shelf-depth", f"{shelf.D:g} mm"),
                           ("clear-height", f"{shelf.clear:g} mm"), ("total-height", f"{shelf.H:g} mm"),
                           ("floor-to-rail", f"{shelf.robot:g}"), ("robot-height", f"{shelf.p.robot_height:g}")):
            with self.subTest(drawing=name):
                self.assertIn(f">{size}</text>", (RESOURCES / "help" / f"{name}.svg").read_text(encoding="utf-8"))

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
            ("--width", "900.0"),
            ("--levels", "4"),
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
