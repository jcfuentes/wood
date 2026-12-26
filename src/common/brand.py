"""The Wood name and woodpecker icon, as used on the guides, drawings and browser interface."""

import re
from base64 import b64encode
from pathlib import Path
from xml.sax.saxutils import escape

RESOURCES = Path(__file__).resolve().parents[2] / "resources"
ICON_SVG = RESOURCES / "woodpecker.svg"
ICON_PNG = RESOURCES / "woodpecker.png"          # the same icon, for browsers without SVG tab icons
STRIP = 34                                       # px added below a drawing for the mark


def icon_markup(size, attributes=""):
    """The icon as SVG markup of the given size, for use inside a page or drawing."""
    svg = ICON_SVG.read_text(encoding="utf-8").strip()
    return svg.replace("<svg ", f'<svg width="{size}" height="{size}" {attributes}'.rstrip() + " ", 1)


def icon_link():
    """HTML that gives a standalone page the icon in its browser tab."""
    data = b64encode(ICON_SVG.read_bytes()).decode("ascii")
    return f'<link rel="icon" type="image/svg+xml" href="data:image/svg+xml;base64,{data}">'


def sign_drawing(svg, model):
    """Add the icon, name and model version in a strip below a drawing, where they cannot cover any of it."""
    size = re.search(r'viewBox="0 0 ([\d.]+) ([\d.]+)" width="\1" height="\2"', svg)
    if not size or not svg.endswith("</svg>"):
        raise ValueError("not a drawing made by svg_document")
    width, height = float(size[1]), float(size[2])
    taller = f"{height + STRIP:g}"
    mark = (f'<rect y="{height:g}" width="{width:g}" height="{STRIP}" fill="#ffffff"/>\n'
            + icon_markup(24, f'x="{width - 34:g}" y="{height:g}"')
            + f'\n<text x="{width - 41:g}" y="{height + 16:g}" text-anchor="end" font-size="12" '
              f'fill="#315d42"><tspan font-weight="bold">Wood</tspan> · {escape(model)}</text>\n</svg>')
    signed = svg.replace(size[0], f'viewBox="0 0 {size[1]} {taller}" width="{size[1]}" height="{taller}"', 1)
    return signed.removesuffix("</svg>") + mark
