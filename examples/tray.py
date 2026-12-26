#!/usr/bin/env python3
"""Example of a furniture model: an open tray with a slatted bottom.

It is here to be copied, and is not in the list in src/models.py. docs/new-model.md explains it.
All dimensions are in millimetres.
"""

import sys

from common.boards import BoardPlan, Part, cut_list
from common.cutting_order import add_cutting_order
from common.drawing import Isometric, Svg, cutting_plan, label_column
from common.furniture import Model, Option, file_options, kerf_option, limit_option, trim_option
from common.guide_common import check_sizes, fmt
from common.guide_document import Guide
from common.guide_settings import settings_rows
from common.strength import GRAVITY, sag, shortest_screw
from fewer_settings import add_suggestions

VERSION = "1.0"          # raise it when the design changes
NAMES = {"F": "Front and back", "E": "End", "B": "Bottom slat"}
KINDS = {"F": "leg", "E": "rail", "B": "slat"}      # colours in the drawings, from KIND in src/common/drawing.py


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
            raise ValueError("depth too small: the bottom needs at least two slats")
        self.gap = (self.D - self.slats * self.w) / (self.slats - 1)
        self.screw = shortest_screw(self.t + 30)                # through one board and 30 mm into the next
        if self.screw is None:
            raise ValueError("stock too thick: no common screw is long enough")
        self.parts = ([Part(f"F{i}", "F", self.W) for i in (1, 2)] + [Part(f"E{i}", "E", self.inside) for i in (1, 2)]
                      + [Part(f"B{i + 1}", "B", self.W) for i in range(self.slats)])
        self.plan = BoardPlan(self.parts, args.stock, args.kerf, args.trim)
        self.outside = (self.W, self.D, self.w + self.t)
        self.warn = []
        _, later, limit = self.sag = sag(self.W, args.load * GRAVITY / self.slats / self.W, self.w, self.t)
        if later > limit:
            self.warn.append(f"The bottom bends {fmt(later)} mm under this load, more than {fmt(limit)} mm: use thicker boards.")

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

    g.heading(2, "2. Assembly")
    g.bullet(f"{8 + 4 * tray.slats} wood screws 4 x {tray.screw} mm. Drill 3 mm pilot holes for all of them.")
    g.step("Put the ends between the front and the back, and drive two screws through the front or back into each joint.")
    g.step(f"Lay the bottom slats across, {fmt(tray.gap)} mm apart, and drive two screws through each slat into each end.")
    g.text(f"With {fmt(args.load)} kg in it, the bottom bends about {fmt(tray.sag[1], 2)} mm after some years.")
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
        Option("width", "size", 500.0, "outer width in mm", "Outer width", "Left to right.", SIZES, "mm", "-w"),
        Option("depth", "size", 300.0, "outer depth in mm", "Outer depth", "Front to back.", SIZES, "mm", "-d"),
        Option("load", "float", 10.0, "kg in the tray, for the bending check", "Load", "Only used for a check.", SIZES, "kg"),
        Option("thickness", "size", 18.0, "board thickness in mm", "Board thickness", section=STOCK, unit="mm", short="-t"),
        Option("stock_width", "size", 93.0, "board width in mm", "Board width", "Also the height of the sides.", STOCK, "mm"),
        Option("stock", "size", 3000.0, "length of the boards you buy in mm", "Board length", section=STOCK, unit="mm", short="-l"),
        Option("slat_gap", "float", 5.0, "minimum gap between slats in mm", "Minimum slat gap", section=STOCK, unit="mm"),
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
)

if __name__ == "__main__":
    sys.exit(TRAY.main())
