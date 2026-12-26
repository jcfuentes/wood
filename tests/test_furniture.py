import contextlib
import dataclasses
import io
import json
import tempfile
import unittest
from pathlib import Path

from common.furniture import Option
from models import MODELS

BIRDHOUSE = MODELS["birdhouse"]


def with_options(*options):
    return dataclasses.replace(BIRDHOUSE, options=(*BIRDHOUSE.options, *options), settings=None)


class ModelTests(unittest.TestCase):
    def test_every_model_is_complete(self):
        for key, model in MODELS.items():
            with self.subTest(model=key):
                self.assertEqual(key, model.key)
                args = model.parse_arguments([])
                for option in model.options:
                    self.assertEqual(getattr(args, option.name), option.default)
                self.assertEqual((args.name, args.out), (model.folder, ".artifacts"))
                design = model.make_design(args)
                self.assertEqual((len(design.outside), design.warn), (3, []))
                self.assertLessEqual(set(model.adjustable(args)), {option.name for option in model.options})
                self.assertTrue((Path(__file__).resolve().parents[1] / "src" / model.script).is_file())

    def test_an_incomplete_model_is_refused(self):
        extra = Option("width", "size", 1.0, "", "Width")
        for change, problem in (
            ({"options": BIRDHOUSE.options[1:]}, "missing options: width"),
            ({"options": (*BIRDHOUSE.options, extra)}, "options used twice: width"),
            ({"options": (*BIRDHOUSE.options, Option("x", "colour", "", "", "X"))}, "unknown kinds of option: colour"),
            ({"board": {"thickness": "thickness", "width": "width"}}, "missing board sizes: length"),
        ):
            with self.subTest(problem=problem), self.assertRaisesRegex(ValueError, problem):
                dataclasses.replace(BIRDHOUSE, **change)

    def test_sizes_must_be_positive(self):
        for key, option in (("birdhouse", "--height"), ("shoe_shelf", "--stock-width"), ("shoe_shelf", "--height")):
            with contextlib.redirect_stderr(io.StringIO()) as errors, self.assertRaises(SystemExit):
                MODELS[key].parse_arguments([option, "0"])
            self.assertIn(f"{option} must be positive", errors.getvalue())

    def test_a_new_option_reaches_the_command_line_the_guide_and_the_settings_file(self):
        model = with_options(Option("perch_length", "size", 40.0, "perch in mm", "Perch length", unit="mm"),
                             Option("painted", "bool", False, "paint it", "Painted"),
                             Option("post", "optional_size", None, "post in mm", "Post", unit="mm"))
        args = model.parse_arguments(["--perch-length", "55.5", "--painted"])
        rows = {item["label"]: (item["value"], item["unit"]) for item in model.design_settings(model.make_design(args), args)}
        self.assertEqual((rows["Perch length"], rows["Painted"], rows["Post"]), ((55.5, "mm"), ("yes", ""), ("not set", "")))
        with tempfile.TemporaryDirectory() as output, contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(model.main(["--perch-length", "55.5", "--out", output]), 0)
            saved = json.loads((Path(output) / "birdhouse/birdhouse/birdhouse-settings.json").read_text())
        self.assertEqual(saved["parameters"]["perch_length"], 55.5)

    def test_options_in_one_group_exclude_each_other(self):
        model = with_options(Option("oiled", "bool", False, "", "Oiled", group="Finish"),
                             Option("waxed", "bool", False, "", "Waxed", group="Finish"))
        self.assertTrue(model.parse_arguments(["--waxed"]).waxed)
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            model.parse_arguments(["--waxed", "--oiled"])


if __name__ == "__main__":
    unittest.main()
