#!/usr/bin/env python3
"""Generate a build guide for an open tray with a slatted bottom.

    python3 src/tray.py
    python3 src/tray.py -w 600 -d 400 --load 15 --name breakfast

This is the smallest complete design, all in one file, and the one to start a new design from:
docs/new-model.md explains how. docs/tray.md is about the tray itself. All dimensions are in millimetres.
"""

import sys

from common.boards import BoardPlan, Part, cut_list
from common.cutting_order import add_cutting_order
from common.drawing import CORAL, Isometric, Svg, cutting_plan, label_column, legend
from common.furniture import Model, Option, file_options, kerf_option, limit_option, trim_option
from common.guide_common import check_sizes, fmt
from common.guide_document import Guide
from common.guide_settings import settings_rows
from common.strength import GRAVITY, sag, shortest_screw
from fewer_settings import add_suggestions

VERSION = "1.1"          # raise it when the design changes
NAMES = {"F": "Front and back", "E": "End", "B": "Bottom slat"}
KINDS = {"F": "leg", "E": "rail", "B": "slat"}      # colours in the drawings, from KIND in src/common/drawing.py
MIN_THICKNESS = 12       # mm: thinner boards split when a 4 mm screw goes into their edge
SCREW_CLEARANCE = 10     # mm between the tip of an upright screw and the lowest screw that crosses above it
SCREW_SPACING = 20       # mm between the two screws of a joint
EDGE = 12                # mm between a screw and the edge of its board


