#!/usr/bin/env python3
"""Write one drawing that shows what a design looks like, as SVG on standard output.

    python3 src/preview.py shoe_shelf --width 800 > shelf.svg

Takes the same options as the generators. The browser page shows this drawing above the form.
"""

import argparse
import json
import sys

from models import MODELS


def main(argv=None):
    ap = argparse.ArgumentParser(allow_abbrev=False, epilog="All other options go to the generator.",
                                 description="Write a drawing of a design as SVG.")
    ap.add_argument("generator", choices=MODELS)
    ap.add_argument("--json", action="store_true", help="write the drawing and the line below it as JSON")
    options, rest = ap.parse_known_args(argv)
    model = MODELS[options.generator]
    try:
        args = model.parse_arguments(rest)
        drawing, note = model.preview(args), model.preview_note(args)
    except ValueError as error:
        print(f"Cannot build this design:\n{error}", file=sys.stderr)
        return 1
    drawing = drawing.encode("ascii", "xmlcharrefreplace").decode()      # × and ° survive any terminal encoding, also on Windows
    print(json.dumps({"svg": drawing, "note": note}) if options.json else drawing)
    return 0


if __name__ == "__main__":
    sys.exit(main())
