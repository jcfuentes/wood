#!/usr/bin/env python3
"""Find small changes to a design that need fewer length settings on the saw jig.

    python3 fewer_settings.py birdhouse --roof gable
    python3 fewer_settings.py shoe_shelf --limit 50 -w 800 -n 4

Takes the same options as the generators. When two parts have almost the same length, a
few millimetres on one size of the design can make them equal, so they share a setting.
Every suggestion is recalculated as a complete design. It is left out when it cannot be
built, or when it gives a warning that your own sizes do not give.
docs/fewer-settings.html explains the calculation with an example.
"""

import argparse
import copy
import json
import math
import sys
from itertools import combinations
from pathlib import Path

from cutting_order import cutting_order
from guide_common import fmt, markdown_table, warning_kinds
from guide_settings import setting

LIMIT = 30.0        # mm: how far one size may move from what was asked for, unless --limit says otherwise
ROUNDS = 4          # changes tried one after another
EXPLANATION = Path(__file__).resolve().parent / "docs" / "fewer-settings.html"   # keep its numbers in step with these
SHOWN = 3           # suggestions with the same number of settings


def add_limit_option(parser):
    parser.add_argument("--limit", type=float, default=LIMIT,
                        help="how far one size may change in the search for fewer saw settings, in mm "
                             f"(default {fmt(LIMIT)})")


def check_limit(parser, limit):
    if not 0 < limit < math.inf:
        parser.error("--limit must be a positive number")


def limit_setting(limit):
    """The limit as a line of the settings table."""
    return setting("Largest size change for fewer saw settings", limit, "mm")


class Outcome:
    """A design with some of its sizes replaced."""

    def __init__(self, make_design, args, sizes):
        args = copy.copy(args)
        for name, value in sizes.items():
            setattr(args, name, value)
        design = make_design(args)
        boards = design.board_pieces()
        self.sizes = sizes
        self.lengths = {name: length for board in boards for name, length in board}
        self.settings = [length for length, _ in cutting_order(boards)]
        self.boards = len(boards)
        self.warnings = warning_kinds(getattr(design, "warn", []))
        self.outside = design.outside


def _steps(outcome, build, name):
    """Changes of one size, in half millimetres, that would make two different lengths equal."""
    for nudge in (1.0, -1.0):
        try:
            nudged = build({**outcome.sizes, name: outcome.sizes[name] + nudge})
            break
        except ValueError:
            continue
    else:
        return set()
    # Lengths change in proportion to a size, so one nudge tells where two of them meet.
    lines = {(length, round((nudged.lengths[part] - length) / nudge, 6))
             for part, length in outcome.lengths.items() if part in nudged.lengths}
    return {round(2 * (b - a) / (rate_a - rate_b)) / 2 for (a, rate_a), (b, rate_b) in combinations(lines, 2)
            if abs(rate_a - rate_b) > 1e-6 and round(a, 2) != round(b, 2)}


def suggest(make_design, args, adjustable, limit):
    """Designs near this one that need fewer settings, fewest first.

    adjustable: {name of a size in args: its label}. limit: mm one size may move. Raises ValueError if the design itself cannot be built.
    """
    def build(sizes):
        return Outcome(make_design, args, sizes)

    start = build({name: getattr(args, name) for name in adjustable})

    def changes(outcome):
        return {name: value for name, value in outcome.sizes.items() if value != start.sizes[name]}

    def total_change(outcome):
        return sum(abs(value - start.sizes[name]) for name, value in outcome.sizes.items())

    def joined(outcome):
        """The different lengths of now that are one length in the outcome."""
        groups = {}
        for part, length in start.lengths.items():
            if part in outcome.lengths:
                groups.setdefault(round(outcome.lengths[part], 2), set()).add(round(length, 2))
        return [{"from": sorted(lengths, reverse=True), "to": to}
                for to, lengths in sorted(groups.items(), reverse=True) if len(lengths) > 1]

    seen, better, latest = {tuple(start.sizes.values())}, [], [start]
    for _ in range(ROUNDS):
        found = []
        for outcome in latest:
            for name in adjustable:
                for step in sorted(_steps(outcome, build, name)):
                    sizes = {**outcome.sizes, name: round(outcome.sizes[name] + step, 6)}
                    key = tuple(sizes.values())
                    if key in seen or abs(sizes[name] - start.sizes[name]) > limit + 1e-9:
                        continue
                    seen.add(key)
                    try:
                        candidate = build(sizes)
                    except ValueError:
                        continue
                    if len(candidate.settings) <= len(outcome.settings) and candidate.warnings <= start.warnings:
                        found.append(candidate)
        better += [outcome for outcome in found if len(outcome.settings) < len(start.settings)]
        latest = found

    chosen = []
    better.sort(key=lambda outcome: (len(outcome.settings), outcome.boards, total_change(outcome)))
    for count in sorted({len(outcome.settings) for outcome in better}):
        same = [outcome for outcome in better if len(outcome.settings) == count]
        # Leave out a choice that changes the same sizes as an earlier one, only by more.
        kept = []
        for outcome in same:
            if not any(set(changes(other)) <= set(changes(outcome)) for other in kept):
                kept.append(outcome)
        chosen += kept[:SHOWN]
    return {
        "now": {"settings": start.settings, "boards": start.boards, "outside": start.outside},
        "limit": limit,
        "checked": list(adjustable.values()),
        "suggestions": [{
            "settings": outcome.settings, "boards": outcome.boards, "outside": outcome.outside,
            "joined": joined(outcome),
            "changes": [{"name": name, "label": adjustable[name], "from": start.sizes[name], "to": value}
                        for name, value in changes(outcome).items()],
        } for outcome in chosen],
    }