# ----------------------------------------------------------------------------
# 1. the design: sizes, checks and parts
# ----------------------------------------------------------------------------
class Tray:
    def __init__(self, args):
        check_sizes([("width", args.width, 100), ("depth", args.depth, 100), ("thickness", args.thickness, 5),
                     ("stock width", args.stock_width, 10), ("stock length", args.stock, 300)],
                    [("slat gap", args.slat_gap), ("load", args.load), ("saw kerf", args.kerf), ("end trim", args.trim)])
        self.W, self.D, self.t, self.w = args.width, args.depth, args.thickness, args.stock_width
        self.inside = self.D - 2 * self.t                       # the ends fit between front and back
        self.slats = int((self.D + args.slat_gap + 1e-9) // (self.w + args.slat_gap))
        if self.inside <= 0 or self.slats < 2:
            raise ValueError("depth too small: the bottom needs at least two slats, "
                             f"so {fmt(2 * self.w + args.slat_gap)} mm with these boards")
        if self.t < MIN_THICKNESS:
            raise ValueError(f"boards too thin: use boards of at least {MIN_THICKNESS} mm, so the screws do not split them")
        self.gap = (self.D - self.slats * self.w) / (self.slats - 1)
        self.screw = shortest_screw(self.t + 30)                # through one board and 30 mm into the next
        if self.screw is None:
            raise ValueError("stock too thick: no common screw is long enough")
        lowest = self.screw - self.t + SCREW_CLEARANCE          # the slats' screws come up into the ends, below this
        narrowest = lowest + SCREW_SPACING + EDGE
        if self.w < narrowest:
            raise ValueError(f"boards too narrow: the screws in the corners need a width of at least {fmt(narrowest)} mm")
        self.corner_screws = (lowest, self.w - EDGE)            # heights above the bottom slats
        self.screws = 4 * len(self.corner_screws) + 4 * self.slats
        self.parts = ([Part(f"F{i}", "F", self.W) for i in (1, 2)] + [Part(f"E{i}", "E", self.inside) for i in (1, 2)]
                      + [Part(f"B{i + 1}", "B", self.W) for i in range(self.slats)])
        self.plan = BoardPlan(self.parts, args.stock, args.kerf, args.trim)
        self.outside = (self.W, self.D, self.w + self.t)
        self.warn = []
        _, later, limit = self.sag = sag(self.W, args.load * GRAVITY / self.slats / self.W, self.w, self.t)
        if later > limit:
            self.warn.append(f"The bottom bends {fmt(later)} mm under this load, more than {fmt(limit)} mm: use thicker boards.")

    def slat_screws(self, slat):
        """Distances from the front of the tray to the two screws at each end of a slat (0 is the front one)."""
        start = slat * (self.w + self.gap)
        first, last = max(start, self.t), min(start + self.w, self.D - self.t)      # the part below the end
        return first + (last - first) / 4, last - (last - first) / 4

    def board_pieces(self):
        return self.plan.board_pieces()


# ----------------------------------------------------------------------------
# 2. the drawings
# ----------------------------------------------------------------------------
def top_view(tray):
    s = 480 / max(tray.W, tray.D)                               # px per mm
    X, Y = (lambda x: 60 + x * s), (lambda y: 60 + (tray.D - y) * s)
    svg = Svg(X(tray.W) + 110, Y(0) + 60, "Top view")
    svg.text(X(tray.W / 2), 26, "Top view", 15, "middle", "bold")
    for i in range(tray.slats):
        y = i * (tray.w + tray.gap)
        svg.rect(X(0), Y(y + tray.w), tray.W * s, tray.w * s, KINDS["B"])
    for y in (0, tray.D - tray.t):
        svg.rect(X(0), Y(y + tray.t), tray.W * s, tray.t * s, KINDS["F"])
    for x in (0, tray.W - tray.t):
        svg.rect(X(x), Y(tray.D - tray.t), tray.t * s, tray.inside * s, KINDS["E"])
    svg.dim_h(X(0), X(tray.W), Y(0) + 22, f"width {fmt(tray.W)} mm")
    svg.dim_v(X(tray.W) + 20, Y(tray.D), Y(0), f"{fmt(tray.D)} mm", 1)
    return svg


def side_view(tray):
    """One end seen from outside, with all screws, which is where they could get in each other's way."""
    s = 480 / tray.D                                            # px per mm
    top, bottom = 60, 60 + tray.w * s                           # of the sides; the slats are under them
    X = lambda y: 60 + y * s
    svg = Svg(X(tray.D) + 130, bottom + tray.t * s + 90, "Side view",
              "One end of the tray with the ends of the front, the back and the bottom slats, and the screws as dashed lines.")
    svg.text(X(tray.D / 2), 26, "Side view: where the screws go", 15, "middle", "bold")
    svg.rect(X(tray.t), top, tray.inside * s, tray.w * s, KINDS["E"])
    for y in (0, tray.D - tray.t):
        svg.rect(X(y), top, tray.t * s, tray.w * s, KINDS["F"])
    for slat in range(tray.slats):
        svg.rect(X(slat * (tray.w + tray.gap)), bottom, tray.w * s, tray.t * s, KINDS["B"])
        for y in tray.slat_screws(slat):
            svg.screw_v(X(y), bottom + tray.t * s, bottom + (tray.t - tray.screw) * s, CORAL, "4 2")
    for height in tray.corner_screws:
        z = bottom - height * s
        svg.line(X(0), z, X(tray.screw), z, CORAL, 1.1, "4 2")
        svg.line(X(tray.D), z, X(tray.D - tray.screw), z, CORAL, 1.1, "4 2")
    svg.text(X(tray.D / 2), (top + bottom) / 2 - 20, "end", 12, "middle")
    svg.dim_v(X(tray.D) + 20, top, bottom + tray.t * s, f"height {fmt(tray.outside[2])} mm", 1)
    svg.dim_h(X(0), X(tray.D), bottom + tray.t * s + 20, f"depth {fmt(tray.D)} mm")
    legend(svg, 60, bottom + tray.t * s + 62, [("line", CORAL, f"screw, 4 x {tray.screw} mm")])
    return svg


def exploded_boxes(tray, apart=80):
    """The parts as (x0, x1, y0, y1, z0, z1, kind), pulled apart so that none of them touch."""
    W, D, t, w = tray.W, tray.D, tray.t, tray.w
    slats = [(0, W, i * (w + tray.gap), i * (w + tray.gap) + w, -apart - t, -apart, KINDS["B"]) for i in range(tray.slats)]
    return [(0, W, -apart, t - apart, 0, w, KINDS["F"]), (0, W, D - t + apart, D + apart, 0, w, KINDS["F"]),
            (0, t, t, D - t, 0, w, KINDS["E"]), (W - t, W, t, D - t, 0, w, KINDS["E"]), *slats]


def exploded_view(tray):
    boxes = exploded_boxes(tray)
    place = Isometric(boxes, 480, 400, 30, 56)
    svg = Svg(place.right + 170, place.bottom + 30, "Exploded view")
    svg.text((place.left + place.right) / 2, 26, "Exploded view", 15, "middle", "bold")
    place.draw(svg, boxes)

    def right_side(box):
        _, x1, y0, y1, z0, z1, _ = box
        return place(x1, (y0 + y1) / 2, (z0 + z1) / 2)

    label_column(svg, place.right + 26, [("F1  front", right_side(boxes[0])), ("F2  back", right_side(boxes[1])),
                                         ("E1, E2  ends", right_side(boxes[3])),
                                         (f"B1 ... B{tray.slats}  bottom", right_side(boxes[4]))])
    return svg


# ----------------------------------------------------------------------------
# 3. the guide
# ----------------------------------------------------------------------------
def guide(tray, args, suggestions=None):
    def figure(caption, svg):
        g.figure(caption, f"{args.name}-{caption.lower().replace(' ', '-')}.svg", svg.render())

    g = Guide()
    g.heading(1, title(tray))
    g.text(f"**{TRAY.label}**")
    g.index()
    if tray.warn:
        g.note("Warnings", tray.warn)
    g.table(["Setting", "Value"], settings_rows(TRAY.design_settings(tray, args)))
    figure("Exploded view", exploded_view(tray))
    figure("Top view", top_view(tray))

    g.heading(2, "1. Cut list")
    g.table(["Code", "Part", "Length (mm)", "Qty", "IDs"],
            [(code, name, fmt(length, 2), count, ids) for code, name, length, count, ids in cut_list(tray.parts, NAMES)])
    figure("Cutting plan", cutting_plan(tray.plan, KINDS, [("leg", "F front and back"), ("rail", "E ends"), ("slat", "B bottom")]))
    add_cutting_order(g, tray.board_pieces(), width=tray.w, thickness=tray.t, kerf=args.kerf,
                      first=f"Cut {fmt(args.trim)} mm off one end of every board." if args.trim else "Check that the board ends are square.",
                      suggestions=lambda g: add_suggestions(g, suggestions))

    g.heading(2, "2. What you need")
    g.bullet(f"{tray.screws} countersunk wood screws, 4 x {tray.screw} mm")
    g.bullet("Drill bits of 3 mm and 4 mm, and a countersink")
    g.bullet("A carpenter's square, a pencil and two clamps")
    g.bullet("Sandpaper (grit 120 and 180), and oil or wax; choose one that is safe for food if you will serve on the tray")

    g.heading(2, "3. Assembly")
    figure("Side view", side_view(tray))
    low, high = tray.corner_screws
    g.text(f"All screws are only {fmt(tray.t / 2)} mm from the end of a board, where wood splits easily. For each one, drill a "
           "4 mm hole through the first board, countersink it, and drill 3 mm into the board behind it.")
    g.step("**Sand** all parts and round their edges a little. It is easier now than when the tray is together.")
    g.step(f"**Mark the corners.** On the outside of the front and the back, at both ends, mark two holes at {fmt(low)} and "
           f"{fmt(high)} mm from the bottom edge and {fmt(tray.t / 2)} mm from the end. Any lower, the screws would hit "
           "those of the bottom.")
    g.step("**Make the frame.** Stand the ends between the front and the back on a flat table, with the outsides flush. "
           "Clamp, drill, and drive two screws into each corner.")
    diagonal = (tray.W ** 2 + tray.D ** 2) ** 0.5
    g.step(f"**Check that it is square.** Both diagonals must be equal, about {fmt(diagonal, 0)} mm. If not, push the "
           "longer one together.")
    g.step("**Add the bottom.** Turn the frame upside down. Lay the first and the last slat flush with the front and the back, "
           f"and the others between them, {fmt(tray.gap)} mm apart. Drive two screws through each slat into each end, "
           "at the places in the table below. Do not glue the slats, because wood gets wider and narrower with the seasons.")
    g.step("**Finish** with oil or wax, and let it dry.")
    g.text("**Screws in the bottom**")
    g.table(["Slat", "Screws, measured from the front (mm)"],
            [(f"B{slat + 1}", " and ".join(fmt(y, 0) for y in tray.slat_screws(slat))) for slat in range(tray.slats)])
    g.text(f"With {fmt(args.load)} kg in it, the bottom bends about {fmt(tray.sag[1], 2)} mm after some years. "
           f"The usual limit for this width is {fmt(tray.sag[2])} mm.")

    g.heading(2, "4. Checklist")
    for item in ("All parts cut, labelled and sanded", "Corners screwed, both diagonals equal",
                 "Gaps between the slats equal", "No screw tip or head sticks out", "Finish dry"):
        g.check(item)
    return g


def title(tray):
    return f"Tray of {' x '.join(fmt(size) for size in tray.outside)} mm: build guide"


# ----------------------------------------------------------------------------
# 4. the description: everything the command line and the browser page need
# ----------------------------------------------------------------------------
SIZES, STOCK = "Tray dimensions", "Stock and construction"
TRAY = Model(
    key="tray",
    name="Tray",
    version=VERSION,
    script="tray.py",
    description="Generate a build guide for an open tray with a slatted bottom.",
    options=(
        Option("width", "size", 480.0, "outer width in mm", "Outer width", "Left to right.", SIZES, "mm", "-w",
               balloon="tray-width"),
        Option("depth", "size", 300.0, "outer depth in mm", "Outer depth", "Front to back.", SIZES, "mm", "-d",
               balloon="tray-depth"),
        Option("load", "float", 10.0, "kg in the tray, for the bending check", "Load", "Only used for a check.", SIZES, "kg",
               balloon="tray-load"),
        Option("thickness", "size", 18.0, "board thickness in mm", "Board thickness", "Of every part.", STOCK, "mm", "-t",
               balloon="tray-thickness"),
        Option("stock_width", "size", 93.0, "board width in mm", "Board width", "Also the height of the sides.", STOCK, "mm",
               balloon="tray-stock-width"),
        Option("stock", "size", 3000.0, "length of the boards you buy in mm", "Board length",
               "Length of each purchased board.", STOCK, "mm", "-l", balloon="board-length"),
        Option("slat_gap", "float", 5.0, "minimum gap between slats in mm", "Minimum slat gap",
               "Space between two boards of the bottom.", STOCK, "mm", balloon="tray-slat-gap"),
        kerf_option(STOCK),
        trim_option(STOCK),
        limit_option(STOCK),
        *file_options("tray"),
    ),
    board={"thickness": "thickness", "width": "stock_width", "length": "stock"},
    make_design=Tray,
    title=title,
    guide=guide,
    adjustable=lambda args: {"width": "Outer width", "depth": "Outer depth"},
    report=lambda tray, args: f"{len(tray.plan.boards)} board(s) of {fmt(args.stock)} mm needed.",
    picture="exploded-view",
)

if __name__ == "__main__":
    sys.exit(TRAY.main())
