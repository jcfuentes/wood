#!/usr/bin/env python3
"""Generate materials, cut lists, assembly instructions, and SVG drawings for a shoe shelf.

Examples:
    python3 shoe_shelf.py
    python3 shoe_shelf.py -w 50 -n 4
    python3 shoe_shelf.py --height 80
    python3 shoe_shelf.py -o my_shelf --inline

The generated Markdown guide and SVG drawings are written to .artifacts by
default. All dimensions are in centimetres.
"""

import argparse
import os
import sys

from guide_common import fmt
from shoe_shelf_markdown import build
from shoe_shelf_model import Params, Shelf


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="Generate a Markdown build guide with SVG drawings for a shoe shelf with laminated 2x5 legs.")
    ap.add_argument("-w", "--width", type=float, default=100.0, help="outer width in cm (default 100)")
    ap.add_argument("-d", "--depth", type=float, default=32.0, help="outer depth in cm (default 32)")
    ap.add_argument("-n", "--levels", type=int, default=3, help="number of levels (default 3)")
    ap.add_argument("--clear", type=float, default=25.0, help="clear height between levels in cm (default 25)")
    ap.add_argument("--height", type=float, default=None, help="total height in cm (overrides --clear)")
    ap.add_argument("--robot", type=float, default=12.0, help="floor to rail underside in cm (default 12)")
    ap.add_argument("--robot-height", type=float, default=10.0, help="robot vacuum height in cm (default 10)")
    ap.add_argument("-t", "--thickness", type=float, default=2.0, help="stock thickness in cm (default 2)")
    ap.add_argument("--stock-width", type=float, default=5.0, help="stock width in cm (default 5)")
    ap.add_argument("--slat-gap", type=float, default=1.0, help="minimum gap between slats in cm (default 1)")
    ap.add_argument("--max-span", type=float, default=60.0, help="maximum span between rails in cm (default 60)")
    ap.add_argument("-l", "--stock", type=float, default=240.0, help="length of the boards you buy in cm (default 240)")
    ap.add_argument("--kerf", type=float, default=0.3, help="saw kerf in cm (default 0.3)")
    ap.add_argument("--fit", type=float, default=0.1, help="rails are cut this much shorter than the pocket, cm (default 0.1)")
    ap.add_argument("--load", type=float, default=15.0, help="kg per level for the sag check (default 15)")
    brace = ap.add_mutually_exclusive_group()
    brace.add_argument("--diagonal", action="store_true", help="diagonal back brace (3 levels or more)")
    brace.add_argument("--no-brace", action="store_true", help="leave out the back brace")
    ap.add_argument("--name", default="shoe-shelf", help="file name prefix (default shoe-shelf)")
    ap.add_argument("-o", "--out", default=".artifacts", help="output folder (default .artifacts)")
    ap.add_argument("--inline", action="store_true", help="embed the SVGs in the markdown instead of separate files")
    a = ap.parse_args(argv)

    for label, v in (("width", a.width), ("depth", a.depth), ("thickness", a.thickness),
                     ("stock-width", a.stock_width), ("stock", a.stock)):
        if v <= 0:
            ap.error(f"--{label} must be positive")
    if a.height is not None and a.height <= 0:
        ap.error("--height must be positive")

    p = Params(width=a.width, depth=a.depth, levels=a.levels, clear=a.clear, height=a.height,
               robot=a.robot, robot_height=a.robot_height, t=a.thickness, w=a.stock_width,
               slat_gap=a.slat_gap, max_span=a.max_span,
               stock=a.stock, kerf=a.kerf, fit=a.fit, load=a.load, diagonal=a.diagonal, no_brace=a.no_brace)
    try:
        sh = Shelf(p)
        md, figs = build(sh, a)
    except ValueError as e:
        print("Cannot build this design:\n" + str(e), file=sys.stderr)
        return 1

    os.makedirs(a.out, exist_ok=True)
    files = {f"{a.name}-guide.md": md}
    if not a.inline:
        for key, fig in figs.items():
            files[f"{a.name}-{key}.svg"] = fig.render()
    for name, content in files.items():
        path = os.path.join(a.out, name)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(content)
        print("wrote", path)
    boards = sh.packing()
    print(f"{len(boards)} board(s) of {fmt(p.stock)} cm needed. "
          f"Shelf {fmt(sh.W)} x {fmt(sh.D)} x {fmt(sh.H)} cm, {sh.n} levels.")
    for wv in sh.warn:
        print("WARNING:", wv)
    return 0


if __name__ == "__main__":
    sys.exit(main())
