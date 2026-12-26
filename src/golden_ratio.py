#!/usr/bin/env python3
"""Compare the shape of a shoe shelf with the golden ratio, and find sizes that come closer to it.

    python3 src/golden_ratio.py
    python3 src/golden_ratio.py --width 800 --levels 4

Takes the same options as shoe_shelf.py. Three sizes give three ratios: the front (width and
height), the side (depth and height) and the top (width and depth). They cannot all be golden
at once, so there are separate choices for the front and for the side. Each choice changes one
size and keeps the other. Where that is not practical, the reason is given instead.

A ratio within 1% of the golden ratio counts as golden. Between the sizes that reach it, those
that need the fewest boards win, and then those that need the fewest saw settings.
Every choice is recalculated as a complete design. It is refused when it cannot be built,
or when it gives a warning that your own sizes do not give.
"""

import argparse
import copy
import json
import math
import sys

from common.guide_common import fmt, markdown_table, warning_kinds
from fewer_settings import Outcome
import shoe_shelf

GOLDEN = (1 + math.sqrt(5)) / 2     # about 1.618
MARGIN = 0.01       # a ratio this close to the golden ratio counts as golden
MOST = 0.5          # how much a size may change, as a share of it; beyond that it is another piece of furniture
VIEWS = {"Front": ("width", "height"), "Side": ("depth", "height"), "Top": ("width", "depth")}


def _outside(outcome):
    return dict(zip(("width", "depth", "height"), outcome.outside))


def _views(outcome):
    outside = _outside(outcome)
    views = {}
    for view, pair in VIEWS.items():
        sizes = [outside[name] for name in pair]
        ratio = max(sizes) / min(sizes)
        difference = ratio / GOLDEN - 1
        views[view] = {"pair": pair, "sizes": sizes, "ratio": ratio, "difference": 100 * difference,
                       "golden": abs(difference) <= MARGIN}
    return views


def _describe(outcome):
    return {"outside": outcome.outside, "views": _views(outcome), "settings": len(outcome.settings),
            "boards": outcome.boards}


def _height_setting(args):
    """The setting that decides the total height: its name, its label, and how often it counts in the height."""
    if args.height is not None:
        return "height", "Total height", 1
    if args.levels > 1:
        return "clear", "Clear height between levels", args.levels - 1
    return "robot", "Robot clearance", 1


def _new_warning(args, name, value, start):
    """The first warning of the shelf with this size that the shelf does not have now."""
    changed = copy.copy(args)
    setattr(changed, name, value)
    return next(warning for warning in shoe_shelf.make_design(changed).warn if not warning_kinds([warning]) <= start.warnings)


def _choice(args, start, view, change, keep):
    """The best design that makes a view golden by changing one outside size, or the reason why there is none."""
    outside = _outside(start)
    name, label, count = _height_setting(args) if change == "height" else (change, change.capitalize(), 1)
    own = getattr(args, name)
    reasons = []
    # The changed size can become the longer or the shorter one of the two. The smaller change is better.
    for target in sorted((outside[keep] * GOLDEN, outside[keep] / GOLDEN), key=lambda size: abs(size - outside[change])):
        if abs(target / outside[change] - 1) > MOST:
            reasons.append(f"The {change} would have to be about {target:.0f} mm, which changes it by "
                           f"more than {MOST:.0%}.")
            continue
        middle, margin = own + (target - outside[change]) / count, MARGIN * target / count
        fitting, refused = [], []
        for value in range(math.ceil(middle - margin), math.floor(middle + margin) + 1):
            try:
                outcome = Outcome(shoe_shelf.make_design, args, {name: float(value)})
            except ValueError as error:
                refused.append((abs(value - middle), f"{str(error)[:1].upper()}{str(error)[1:]}."))
                continue
            if not outcome.warnings <= start.warnings:
                refused.append((abs(value - middle), _new_warning(args, name, float(value), start)))
            elif _views(outcome)[view]["golden"]:
                fitting.append(outcome)
        if fitting:
            best = min(fitting, key=lambda outcome: (outcome.boards, len(outcome.settings),
                                                     abs(_views(outcome)[view]["difference"])))
            return {"from": outside[change], "to": _outside(best)[change],
                    "changes": [{"name": name, "label": label, "from": own, "to": best.sizes[name]}], **_describe(best)}
        if refused:
            reasons.append(f"The {change} would have to be about {target:.0f} mm. {min(refused)[1]}")
        else:
            reasons.append(f"No whole number of millimetres makes the {change} about {target:.0f} mm.")
    return {"reason": reasons[0]}
def check(args):
    """The ratios of a shelf, and what would give its front and its side the golden ratio.

    Raises ValueError if the shelf itself cannot be built.
    """
    start = Outcome(shoe_shelf.make_design, args, {})
    now = _describe(start)
    return {"now": now, "choices": [
        {"view": view, "change": change, "keep": keep, **_choice(args, start, view, change, keep)}
        for view in ("Front", "Side") if not now["views"][view]["golden"]
        for change, keep in (VIEWS[view], VIEWS[view][::-1])]}


def _difference_text(view):
    if view["golden"]:
        return "golden, within 1%"
    return f"{abs(view['difference']):.0f}% {'above' if view['difference'] > 0 else 'below'}"


def _size_text(sizes):
    return " × ".join(fmt(size) for size in sizes) + " mm"


def report(found):
    now = found["now"]
    lines = [markdown_table(["Seen from", "Sizes", "Ratio", f"Compared with {GOLDEN:.3f}"], [
        (f"{name} ({' and '.join(view['pair'])})", _size_text(view["sizes"]), f"{view['ratio']:.2f}", _difference_text(view))
        for name, view in now["views"].items()]), ""]
    if not found["choices"]:
        return "\n".join(lines + ["The front and the side already have the golden ratio."])
    lines += [f"Now: {now['settings']} saw settings, {now['boards']} board(s). To come within 1% of the golden ratio:", ""]
    possible = [choice for choice in found["choices"] if "changes" in choice]
    if possible:
        lines += [markdown_table(["For the", "Change", "Option", "Outside", "Front", "Side", "Settings", "Boards"], [
            (c["view"].lower(), f"{c['change']} {fmt(c['from'])} to {fmt(c['to'])}, keep the {c['keep']}",
             ", ".join(f"--{size['name']} {fmt(size['to'], 2)}" for size in c["changes"]), _size_text(c["outside"]),
             f"{c['views']['Front']['ratio']:.2f}", f"{c['views']['Side']['ratio']:.2f}", c["settings"], c["boards"])
            for c in possible]), ""]
    lines += [f"Not practical for the {c['view'].lower()}, keeping the {c['keep']}: {c['reason']}"
              for c in found["choices"] if "reason" in c]
    return "\n".join(lines).rstrip()


def main(argv=None):
    ap = argparse.ArgumentParser(allow_abbrev=False, epilog="All other options go to shoe_shelf.py.",
                                 description="Compare the shape of a shoe shelf with the golden ratio.")
    ap.add_argument("--json", action="store_true", help="write the result as JSON")
    options, rest = ap.parse_known_args(argv)
    try:
        found = check(shoe_shelf.parse_arguments(rest))
    except ValueError as error:
        print(f"Cannot build this design:\n{error}", file=sys.stderr)
        return 1
    print(json.dumps(found) if options.json else report(found))
    return 0


if __name__ == "__main__":
    sys.exit(main())
