#!/usr/bin/env python3
"""Write one drawing that shows what a design looks like, as SVG on standard output.

    python3 src/preview.py shoe_shelf --width 800 > shelf.svg

Takes the same options as the generators. The browser page shows this drawing above the form.
"""

import argparse
import sys

from models import MODELS


def main(argv=None):
    ap = argparse.ArgumentParser(allow_abbrev=False, epilog="All other options go to the generator.",
                                 description="Write a drawing of a design as SVG.")
    ap.add_argument("generator", choices=MODELS)
    options, rest = ap.parse_known_args(argv)
    model = MODELS[options.generator]
    try:
        drawing = model.preview(model.parse_arguments(rest))
    except ValueError as error:
        print(f"Cannot build this design:\n{error}", file=sys.stderr)
        return 1
    print(drawing.encode("ascii", "xmlcharrefreplace").decode())      # × and ° survive any terminal encoding, also on Windows
    return 0


if __name__ == "__main__":
    sys.exit(main())
