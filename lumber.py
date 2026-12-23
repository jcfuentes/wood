#!/usr/bin/env python3
"""Find boards you can buy that a design can really be built from.

    python3 lumber.py birdhouse --roof flat
    python3 lumber.py shoe_shelf -w 800 -n 4

Takes the same options as the generators. Your design is recalculated with every
board on the list: its thickness, width and length replace your own, everything
else stays. A board is a match when the design can be built from it without a
warning that your own settings do not give.
"""

import json
import re
import sys

import birdhouse_guide
import shoe_shelf
from guide_common import fmt, markdown_table

SHOP = {
    "name": "Meine Holzhandlung: Fichte Glattkantbretter",
    "url": "https://meineholzhandlung.de/products/fichte-glattkantbretter-18mm",
    "checked": "2026-12-23",
}
# (thickness mm, width mm): {length mm: price in cents}. Read from the shop's product data on the
# date above, including VAT and without delivery. Boards that were sold out are left out:
# 21.5 x 70, 27 x 145, and 27 x 195 below 5100.
BOARDS = {
    (18, 45): {3000: 285, 4200: 399, 5100: 484},
    (18, 93): {3000: 540, 4200: 756, 5100: 918},
    (18, 120): {3000: 690, 4200: 966, 5100: 1173},
    (18, 143): {3000: 831, 4200: 1163, 5100: 1413},
    (18, 170): {3000: 957, 4200: 1339, 5100: 1616},
    (18, 195): {3000: 1110, 4200: 1554, 5100: 1887},
    (27, 45): {2700: 392, 4500: 653, 5100: 740},
    (27, 70): {3000: 536, 4200: 750, 5100: 910},
    (27, 95): {3000: 900, 4200: 1259, 5100: 1529},
    (27, 170): {4200: 1890, 5100: 2295},
    (27, 195): {5100: 2754},
}
SHARP_EDGED = {(18, 45)}


def birdhouse(argv, board=None):
    """(number of boards, warnings) for the design, with its boards replaced if given."""
    args = birdhouse_guide.parse_arguments(argv)
    if board:
        args.thickness, args.width, args.length = board
        needed = birdhouse_guide.MIN_FLOOR + 2 * args.thickness
        if args.width < needed:
            raise ValueError(f"too narrow: a birdhouse needs at least {fmt(needed)} mm at this thickness")
    return len(birdhouse_guide.make_design(args).boards), []


def shelf(argv, board=None):
    args = shoe_shelf.parse_arguments(argv)
    if board:
        args.thickness, args.stock_width, args.stock = board
    design = shoe_shelf.make_design(args)
    return len(design.packing()), design.warn


GENERATORS = {"birdhouse": birdhouse, "shoe_shelf": shelf}


def find_boards(generator, argv):
    """Matching boards, cheapest first, and the reason the other sizes do not match."""
    build = GENERATORS[generator]

    def kinds(warnings):                          # the same warning can quote another size
        return {re.sub(r"[\d.]+", "#", warning) for warning in warnings}

    problem, accepted = None, set()
    try:
        accepted = kinds(build(argv)[1])
    except ValueError as error:                   # your own boards do not work; others still may
        problem = error
    matches, rejected = [], []
    for (thickness, width), lengths in BOARDS.items():
        suitable, reason = False, ""
        for length, cents in lengths.items():
            try:
                count, warnings = build(argv, (thickness, width, length))
            except ValueError as error:
                reason = str(error)
                continue
            new = [warning for warning in warnings if kinds([warning]) - accepted]
            if new:
                reason = " ".join(new)
            else:
                suitable = True
                matches.append({"thickness": thickness, "width": width, "length": length, "count": count,
                                "price": cents / 100, "total": count * cents / 100,
                                "sharp": (thickness, width) in SHARP_EDGED, "warnings": warnings})
        if not suitable:
            rejected.append({"thickness": thickness, "width": width, "reason": reason})
    if problem and not matches:
        raise problem
    matches.sort(key=lambda board: board["total"])
    return {"shop": SHOP, "matches": matches, "rejected": rejected}


def report(found):
    lines = [f"{found['shop']['name']}, prices and stock of {found['shop']['checked']}, without delivery",
             found["shop"]["url"], ""]
    if found["matches"]:
        lines.append(markdown_table(["Board (mm)", "Buy", "Each", "Total"], [
            (f"{fmt(m['thickness'])} x {fmt(m['width'])}", f"{m['count']} x {fmt(m['length'])} mm",
             f"{m['price']:.2f} €", f"{m['total']:.2f} €") for m in found["matches"]]))
    else:
        lines.append("None of these boards suit this design.")
    if found["rejected"]:
        lines += ["", "Not suitable:"]
        lines += [f"- {fmt(r['thickness'])} x {fmt(r['width'])}: {r['reason']}" for r in found["rejected"]]
    return "\n".join(lines)


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] not in GENERATORS:
        print(f"usage: lumber.py {{{','.join(GENERATORS)}}} [--json] [generator options]", file=sys.stderr)
        return 2
    generator, options = argv[0], argv[1:]
    as_json = options[:1] == ["--json"]
    try:
        found = find_boards(generator, options[1:] if as_json else options)
    except ValueError as error:
        print(f"Cannot build this design:\n{error}", file=sys.stderr)
        return 1
    print(json.dumps(found) if as_json else report(found))
    return 0


if __name__ == "__main__":
    sys.exit(main())
