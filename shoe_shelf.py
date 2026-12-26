#!/usr/bin/env python3
"""Generate materials, cut lists, assembly instructions, and SVG drawings for a shoe shelf.

Examples:
    python3 shoe_shelf.py
    python3 shoe_shelf.py -w 500 -n 4
    python3 shoe_shelf.py --height 800
    python3 shoe_shelf.py -o my_shelf --inline

The generated guide (Markdown and HTML) and SVG drawings are written to
.artifacts/shoe-shelf/<name>/ by default. All dimensions are in millimetres.
"""

import argparse
import sys

from brand import sign_drawing
from fewer_settings import EXPLANATION, add_limit_option, check_limit, suggest
from guide_common import design_folder, design_name, fmt, write_files
from guide_document import to_markdown, to_page
from guide_settings import SUFFIX, settings_file
from shoe_shelf_guide import build, design_settings, guide_title
from shoe_shelf_model import MODEL, VERSION, Params, Shelf


def parse_arguments(argv=None):
    ap = argparse.ArgumentParser(
        description="Generate a build guide in Markdown and HTML with SVG drawings for a shoe shelf with laminated legs.")
    ap.add_argument("-w", "--width", type=float, default=1000.0, help="outer width in mm (default 1000)")
    ap.add_argument("-d", "--depth", type=float, default=320.0, help="outer depth in mm (default 320)")
    ap.add_argument("-n", "--levels", type=int, default=3, help="number of levels (default 3)")
    ap.add_argument("--clear", type=float, default=250.0, help="clear height between levels in mm (default 250)")
    ap.add_argument("--height", type=float, default=None, help="total height in mm (overrides --clear)")
    ap.add_argument("--robot", type=float, default=120.0, help="floor to rail underside in mm (default 120)")
    ap.add_argument("--robot-height", type=float, default=100.0, help="robot vacuum height in mm (default 100)")
    ap.add_argument("-t", "--thickness", type=float, default=20.0, help="stock thickness in mm (default 20)")
    ap.add_argument("--stock-width", type=float, default=50.0, help="stock width in mm (default 50)")
    ap.add_argument("--slat-gap", type=float, default=10.0, help="minimum gap between slats in mm (default 10)")
    ap.add_argument("--max-span", type=float, default=600.0, help="maximum span between rails in mm (default 600)")
    ap.add_argument("-l", "--stock", type=float, default=2400.0, help="length of the boards you buy in mm (default 2400)")
    ap.add_argument("--kerf", type=float, default=3.0, help="saw kerf in mm (default 3)")
    ap.add_argument("--trim", type=float, default=10.0, help="mm cut off one end of each board first, 0 for none (default 10)")
    ap.add_argument("--fit", type=float, default=1.0, help="rails are cut this much shorter than the pocket, mm (default 1)")
    ap.add_argument("--load", type=float, default=15.0, help="kg per level for the sag check (default 15)")
    add_limit_option(ap)
    brace = ap.add_mutually_exclusive_group()
    brace.add_argument("--diagonal", action="store_true", help="diagonal back brace (3 levels or more)")
    brace.add_argument("--no-brace", action="store_true", help="leave out the back brace")
    ap.add_argument("--name", type=design_name, default="shoe-shelf", help="design name, used for its folder and files (default shoe-shelf)")
    ap.add_argument("-o", "--out", default=".artifacts", help="output folder; files go to <folder>/shoe-shelf/<name>/ (default .artifacts)")
    ap.add_argument("--inline", action="store_true", help="embed the SVGs in the Markdown guide instead of writing separate files (the HTML guide always embeds them)")
    a = ap.parse_args(argv)

    for label, v in (("width", a.width), ("depth", a.depth), ("thickness", a.thickness),
                     ("stock-width", a.stock_width), ("stock", a.stock)):
        if v <= 0:
            ap.error(f"--{label} must be positive")
    if a.height is not None and a.height <= 0:
        ap.error("--height must be positive")
    check_limit(ap, a.limit)
    return a


def make_design(a):
    """The shelf described by parsed arguments; raises ValueError when it cannot be built."""
    p = Params(width=a.width, depth=a.depth, levels=a.levels, clear=a.clear, height=a.height,
               robot=a.robot, robot_height=a.robot_height, t=a.thickness, w=a.stock_width,
               slat_gap=a.slat_gap, max_span=a.max_span,
               stock=a.stock, kerf=a.kerf, trim=a.trim, fit=a.fit, load=a.load, diagonal=a.diagonal, no_brace=a.no_brace)
    return Shelf(p)


def suggest_sizes(a):
    """Nearby sizes that need fewer length settings on the saw jig."""
    adjustable = {"width": "Width", "depth": "Depth"}
    if a.levels > 1 or a.height is None:          # otherwise it follows from the total height
        adjustable["robot"] = "Robot clearance"
    if a.height is not None:                      # the clear height follows from it
        adjustable["height"] = "Total height"
    elif a.levels > 1:
        adjustable["clear"] = "Clear height between levels"
    return suggest(make_design, a, adjustable, a.limit)


def main(argv=None):
    a = parse_arguments(argv)
    try:
        sh = make_design(a)
        guide, figs = build(sh, a, suggest_sizes(a))
    except ValueError as e:
        print("Cannot build this design:\n" + str(e), file=sys.stderr)
        return 1

    files = {f"{a.name}-guide.md": to_markdown(guide, embed=a.inline),
             f"{a.name}-guide.html": to_page(guide, guide_title(sh)),
             EXPLANATION.name: EXPLANATION.read_text(encoding="utf-8"),      # the guide links to it
             a.name + SUFFIX: settings_file("shoe-shelf", VERSION, guide_title(sh), a,
                                           design_settings(sh, a))}
    if not a.inline:
        for key, fig in figs.items():
            files[f"{a.name}-{key}.svg"] = sign_drawing(fig.render(), MODEL)
    try:
        write_files(design_folder(a.out, "shoe-shelf", a.name), files)
    except OSError as e:
        print(f"Cannot write to the output folder: {e.strerror or e}: {e.filename or a.out}", file=sys.stderr)
        return 1
    boards = sh.packing()
    print(f"{len(boards)} board(s) of {fmt(a.stock)} mm needed. "
          f"Shelf {fmt(sh.W)} x {fmt(sh.D)} x {fmt(sh.H)} mm, {sh.n} levels.")
    for wv in sh.warn:
        print("WARNING:", wv)
    return 0


if __name__ == "__main__":
    sys.exit(main())
