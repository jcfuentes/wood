"""Rules of thumb for screws, for how far boards bend and for what they can carry. All sizes are in millimetres."""

import math

from common.guide_common import fmt

SCREW_LENGTHS = (16, 20, 25, 30, 35, 40, 45, 50, 60, 70, 80, 90, 100, 120)   # common 4 mm wood screws
TIP_COVER = 4            # wood left between a screw tip and the far face
SOFTWOOD = 9000.0        # N/mm2, stiffness (modulus of elasticity)
GRAVITY = 9.81           # N per kg
# Most stress to allow in N/mm2: the strength of ordinary softwood (class C18 in EN 338), reduced as in
# Eurocode 5 for a load that stays for years (0.6), differences between boards (1.3) and a heavier load
# than planned (1.5). Shear also counts on cracks (0.67).
MARGIN = 0.6 / 1.3 / 1.5
BENDING = 18.0 * MARGIN
SHEAR = 3.4 * 0.67 * MARGIN
COMPRESSION = 18.0 * MARGIN
BUCKLING = 6000.0 * MARGIN                   # from the stiffness of a weak board, not of an average one


def longest_screw(stack):
    """Longest common screw that stays inside a stack of this thickness."""
    fitting = [length for length in SCREW_LENGTHS if length <= stack - TIP_COVER + 1e-6]
    if not fitting:
        raise ValueError(f"stock too thin: no common screw fits in {fmt(stack, 2)} mm of wood")
    return fitting[-1]


def shortest_screw(depth):
    """Shortest common screw that is at least this long, or None."""
    return next((length for length in SCREW_LENGTHS if length >= depth - 1e-6), None)


def sag(span, load, width, thickness):
    """How far a flat board bends between two supports: (new, after years of creep, usual limit).

    load: N per mm of length, spread evenly. Creep doubles the bending; the limit is span / 300.
    """
    inertia = width * thickness ** 3 / 12.0
    bend = 5 * load * span ** 4 / (384 * SOFTWOOD * inertia)
    return bend, 2 * bend, span / 300.0


def most_force(moment, shear, width, thickness, holes=0.0):
    """Most newtons a flat board can take before it bends or shears too hard.

    moment, shear: what one newton of load causes in the board, in N mm and N. holes: mm of the width lost to screws.
    """
    width -= holes
    return min(BENDING * width * thickness ** 2 / 6 / moment, SHEAR * width * thickness / (1.5 * shear))


def most_post_force(length, width, thickness):
    """Most newtons on a post that is held at both ends, before it is crushed or buckles."""
    thin, wide = sorted((width, thickness))
    buckles = math.pi ** 2 * BUCKLING * wide * thin ** 3 / 12 / length ** 2
    crushes = COMPRESSION * width * thickness
    return 1 / (1 / buckles + 1 / crushes)


def round_down(kg):
    """A load rounded down to whole kilograms, and from 10 kg to steps of 5: the estimate is not more exact."""
    step = 5 if kg >= 10 else 1
    return math.floor(kg / step + 1e-9) * step
