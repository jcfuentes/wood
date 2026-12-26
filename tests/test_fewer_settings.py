import contextlib
import io
import itertools
import json
import unittest

import birdhouse_guide
import fewer_settings
import shoe_shelf
from cutting_order import cutting_order
from fewer_settings import suggest
from guide_common import warning_kinds


def shelf(*options):
    return shoe_shelf.parse_arguments(options)


def changes(found):
    return [{change["name"]: change["to"] for change in s["changes"]} for s in found["suggestions"]]


class FewerSettingsTests(unittest.TestCase):
    def test_default_shelf_joins_the_rails_and_blocks(self):
        found = shoe_shelf.suggest_sizes(shelf())
        self.assertEqual(found["now"]["settings"], [1000, 740, 279, 270, 120])
        self.assertEqual(changes(found), [{"depth": 311}, {"clear": 259}])
        self.assertEqual([s["settings"] for s in found["suggestions"]], [[1000, 740, 270, 120], [1000, 758, 279, 120]])

    def test_a_set_total_height_is_changed_instead_of_the_ignored_clear_height(self):
        found = shoe_shelf.suggest_sizes(shelf("--height", "750"))
        names = {name for change in changes(found) for name in change}
        self.assertIn("height", names)
        self.assertNotIn("clear", names)

    def test_every_suggestion_can_be_built_as_described(self):
        for module, arguments in ((shoe_shelf, []), (shoe_shelf, ["-w", "1500", "-n", "4", "--diagonal"]),
                                  (shoe_shelf, ["-n", "8", "-w", "2000"]), (shoe_shelf, ["-w", "790", "--robot", "111"]),
                                  (shoe_shelf, ["-t", "18.5", "--fit", "0.5"]),
                                  (birdhouse_guide, []), (birdhouse_guide, ["--roof", "flat"])):
            args = module.parse_arguments(arguments)
            before = module.make_design(args)
            found = module.suggest_sizes(args)
            with self.subTest(arguments=arguments):
                self.assertTrue(found["suggestions"])
                for s in found["suggestions"]:
                    changed = module.parse_arguments(arguments)
                    for change in s["changes"]:
                        self.assertLessEqual(abs(change["to"] - change["from"]), fewer_settings.LIMIT)
                        self.assertEqual(change["to"] * 2 % 1, 0, "not a practical size")
                        setattr(changed, change["name"], change["to"])
                    design = module.make_design(changed)
                    boards = design.board_pieces()
                    self.assertEqual([length for length, _ in cutting_order(boards)], s["settings"])
                    self.assertLess(len(s["settings"]), len(found["now"]["settings"]))
                    self.assertEqual(len(boards), s["boards"])
                    self.assertLessEqual(warning_kinds(getattr(design, "warn", [])),
                                         warning_kinds(getattr(before, "warn", [])))

    def test_finds_as_few_settings_as_trying_every_size(self):
        cases = [(shoe_shelf, options, names, 12) for options, names in (
            ([], ("depth", "clear")), (["-w", "745"], ("width", "clear")), (["-d", "165"], ("depth", "robot")),
            (["--robot", "262"], ("robot", "clear")), (["--height", "750"], ("depth", "height")))]
        cases += [(birdhouse_guide, ["-w", width, "--roof", roof], ("height",), 30)
                  for width in ("160", "180", "195", "220") for roof in ("gable", "flat")]
        for module, options, names, limit in cases:
            args = module.parse_arguments(options)
            allowed = warning_kinds(getattr(module.make_design(args), "warn", []))
            fewest = 99
            for step in itertools.product(range(-limit, limit + 1), repeat=len(names)):
                tried = module.parse_arguments(options)
                for name, change in zip(names, step):
                    setattr(tried, name, getattr(args, name) + change)
                try:
                    design = module.make_design(tried)
                except ValueError:
                    continue
                if warning_kinds(getattr(design, "warn", [])) <= allowed:
                    fewest = min(fewest, len(cutting_order(design.board_pieces())))
            found = suggest(module.make_design, args, {name: name for name in names}, limit)
            best = min([len(found["now"]["settings"])] + [len(s["settings"]) for s in found["suggestions"]])
            with self.subTest(options=options):
                self.assertEqual(best, fewest)

    def test_sizes_that_cause_a_new_warning_are_not_suggested(self):
        # 175 mm would match the blocks, but leaves too little room above the robot vacuum.
        args = shelf("--clear", "155", "--robot", "182", "--robot-height", "168", "-n", "2")
        self.assertEqual(shoe_shelf.make_design(args).warn, [])
        self.assertFalse([c for c in changes(shoe_shelf.suggest_sizes(args)) if c.get("robot", 182) < 178])

    def test_guides_show_suggestions_only_when_there_are_some(self):
        for options, shown in (([], True), (["--depth", "311"], False)):
            args = shelf(*options)
            guide, _ = shoe_shelf.build(shoe_shelf.make_design(args), args, shoe_shelf.suggest_sizes(args))
            self.assertEqual("Fewer settings are possible" in shoe_shelf.to_markdown(guide), shown, options)

    def test_command_line(self):
        def run(*argv):
            out, err = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                code = fewer_settings.main(list(argv))
            return code, out.getvalue(), err.getvalue()

        self.assertIn("--depth 311 (was 320)", run("shoe_shelf")[1])
        self.assertIn("No change of up to 5 mm", run("shoe_shelf", "--limit", "5")[1])
        code, out, _ = run("birdhouse", "--json", "-l", "1500")
        self.assertEqual((code, json.loads(out)["suggestions"][0]["changes"][0]["to"]), (0, 260))
        code, _, err = run("birdhouse", "-w", "100")
        self.assertEqual(code, 1)
        self.assertIn("Cannot build this design", err)


if __name__ == "__main__":
    unittest.main()
