"""The order to cut in when a saw jig has a length stop: one setting per length, longest first.

Moving the stop is the slow part, so every piece of one length is cut from all the
boards before the stop moves. The designs fill their boards longest piece first, so
this never needs a piece from the middle of a board and wastes no extra wood. One length
can go before all the others, for helpers that are checked before the rest is cut.
"""

from collections import Counter
from pathlib import Path

from common.guide_common import fmt

JIG_NAME = "Kreg Crosscut Station KMA4100"
JIG_URL = ("https://www.kregtool.com/de/produkte/saegesysteme/fuer-handkreissaegen/"
           "mobile-kappstation/KMA4100.html")
HINTS = Path(__file__).resolve().parents[2] / "docs" / "cutting-hints.html"     # the guides link to it
SHORT = 200         # mm: below this a guide tells to check that the clamps hold the piece. Kreg gives no minimum.
JIG_WIDTH, JIG_THICKNESS = 305, 38          # mm: square-cut limits on that page, read 2026-12-23


def first_then_longest(first):
    """Sort key for lengths: the length that is cut first, if there is one, and then the longest."""
    return lambda length: (first is None or round(length, 2) != round(first, 2), -length)


def cutting_order(boards, cut_first=None):
    """[(length, [(board number, [piece names])])], longest length first.

    boards: for each board, its (piece name, length) pairs in the order they lie on it.
    cut_first: a length that goes before the longest one.
    """
    order = first_then_longest(cut_first)
    stages = {}
    for number, pieces in enumerate(boards, 1):
        lengths = [length for _, length in pieces]
        if lengths != sorted(lengths, key=order):
            raise ValueError(f"board {number} is not filled longest piece first")
        for name, length in pieces:
            stages.setdefault(round(length, 2), {}).setdefault(number, []).append(name)
    return [(length, list(stages[length].items())) for length in sorted(stages, key=order)]


def stop_settings(boards, cut_first=None):
    """{length rounded to 0.01 mm: number of its stop setting}, for labelling drawings."""
    return {length: number for number, (length, _) in enumerate(cutting_order(boards, cut_first), 1)}


def _names(names):
    return ", ".join(f"{count} × {name}" if count > 1 else name for name, count in Counter(names).items())


def add_cutting_order(guide, boards, *, width, thickness, kerf, first, angles=False, suggestions=None, cut_first=None,
                      after_first=""):
    """Add the cutting order to a guide.

    first: how to prepare the board ends. suggestions: called with the guide to add ideas for fewer settings.
    cut_first: a length that goes before the longest one. after_first: what to do once it is cut.
    """
    stages = cutting_order(boards, cut_first)
    order = "longest first" if cut_first is None else f"the {fmt(cut_first, 2)} mm pieces first and then the longest"
    guide.text(f"For a hand circular saw in a crosscut jig, such as the {JIG_NAME}. Set the length once, cut every piece "
               "of that length from all the boards, and only then set the next length. "
               f"This design needs **{len(stages)} setting{'s' if len(stages) != 1 else ''}**, {order}.")
    if width > JIG_WIDTH or thickness > JIG_THICKNESS:
        guide.text(f"**Your boards are {fmt(width)} × {fmt(thickness)} mm, too large for that jig** "
                   f"(at most {JIG_WIDTH} × {JIG_THICKNESS} mm). The order also works with another guide.")
    guide.table(["Setting", "Length (mm)", "Pieces", "From boards"], [
        (number, f"**{fmt(length, 2)}**", sum(len(names) for _, names in cuts), ", ".join(str(board) for board, _ in cuts))
        for number, (length, cuts) in enumerate(stages, 1)])
    if suggestions:
        suggestions(guide)
    guide.link(JIG_NAME, JIG_URL)

    guide.text("**Before the first cut**")
    guide.step("Number the boards as in the cutting plan. The numbers under the pieces there are the settings below.")
    guide.step(first)
    guide.step("The Kreg manual shows no length stop, so clamp a straight block to the bench, or to a long board fixed in line "
               "with the jig, as the stop. Support long pieces along their whole length.")
    guide.text("**At every setting**")
    guide.step(f"Measure from the stop to the **near** side of the saw's {fmt(kerf)} mm cut line, so the sawdust comes off the rest of the "
               "board and not off your piece.")
    guide.step("Push the square end of the board against the stop, clamp the board on both sides of the cut, and saw. "
               "Let the blade stop before you lift the saw.")
    guide.step("Measure the first piece. Correct the stop if needed before you cut the others.")
    guide.step("Write the name on each piece straight away. Push the fresh end of the board against the stop for the next one.")
    guide.step("Put the rest of the board aside for the later settings. Do not cut a "
               f"{'shorter piece' if cut_first is None else 'piece of a later setting'} early.")

    short = [f"{number} ({fmt(length, 2)} mm)" for number, (length, _) in enumerate(stages, 1) if length < SHORT]
    if short:
        guide.note(f"Short pieces: setting{'s' if len(short) > 1 else ''} {', '.join(short)}", [
            "**Test the clamp first.** With the saw unplugged or its battery out, clamp a piece of this length in the jig and push "
            "it hard with your hand. Use the jig only if it does not move. Kreg says not to cut pieces that are too small to be "
            "securely held or clamped, and gives no smallest length.",
            "**If it moves, or the clamp cannot reach it, leave the jig.** The easiest way is a hand saw, in a mitre box if the board "
            "fits. With the circular saw: clamp only the long part of the board, let the short piece stick out over the edge of the "
            "bench, run the saw along a square clamped to the long part, and let the piece drop.",
            "**Never hold a short piece with your hand**, and use no stop when the piece must drop: it would be pinched between the "
            "stop and the blade."])
    guide.link("Cutting hints: short pieces, straight cuts and clean edges, with drawings", HINTS.name)

    for number, (length, cuts) in enumerate(stages, 1):
        count = sum(len(names) for _, names in cuts)
        guide.text(f"**Setting {number}: {fmt(length, 2)} mm** ({count} piece{'s' if count != 1 else ''})")
        for board, names in cuts:
            guide.check(f"Board {board}: {_names(names)}")
        if number == 1 and after_first:
            guide.text(after_first)
    if angles:
        guide.text("Make the angled cuts last, when every piece has its length.")
