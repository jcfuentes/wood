#!/usr/bin/env python3
"""Generate materials, cut lists, assembly instructions, and SVG drawings for a shoe shelf.

Examples:
    python3 src/shoe_shelf.py
    python3 src/shoe_shelf.py -w 500 -n 4
    python3 src/shoe_shelf.py --height 800
    python3 src/shoe_shelf.py -o my_shelf --inline

The generated guide (Markdown and HTML) and SVG drawings are written to
.artifacts/shoe-shelf/<name>/ by default. All dimensions are in millimetres.
"""

import sys

from common.furniture import Model, Option, file_options, kerf_option, limit_option, trim_option
from common.guide_common import fmt
from shelf.shoe_shelf_guide import build, design_settings, guide_title, load_note
from shelf.shoe_shelf_model import NAME, VERSION, Params, Shelf


def make_design(a):
    """The shelf described by parsed arguments; raises ValueError when it cannot be built."""
    p = Params(width=a.width, depth=a.depth, levels=a.levels, clear=a.clear, height=a.height,
               robot=a.robot, robot_height=a.robot_height, t=a.thickness, w=a.stock_width,
               slat_gap=a.slat_gap, max_span=a.max_span,
               stock=a.stock, kerf=a.kerf, trim=a.trim, fit=a.fit, load=a.load,
               spacer_sets=a.spacer_sets, diagonal=a.diagonal, no_brace=a.no_brace)
    return Shelf(p)


def adjustable(a):
    """Sizes that may change to need fewer length settings on the saw jig."""
    sizes = {"width": "Width", "depth": "Depth"}
    if a.levels > 1 or a.height is None:          # otherwise it follows from the total height
        sizes["robot"] = "Robot clearance"
    if a.height is not None:                      # the clear height follows from it
        sizes["height"] = "Total height"
    elif a.levels > 1:
        sizes["clear"] = "Clear height between levels"
    return sizes


def report(sh, a):
    return (f"{len(sh.plan().boards)} board(s) of {fmt(a.stock)} mm needed. "
            f"Shelf {fmt(sh.W)} x {fmt(sh.D)} x {fmt(sh.H)} mm, {sh.n} levels.")


SIZES, STOCK = "Shelf dimensions", "Stock and construction"
SHOE_SHELF = Model(
    key="shoe_shelf",
    name=NAME,
    version=VERSION,
    script="shoe_shelf.py",
    description="Generate a build guide in Markdown and HTML with SVG drawings for a shoe shelf with laminated legs.",
    intro="All dimensions are in millimetres. Set total height to override the clear spacing.",
    options=(
        Option("width", "size", 1000.0, "outer width in mm", "Outer width", "Overall left-to-right width.",
               SIZES, "mm", "-w", balloon="shelf-width"),
        Option("depth", "size", 320.0, "outer depth in mm", "Outer depth", "Overall front-to-back depth.",
               SIZES, "mm", "-d", balloon="shelf-depth"),
        Option("levels", "int", 3, "number of levels", "Number of levels", "Number of slatted shelf surfaces.",
               SIZES, short="-n", balloon="shelf-levels"),
        Option("clear", "float", 250.0, "clear height between levels in mm", "Clear height",
               "Space between levels; used unless total height is set.", SIZES, "mm", balloon="shelf-clear"),
        Option("height", "optional_size", None, "total height in mm (overrides --clear)", "Total height",
               "Optional; overrides clear height.", SIZES, "mm", balloon="shelf-height", placeholder="Use clear height"),
        Option("robot", "float", 120.0, "floor to rail underside in mm", "Floor to lowest rail",
               "Clearance below the first rail.", SIZES, "mm", balloon="shelf-robot"),
        Option("robot_height", "float", 100.0, "robot vacuum height in mm", "Robot vacuum height",
               "Used for the clearance warning.", SIZES, "mm", balloon="shelf-robot-height"),
        Option("thickness", "size", 20.0, "stock thickness in mm", "Stock thickness", "Thickness of each timber piece.",
               STOCK, "mm", "-t", balloon="shelf-thickness"),
        Option("stock_width", "size", 50.0, "stock width in mm", "Stock width", "Width of the stock profile.",
               STOCK, "mm", balloon="shelf-stock-width"),
        Option("slat_gap", "float", 10.0, "minimum gap between slats in mm", "Minimum slat gap",
               "Target minimum gap between slats.", STOCK, "mm", balloon="slat-gap"),
        Option("max_span", "float", 600.0, "maximum span between rails in mm", "Maximum rail span",
               "A wider shelf gets extra legs in between.", STOCK, "mm", balloon="rail-span"),
        Option("stock", "size", 2400.0, "length of the boards you buy in mm", "Board length",
               "Length of each purchased board.", STOCK, "mm", "-l", balloon="board-length"),
        kerf_option(STOCK),
        trim_option(STOCK),
        Option("fit", "float", 1.0, "rails are cut this much shorter than the pocket, mm", "Rail fit tolerance",
               "How much shorter rails are cut, so they slide in.", STOCK, "mm", balloon="rail-fit"),
        Option("load", "float", 15.0, "kg per level for the sag check", "Load per level",
               "Only used for checks. The maximum is below the drawing.", STOCK, "kg", balloon="load"),
        Option("spacer_sets", "int", 1, "sets of spacers to cut, one set for each leg glued at the same time, 0 for none",
               "Spacer sets", "One set for each leg you glue at the same time; 0 for none.", STOCK, balloon="spacer-sets"),
        limit_option(STOCK),
        Option("diagonal", "bool", False, "diagonal back brace (3 levels or more)", "Diagonal back brace",
               section=STOCK, group="Back brace"),
        Option("no_brace", "bool", False, "leave out the back brace", "Omit the back brace",
               section=STOCK, group="Back brace", balloon="back-brace"),
        *file_options("shoe-shelf"),
        Option("inline", "bool", False, "embed the SVGs in the Markdown guide instead of writing separate files "
               "(the HTML guide always embeds them)", "Embed drawings in the Markdown file", section=STOCK),
    ),
    board={"thickness": "thickness", "width": "stock_width", "length": "stock"},
    make_design=make_design,
    title=guide_title,
    guide=build,
    settings=design_settings,
    adjustable=adjustable,
    report=report,
    picture="05_exploded",
    note=lambda shelf: f"Estimated maximum load: {load_note(shelf)}",
)
parse_arguments, suggest_sizes, main = SHOE_SHELF.parse_arguments, SHOE_SHELF.suggest_sizes, SHOE_SHELF.main


if __name__ == "__main__":
    sys.exit(main())
