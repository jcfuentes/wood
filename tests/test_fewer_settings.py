import contextlib
import io
import itertools
import json
import tempfile
import unittest
from pathlib import Path

import birdhouse_guide
from common.cutting_order import cutting_order
from common.guide_common import warning_kinds
from common.guide_document import to_markdown
import fewer_settings
from fewer_settings import EXPLANATION, suggest
import shoe_shelf


def shelf(*options):
    return shoe_shelf.parse_arguments(options)


def changes(found):
    return [{change["name"]: change["to"] for change in s["changes"]} for s in found["suggestions"]]


class FewerSettingsTests(unittest.TestCase):
    def test_default_shelf_joins_the_rails_and_blocks(self):
        found = shoe_shelf.suggest_sizes(shelf())
        self.assertEqual(found["now"]["settings"], [120, 1000, 740, 279, 270])
        self.assertEqual(changes(found), [{"depth": 311}, {"clear": 259}])
        self.assertEqual([s["settings"] for s in found["suggestions"]], [[120, 1000, 740, 270], [120, 1000, 758, 279]])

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
                    self.assertEqual([length for length, _ in cutting_order(boards, getattr(design, "cut_first", None))], s["settings"])
                    self.assertLess(len(s["settings"]), len(found["now"]["settings"]))
                    self.assertEqual(len(boards), s["boards"])
                    self.assertTrue(s["joined"])
                    for join in s["joined"]:
                        self.assertIn(join["to"], s["settings"])
                        self.assertLessEqual(set(join["from"]), set(found["now"]["settings"]))
                    self.assertLessEqual(warning_kinds(design.warn),
                                         warning_kinds(before.warn))

    def test_finds_as_few_settings_as_trying_every_size(self):
        cases = [(shoe_shelf, options, names, 12) for options, names in (
            ([], ("depth", "clear")), (["-w", "745"], ("width", "clear")), (["-d", "165"], ("depth", "robot")),
            (["--robot", "262"], ("robot", "clear")), (["--height", "750"], ("depth", "height")))]
        cases += [(birdhouse_guide, ["-w", width, "--roof", roof], ("height",), 30)
                  for width in ("160", "180", "195", "220") for roof in ("gable", "flat")]
        for module, options, names, limit in cases:
            args = module.parse_arguments(options)
            allowed = warning_kinds(module.make_design(args).warn)
            fewest = 99
            for step in itertools.product(range(-limit, limit + 1), repeat=len(names)):
                tried = module.parse_arguments(options)
                for name, change in zip(names, step):
                    setattr(tried, name, getattr(args, name) + change)
                try:
                    design = module.make_design(tried)
                except ValueError:
                    continue
                if warning_kinds(design.warn) <= allowed:
                    fewest = min(fewest, len(cutting_order(design.board_pieces(), getattr(design, "cut_first", None))))
            found = suggest(module.make_design, args, {name: name for name in names}, limit)
            best = min([len(found["now"]["settings"])] + [len(s["settings"]) for s in found["suggestions"]])
            with self.subTest(options=options):
                self.assertEqual(best, fewest)

    def test_sizes_that_cause_a_new_warning_are_not_suggested(self):
        # 175 mm would match the blocks, but leaves too little room above the robot vacuum.
        args = shelf("--clear", "155", "--robot", "182", "--robot-height", "168", "-n", "2")
        self.assertEqual(shoe_shelf.make_design(args).warn, [])
        self.assertFalse([c for c in changes(shoe_shelf.suggest_sizes(args)) if c.get("robot", 182) < 178])

    def test_guides_say_whether_fewer_settings_are_possible(self):
        for options, shown in (([], True), (["--depth", "311"], False)):
            args = shelf(*options)
            guide = shoe_shelf.build(shoe_shelf.make_design(args), args, shoe_shelf.suggest_sizes(args))
            text = to_markdown(guide)
            self.assertEqual("Fewer settings are possible" in text, shown, options)
            self.assertEqual("Fewer settings are not possible within 30 mm" in text, not shown, options)
            self.assertIn("(fewer-settings.html)", text)
            self.assertIn("**How this is calculated**", text)
            self.assertEqual("In this design: change the depth from 320 to 311 mm, and the parts of 279 and 270 mm "
                             "all become 270 mm." in text, shown)
        self.assertIn("other values for the width, depth, robot clearance and clear height between levels, "
                      "up to 30 mm more or less for each. It found no design with fewer than 4 settings", text)

        args = birdhouse_guide.parse_arguments(["-w", "160", "-l", "1500", "--roof", "flat"])
        guide = birdhouse_guide.guide_content(birdhouse_guide.make_design(args), args, birdhouse_guide.suggest_sizes(args))
        self.assertIn("other values for the wall height, up to 30 mm more or less. It found no design with fewer than 3",
                      to_markdown(guide))

    def test_the_limit_can_be_set_for_each_design(self):
        self.assertEqual(changes(shoe_shelf.suggest_sizes(shelf("--limit", "5"))), [])
        wider = shoe_shelf.suggest_sizes(shelf("--limit", "150"))
        moved = [abs(c["to"] - c["from"]) for s in wider["suggestions"] for c in s["changes"]]
        self.assertTrue(fewer_settings.LIMIT < max(moved) <= 150)
        self.assertLess(len(wider["suggestions"][0]["settings"]), 4)

        for module, options, folder in ((shoe_shelf, [], "shoe-shelf"),
                                        (birdhouse_guide, ["-w", "160", "-l", "1500", "--roof", "flat"], "birdhouse")):
            with self.subTest(design=folder), tempfile.TemporaryDirectory() as output:
                with contextlib.redirect_stdout(io.StringIO()):
                    self.assertEqual(module.main([*options, "--limit", "5", "--name", "box", "--out", output]), 0)
                design = Path(output) / folder / "box"
                text = (design / "box-guide.md").read_text(encoding="utf-8")
                self.assertIn("Fewer settings are not possible within 5 mm", text)
                self.assertIn("moves by more than 5 mm", text)
                self.assertIn("| Largest size change for fewer saw settings | 5 mm |", text)
                self.assertNotIn("30 mm more or less", text)
                self.assertEqual(json.loads((design / "box-settings.json").read_text())["parameters"]["limit"], 5)
                if module is shoe_shelf:                    # the command to make the guide again
                    self.assertIn(" --limit 5 ", text)

    def test_a_limit_must_be_a_positive_number(self):
        for module in (shoe_shelf, birdhouse_guide):
            for limit in ("0", "-5", "nan", "inf"):
                with self.subTest(limit=limit), contextlib.redirect_stderr(io.StringIO()) as err:
                    with self.assertRaises(SystemExit):
                        module.parse_arguments(["--limit", limit])
                    self.assertIn("--limit must be a positive number", err.getvalue())

    def test_only_sizes_that_matter_are_named_as_checked(self):
        for options, checked in ((["-n", "1"], ["Width", "Depth", "Robot clearance"]),
                                 (["-n", "1", "--height", "400"], ["Width", "Depth", "Total height"]),
                                 (["--height", "750"], ["Width", "Depth", "Robot clearance", "Total height"])):
            self.assertEqual(shoe_shelf.suggest_sizes(shelf(*options))["checked"], checked)

    def test_explanation_page_matches_the_calculation(self):
        page = EXPLANATION.read_text(encoding="utf-8")
        self.assertNotRegex(page, r"<script|(src|href)=")                  # works on its own, anywhere
        self.assertIn(f"from what you entered: <strong>{fewer_settings.LIMIT:g} mm</strong>, unless", page)
        self.assertIn(f"up to <strong>{fewer_settings.ROUNDS} rounds</strong>", page)
        self.assertEqual(fewer_settings.SHOWN, 3)
        parts = ("S1.1", "L1", "R1.1", "L1.1", "L1.0")                     # slat, leg, rail, block, ledge block

        def lengths(**changed):
            args = shelf()
            for name, value in changed.items():
                setattr(args, name, getattr(args, name) + value)
            pieces = {name: length for board in shoe_shelf.make_design(args).board_pieces() for name, length in board}
            return [pieces[part] for part in parts]

        for length in lengths():
            self.assertIn(f"<td>{length:g}</td></tr>", page)
        for label, name in (("Width", "width"), ("Depth", "depth"), ("Clear height between levels", "clear"),
                            ("Robot clearance", "robot")):
            cells = "".join(f'<td class="changes">+{new - old:g}</td>' if new != old else "<td>0</td>"
                            for old, new in zip(lengths(), lengths(**{name: 1})))
            self.assertIn(f"<tr><td>{label}</td>{cells}</tr>", page)
        for s in shoe_shelf.suggest_sizes(shelf())["suggestions"]:
            self.assertIn(f"{s['changes'][0]['to']:g} instead of {s['changes'][0]['from']:g} mm</td>"
                          f"<td>{len(s['settings'])}</td><td>{', '.join(f'{length:g}' for length in s['settings'])}</td>", page)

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
