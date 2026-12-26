"""The order to cut in when a saw jig has a length stop: one setting per length, longest first.

Moving the stop is the slow part, so every piece of one length is cut from all the
boards before the stop moves. Both designs fill their boards longest piece first, so
this never needs a piece from the middle of a board and wastes no extra wood.
"""

from collections import Counter

from common.guide_common import fmt

JIG_NAME = "Kreg Crosscut Station KMA4100"
JIG_URL = ("https://www.kregtool.com/de/produkte/saegesysteme/fuer-handkreissaegen/"
           "mobile-kappstation/KMA4100.html")
JIG_WIDTH, JIG_THICKNESS = 305, 38          # mm: square-cut limits on that page, read 2026-12-23


def cutting_order(boards):
    """[(length, [(board number, [piece names])])], longest length first.

    boards: for each board, its (piece name, length) pairs in the order they lie on it.
    """
    stages = {}
    for number, pieces in enumerate(boards, 1):
        lengths = [length for _, length in pieces]
        if lengths != sorted(lengths, reverse=True):
            raise ValueError(f"board {number} is not filled longest piece first")
        for name, length in pieces:
            stages.setdefault(round(length, 2), {}).setdefault(number, []).append(name)
    return [(length, list(stages[length].items())) for length in sorted(stages, reverse=True)]


def stop_settings(boards):
    """{length rounded to 0.01 mm: number of its stop setting}, for labelling drawings."""
    return {length: number for number, (length, _) in enumerate(cutting_order(boards), 1)}


def _names(names):
    return ", ".join(f"{count} × {name}" if count > 1 else name for name, count in Counter(names).items())


def add_cutting_order(guide, boards, *, width, thickness, kerf, first, angles=False, suggestions=None):
    """Add the cutting order to a guide.

    first: how to prepare the board ends. suggestions: called with the guide to add ideas for fewer settings.
    """
    stages = cutting_order(boards)
    guide.text(f"For a hand circular saw in a crosscut jig, such as the {JIG_NAME}. Set the length once, cut every piece "
               "of that length from all the boards, and only then set the next length. "
               f"This design needs **{len(stages)} setting{'s' if len(stages) != 1 else ''}**, longest first.")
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
    guide.step("Put the rest of the board aside for the later settings. Do not cut a shorter piece early.")

    for number, (length, cuts) in enumerate(stages, 1):
        count = sum(len(names) for _, names in cuts)
        guide.text(f"**Setting {number}: {fmt(length, 2)} mm** ({count} piece{'s' if count != 1 else ''})")
        for board, names in cuts:
            guide.check(f"Board {board}: {_names(names)}")
    if angles:
        guide.text("Make the angled cuts last, when every piece has its length.")