LINK_TEXT = "The full explanation, with a drawing and the limits"


def explain(guide, found):
    """Say in a guide how the search works, with this design's own lengths as the example."""
    guide.text("**How this is calculated**")
    guide.text("Your computer works this out with ordinary arithmetic when it makes the guide:")
    guide.step("**Measure.** Make one size 1 mm larger, calculate the design again, and see which lengths move and by how much.")
    guide.step("**Find matches.** From that, calculate which change makes two different lengths equal: the difference between "
               "the lengths, divided by the difference in how fast they grow.")
    guide.step("**Rebuild and check.** Calculate the complete design with that change. Drop it if a size moves by more than "
               f"{fmt(found['limit'])} mm, if it cannot be built, if it gives a new warning, or if it needs more settings.")
    guide.step(f"**Repeat.** Start again from the designs that are left, up to {ROUNDS} rounds, to find combinations. Then show those "
               "that need the fewest settings.")
    if found["suggestions"]:
        first = found["suggestions"][0]
        changed = " and ".join(f"{c['label'].lower()} from {fmt(c['from'], 2)} to {fmt(c['to'], 2)} mm" for c in first["changes"])
        joined = "; ".join(f"the parts of {' and '.join(fmt(length, 2) for length in j['from'])} mm all become {fmt(j['to'], 2)} mm"
                           for j in first["joined"])
        guide.text(f"In this design: change the {changed}, and {joined}. They then share one setting.")
    guide.link(LINK_TEXT, EXPLANATION.name)


def size_text(outside):
    return " × ".join(fmt(size) for size in outside) + " mm"


def lengths_text(settings):
    return ", ".join(fmt(length, 2) for length in settings) + " mm"


def add_suggestions(guide, found):
    """Add the suggestions to a guide, or say that there are none. Without a search, add nothing."""
    if not found:
        return
    if not found["suggestions"]:
        *others, last = [label.lower() for label in found["checked"]]
        sizes = f"{', '.join(others)} and {last}" if others else last
        count = len(found["now"]["settings"])
        guide.note(f"Fewer settings are not possible within {fmt(found['limit'])} mm", [
            f"The script tried other values for the {sizes}, up to {fmt(found['limit'])} mm more or less"
            f"{' for each' if others else ''}. It found no design with fewer than {count} setting{'s' if count != 1 else ''} "
            "that can be built without a new warning.",
            "To look further, generate the guide again with a larger limit (`--limit`, or \"Largest size change\" on the "
            "browser page)."])
        explain(guide, found)
        return
    guide.note("Fewer settings are possible", [
        f"**{len(s['settings'])} instead of {len(found['now']['settings'])} settings** ({lengths_text(s['settings'])}): "
        + " and ".join(f"{c['label'].lower()} {fmt(c['to'], 2)} instead of {fmt(c['from'], 2)} mm "
                       f"(`--{c['name']} {fmt(c['to'], 2)}`)" for c in s["changes"])
        + f". Outside size {size_text(s['outside'])}, {s['boards']} board{'s' if s['boards'] != 1 else ''}."
        for s in found["suggestions"]])
    guide.text("To use one of these, generate the guide again with that size. Everything else is recalculated.")
    explain(guide, found)


def report(found):
    now = found["now"]
    lines = [f"Now: {len(now['settings'])} settings ({lengths_text(now['settings'])}), {now['boards']} board(s), "
             f"outside {size_text(now['outside'])}", ""]
    if not found["suggestions"]:
        lines.append(f"No change of up to {fmt(found['limit'])} mm per size gives fewer settings "
                     f"(checked: {', '.join(found['checked']).lower()}).")
    else:
        lines.append(markdown_table(["Settings", "Lengths", "Change", "Outside", "Boards"], [
            (len(s["settings"]), lengths_text(s["settings"]),
             ", ".join(f"--{c['name']} {fmt(c['to'], 2)} (was {fmt(c['from'], 2)})" for c in s["changes"]),
             size_text(s["outside"]), s["boards"]) for s in found["suggestions"]]))
    lines += ["", f"How this is calculated: {EXPLANATION}"]
    return "\n".join(lines)


def main(argv=None):
    import birdhouse_guide      # here, because the generators use this module too
    import shoe_shelf
    generators = {"birdhouse": birdhouse_guide, "shoe_shelf": shoe_shelf}
    ap = argparse.ArgumentParser(allow_abbrev=False, epilog=f"All other options go to the generator, such as --limit (default {fmt(LIMIT)} mm).",
                                 description="Find small size changes that need fewer length settings on the saw jig.")
    ap.add_argument("generator", choices=generators)
    ap.add_argument("--json", action="store_true", help="write the result as JSON")
    options, rest = ap.parse_known_args(argv)
    generator = generators[options.generator]
    try:
        found = generator.suggest_sizes(generator.parse_arguments(rest))
    except ValueError as error:
        print(f"Cannot build this design:\n{error}", file=sys.stderr)
        return 1
    print(json.dumps(found) if options.json else report(found))
    return 0


if __name__ == "__main__":
    sys.exit(main())
