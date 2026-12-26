"""Rules of thumb for screws and for how far boards bend. All sizes are in millimetres."""

from common.guide_common import fmt

SCREW_LENGTHS = (16, 20, 25, 30, 35, 40, 45, 50, 60, 70, 80, 90, 100, 120)   # common 4 mm wood screws
TIP_COVER = 4            # wood left between a screw tip and the far face
SOFTWOOD = 9000.0        # N/mm2, stiffness (modulus of elasticity)
GRAVITY = 9.81           # N per kg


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
