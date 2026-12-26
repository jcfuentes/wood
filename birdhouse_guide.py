#!/usr/bin/env python3
"""Generate a build guide (Markdown, HTML and SVG drawings) for a nest box for tits.

The box is built only with crosscuts from boards of a given width and length,
so every piece keeps the full board width. All dimensions are in millimetres.

Examples
--------
    python birdhouse_guide.py --width 180 --length 1200
    python birdhouse_guide.py -w 190 -l 1500 --thickness 22 --roof flat
    python birdhouse_guide.py -w 180 -l 1200 -o my_guide --name tit-box

Output (in <output folder>/birdhouse/<name>/): <name>-guide.html (complete in one
file), <name>-guide.md with <name>-cut-plan.svg and <name>-views.svg beside it, and <name>-settings.json.
"""
from __future__ import annotations

import argparse
import math
import sys
from dataclasses import dataclass, field
from xml.sax.saxutils import escape

from brand import sign_drawing
from cutting_order import JIG_THICKNESS, JIG_WIDTH, add_cutting_order, stop_settings
from fewer_settings import EXPLANATION, LIMIT, add_limit_option, add_suggestions, check_limit, limit_setting, suggest
from guide_common import (design_folder, design_name, exact, fmt as f, require_millimetres,
                          svg_document, write_files)
from guide_document import Guide, to_markdown, to_page
from guide_settings import SUFFIX, setting, settings_file, settings_rows

VERSION = "1.4"              # of this design; docs/birdhouse.md says when to raise it
MODEL = f"Birdhouse model {VERSION}"
TITLE = "Birdhouse for tits: build and maintenance guide"
S2 = math.sqrt(0.5)          # sin/cos of 45 degrees
FLOOR_RECESS = 10.0          # mm: floor sits this far above the bottom edge of the walls
ADJUSTABLE = {"height": "Wall height"}       # sizes that may change for fewer saw settings; boards are bought
ROOF_OVERHANG = 20.0         # mm: roof overhang beyond the front and back walls
FLAT_RISE = 30.0             # mm: back wall is this much higher than the front (flat roof)
MIN_FLOOR = 120.0            # mm: smallest inside floor side for tits
MIN_HOLE_ABOVE_FLOOR = 120.0 # mm: entrance bottom edge above the floor (120-150 recommended)

WALL, FLOOR_COL, ROOF_A, ROOF_B = "#e8c98f", "#d2ac6a", "#c9a56a", "#b38a4d"


# --------------------------------------------------------------------------
# Model
# --------------------------------------------------------------------------
@dataclass
class Hole:
    x: float      # mm along the piece, from its bottom end
    y: float      # mm across the piece, from one long edge
    d_mm: float   # diameter in mm


@dataclass
class Piece:
    key: str
    label: str
    length: float                    # mm, along the grain
    shape: str = "rect"              # rect | gable | slant
    holes: list = field(default_factory=list)
    notes: list = field(default_factory=list)
    start: float = 0.0               # mm from the start of its board
    board: int = 0                   # 1-based board number


@dataclass
class Board:
    items: list = field(default_factory=list)
    cursor: float = 0.0


class Design:
    def __init__(self, width, length, thickness, height, roof, kerf, trim, entrance):
        for label, v in (("width", width), ("length", length), ("thickness", thickness), ("height", height),
                         ("entrance", entrance), ("kerf", kerf), ("trim", trim)):
            if not math.isfinite(v):
                raise ValueError(f"{label} must be a finite number")
            if v < 0 or (v == 0 and label not in ("kerf", "trim")):
                raise ValueError(f"{label} must be positive")
        for label, v, smallest in (("width", width, 60), ("length", length, 300), ("height", height, 60),
                                   ("thickness", thickness, 5)):
            require_millimetres(label, v, smallest)
        self.W, self.L, self.T, self.H = width, length, thickness, height
        self.roof = roof
        self.kerf = kerf
        self.trim = trim
        self.entrance = entrance

        self.gable = roof == "gable"
        self.apex = self.W / 2 if self.gable else 0.0      # extra height of the 45 degree gable
        self.rise = 0.0 if self.gable else FLAT_RISE        # back is higher than front (flat roof)
        # The sides fit between front and back, so the flat roof climbs `rise` over their width W.
        self.slope = self.rise / self.W
        self.roof_angle = math.degrees(math.atan(self.slope))
        self.bevel = self.T * self.slope                    # mm taken off the outer top edge of the front
        self.floor_len = self.W - 2 * self.T                # inside width = floor length
        self.inside_depth = self.W
        self.outer_d = self.W + 2 * self.T
        self.hole_center = self.H - 40.0
        self.hole_r = self.entrance / 2.0
        self.hole_above_floor = self.hole_center - self.hole_r - (FLOOR_RECESS + self.T)
        self.roof_len = self.outer_d + 2 * ROOF_OVERHANG
        self.screw = int(math.ceil(2 * self.T / 5.0) * 5)  # mm
        self.validate()
        self.pieces = self.make_pieces()
        self.boards = self.pack()

    # ---- checks ---------------------------------------------------------
    def validate(self):
        errs = []
        if self.floor_len < MIN_FLOOR:
            errs.append(
                f"Inside width would be only {f(self.floor_len)} mm (tits need at least "
                f"{f(MIN_FLOOR)} mm). Use boards at least {f(MIN_FLOOR + 2 * self.T)} mm wide."
            )
        if self.hole_above_floor < MIN_HOLE_ABOVE_FLOOR:
            errs.append(
                f"The entrance would be only {f(self.hole_above_floor)} mm above the floor "
                f"(minimum {f(MIN_HOLE_ABOVE_FLOOR)} mm). Increase --height."
            )
        if self.hole_center + self.hole_r >= self.H or 2 * self.hole_r >= self.floor_len:
            errs.append(f"The entrance (Ø{f(self.entrance)} mm) is too large for the front panel.")
        if errs:
            raise ValueError("\n".join(errs))

    # ---- pieces ---------------------------------------------------------
    def make_pieces(self):
        W, H = self.W, self.H
        shape_fb = "gable" if self.gable else "rect"
        out = []
        out.append(Piece(
            "front", "FRONT", H + self.apex, shape_fb,
            [Hole(self.hole_center, W / 2, self.entrance)],
            [f"entrance Ø{f(self.entrance)} mm", f"{f(self.hole_center)} mm from bottom"]
            + ([] if self.gable else [f"bevel top {f(self.roof_angle)}°"]),
        ))
        back_len = H + (self.apex if self.gable else self.rise)
        out.append(Piece(
            "back", "BACK", back_len, shape_fb,
            [Hole(back_len - 20 if not self.gable else H - 20, W * 0.28, 5),
             Hole(back_len - 20 if not self.gable else H - 20, W * 0.72, 5)],
            ["2 hanging holes"],
        ))
        for _ in range(2):
            out.append(Piece(
                "side", "SIDE", H + self.rise, "rect" if self.gable else "slant",
                [Hole(H - 30, W * 0.25, 6), Hole(H - 30, W * 0.75, 6)],
                ["2 vent holes Ø6"] + ([] if self.gable else ["slanted top"]),
            ))
        F = self.floor_len
        out.append(Piece(
            "floor", "FLOOR", F, "rect",
            [Hole(40, W * 0.25, 5), Hole(40, W * 0.75, 5),
             Hole(F - 40, W * 0.25, 5), Hole(F - 40, W * 0.75, 5)],
            ["4 drain holes Ø5"],
        ))
        if self.gable:
            out.append(Piece("roofA", "ROOF A", self.roof_len, "rect", [], ["fixed, top edge at peak"]))
            out.append(Piece("roofB", "ROOF B", self.roof_len, "rect", [], ["lid, overlaps A"]))
        else:
            out.append(Piece("roof", "ROOF", self.roof_len, "rect", [], ["removable lid"]))
        return out

    # ---- packing pieces on boards --------------------------------------
    def pack(self):
        boards = []
        for p in sorted(self.pieces, key=lambda q: -q.length):
            if self.trim + self.kerf + p.length + self.kerf > self.L + 1e-9:
                raise ValueError(
                    f"The {p.label.lower()} ({f(p.length)} mm) does not fit on a {f(self.L)} mm board."
                )
            for b in boards:
                if b.cursor + p.length + self.kerf <= self.L + 1e-9:
                    break
            else:
                b = Board(cursor=self.trim + self.kerf)
                boards.append(b)
            p.start = b.cursor
            p.board = boards.index(b) + 1
            b.cursor += p.length + self.kerf
            b.items.append(p)
        return boards

    def scrap(self, board: Board) -> float:
        return self.L - board.cursor

    @property
    def outside(self):
        """Width, depth and height of the walls in mm, without the roof."""
        return self.W, self.outer_d, self.H + self.apex + self.rise

    def board_pieces(self):
        """The (name, length) pairs on each board, in cutting order."""
        return [[(p.label.title(), p.length) for p in board.items] for board in self.boards]

    @property
    def lid_name(self):
        return "roof board B" if self.gable else "the roof board"

    @property
    def screws_total(self):
        base = 6 + 6 + 8                      # back-sides, front-sides, floor
        base += 8 if self.gable else 4        # roof
        return base


# --------------------------------------------------------------------------
# SVG helpers
# --------------------------------------------------------------------------
DEFS = (
    '<pattern id="waste" width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
    '<line x1="0" y1="0" x2="0" y2="8" stroke="#c0392b" stroke-width="1.5"/></pattern>'
    '<pattern id="scrap" width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
    '<line x1="0" y1="0" x2="0" y2="8" stroke="#999" stroke-width="1.5"/></pattern>'
)


def pts_str(pts):
    return " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)


class Canvas:
    """World (mm, y up) -> pixel (y down) transform."""

    def __init__(self, ox, oy, s):
        self.ox, self.oy, self.s = ox, oy, s

    def X(self, x):
        return self.ox + x * self.s

    def Y(self, y):
        return self.oy - y * self.s

    def pts(self, world):
        return [(self.X(x), self.Y(y)) for x, y in world]


def hdim(c, x1, x2, ypx, label):
    a, b = c.X(x1), c.X(x2)
    return (
        f'<g stroke="#222" stroke-width="1" fill="#222" font-size="12" text-anchor="middle">'
        f'<line x1="{a:.1f}" y1="{ypx:.1f}" x2="{b:.1f}" y2="{ypx:.1f}"/>'
        f'<line x1="{a:.1f}" y1="{ypx-5:.1f}" x2="{a:.1f}" y2="{ypx+5:.1f}"/>'
        f'<line x1="{b:.1f}" y1="{ypx-5:.1f}" x2="{b:.1f}" y2="{ypx+5:.1f}"/>'
        f'<text x="{(a+b)/2:.1f}" y="{ypx-7:.1f}" stroke="none">{escape(label)}</text></g>'
    )


def vdim(c, y1, y2, xpx, label):
    a, b = c.Y(y1), c.Y(y2)
    mid = (a + b) / 2
    return (
        f'<g stroke="#222" stroke-width="1" fill="#222" font-size="12" text-anchor="middle">'
        f'<line x1="{xpx:.1f}" y1="{a:.1f}" x2="{xpx:.1f}" y2="{b:.1f}"/>'
        f'<line x1="{xpx-5:.1f}" y1="{a:.1f}" x2="{xpx+5:.1f}" y2="{a:.1f}"/>'
        f'<line x1="{xpx-5:.1f}" y1="{b:.1f}" x2="{xpx+5:.1f}" y2="{b:.1f}"/>'
        f'<text x="{xpx-7:.1f}" y="{mid:.1f}" stroke="none" '
        f'transform="rotate(-90 {xpx-7:.1f} {mid:.1f})">{escape(label)}</text></g>'
    )


def angle_mark(x, y, start, end, label, r=20):
    """Arc between two directions (degrees, clockwise on the page) around a pixel point."""
    ax, ay, bx, by = (x + r * math.cos(math.radians(start)), y + r * math.sin(math.radians(start)),
                      x + r * math.cos(math.radians(end)), y + r * math.sin(math.radians(end)))
    middle = math.radians((start + end) / 2)
    tx, ty = x + (r + 13) * math.cos(middle), y + (r + 13) * math.sin(middle) + 4
    return (f'<path d="M {ax:.1f} {ay:.1f} A {r} {r} 0 0 1 {bx:.1f} {by:.1f}" fill="none" stroke="#222"/>'
            f'<text x="{tx:.1f}" y="{ty:.1f}" text-anchor="middle" font-size="11" font-weight="bold" fill="#222" '
            f'stroke="#fff" stroke-width="3" paint-order="stroke">{escape(label)}</text>')


# --------------------------------------------------------------------------
# SVG 1: cutting plan
# --------------------------------------------------------------------------
def svg_cut_plan(d: Design) -> str:
    s = 720.0 / d.L
    left, top = 60, 80
    bh = d.W * s
    block = bh + 100
    n = len(d.boards)
    width, height = 820, int(top + n * block + 110)

    o = [f'<rect width="{width}" height="{height}" fill="#ffffff"/>',
         f'<text x="{width/2:.0f}" y="30" text-anchor="middle" font-size="20" font-weight="bold" fill="#222">'
         f'Cutting plan: boards {f(d.W)} × {f(d.T)} mm, length {f(d.L)} mm</text>',
         f'<text x="{width/2:.0f}" y="50" text-anchor="middle" font-size="12" fill="#555">'
         f'Scale: 10 mm = {s * 10:.1f} px. Red strips are the saw kerf ({f(d.kerf)} mm).</text>']

    hp = d.H * s
    settings = stop_settings(d.board_pieces())
    for bi, b in enumerate(d.boards):
        y0 = top + bi * block + 40
        o.append(f'<g transform="translate({left},{y0:.1f})">')
        o.append(f'<text x="0" y="-42" font-size="14" font-weight="bold" fill="#222">'
                 f'Board {bi+1} ({f(d.L)} × {f(d.W)} × {f(d.T)} mm)</text>')
        o.append(f'<rect x="0" y="0" width="{d.L*s:.1f}" height="{bh:.1f}" fill="#f3e3c3" '
                 f'stroke="#5a3e1b" stroke-width="2"/>')
        # trim strip + its kerf
        o.append(f'<rect x="0" y="0" width="{d.trim*s:.1f}" height="{bh:.1f}" fill="url(#scrap)" stroke="#999"/>')
        o.append(f'<rect x="{d.trim*s:.1f}" y="0" width="{max(d.kerf*s,1.5):.1f}" height="{bh:.1f}" fill="#c0392b"/>')

        for p in b.items:
            x0, ln = p.start * s, p.length * s
            if p.shape == "gable":
                shape = [(x0, 0), (x0 + hp, 0), (x0 + ln, bh / 2), (x0 + hp, bh), (x0, bh)]
                waste = [[(x0 + hp, 0), (x0 + ln, 0), (x0 + ln, bh / 2)],
                         [(x0 + hp, bh), (x0 + ln, bh), (x0 + ln, bh / 2)]]
            elif p.shape == "slant":
                shape = [(x0, 0), (x0 + hp, 0), (x0 + ln, bh), (x0, bh)]
                waste = [[(x0 + hp, 0), (x0 + ln, 0), (x0 + ln, bh)]]
            else:
                shape = [(x0, 0), (x0 + ln, 0), (x0 + ln, bh), (x0, bh)]
                waste = []
            o.append(f'<polygon points="{pts_str(shape)}" fill="{WALL}" stroke="#222" stroke-width="1.5"/>')
            for w in waste:
                o.append(f'<polygon points="{pts_str(w)}" fill="url(#waste)" stroke="#c0392b" stroke-dasharray="5 3"/>')
            if p.shape == "gable":
                o.append(angle_mark(x0 + hp, 0, 0, 45, "45°"))
                o.append(angle_mark(x0 + hp, bh, 315, 360, "45°"))
            elif p.shape == "slant":                 # dashed line: where a square cut would run
                o.append(f'<line x1="{x0+hp:.1f}" y1="0" x2="{x0+hp:.1f}" y2="{bh:.1f}" stroke="#222" '
                         f'stroke-dasharray="3 3"/>')
                o.append(f'<text x="{x0+hp-5:.1f}" y="{bh-6:.1f}" text-anchor="end" font-size="10" '
                         f'font-weight="bold" fill="#222">{f(d.roof_angle)}° off square</text>')
            for h in p.holes:
                r = max(2.5, h.d_mm / 2.0 * s)
                o.append(f'<circle cx="{x0 + h.x*s:.1f}" cy="{h.y*s:.1f}" r="{r:.1f}" fill="#fff" stroke="#222" stroke-width="1.2"/>')
            body = ln if p.shape == "rect" else hp
            if p.key == "front":                 # keep the text clear of the entrance hole
                body = (d.hole_center - d.hole_r) * s
            ty, ny = (0.52, 0.64) if p.key == "floor" else (0.40, 0.58)   # between the drain holes
            cx = x0 + body / 2
            o.append(f'<text x="{cx:.1f}" y="{bh*ty:.1f}" text-anchor="middle" font-size="14" '
                     f'font-weight="bold" fill="#222">{p.label}</text>')
            if body > 80:
                for i, note in enumerate(p.notes):
                    o.append(f'<text x="{cx:.1f}" y="{bh*ny + i*12:.1f}" text-anchor="middle" '
                             f'font-size="10" fill="#222">{escape(note)}</text>')
            if p.key in ("front", "back", "side"):
                o.append(f'<text x="{x0+4:.1f}" y="12" font-size="9" fill="#555">bottom</text>')
            # kerf strip and cut line after the piece
            o.append(f'<rect x="{x0+ln:.1f}" y="0" width="{max(d.kerf*s,1.5):.1f}" height="{bh:.1f}" fill="#c0392b"/>')
            o.append(f'<line x1="{x0+ln:.1f}" y1="-8" x2="{x0+ln:.1f}" y2="{bh+8:.1f}" stroke="#c0392b" '
                     f'stroke-width="1.2" stroke-dasharray="6 4"/>')
            # length dimension above
            o.append(f'<g stroke="#222" stroke-width="1" fill="#222" font-size="12" text-anchor="middle">'
                     f'<line x1="{x0:.1f}" y1="-16" x2="{x0+ln:.1f}" y2="-16"/>'
                     f'<line x1="{x0:.1f}" y1="-21" x2="{x0:.1f}" y2="-11"/>'
                     f'<line x1="{x0+ln:.1f}" y1="-21" x2="{x0+ln:.1f}" y2="-11"/>'
                     f'<text x="{x0+ln/2:.1f}" y="-22" stroke="none">{f(p.length)} mm</text></g>')
            o.append(f'<text x="{x0+ln/2:.1f}" y="{bh+20:.1f}" text-anchor="middle" font-size="11" fill="#222">'
                     f'setting {settings[round(p.length, 2)]}</text>')

        # scrap at the end
        sx = b.cursor * s
        o.append(f'<rect x="{sx:.1f}" y="0" width="{(d.L*s - sx):.1f}" height="{bh:.1f}" fill="url(#scrap)" stroke="#999"/>')
        if d.L * s - sx > 70:
            o.append(f'<text x="{(sx + d.L*s)/2:.1f}" y="{bh/2+4:.1f}" text-anchor="middle" font-size="12" '
                     f'fill="#666">scrap {f(d.scrap(b))} mm</text>')
        # width dimension
        o.append(f'<g stroke="#222" stroke-width="1" fill="#222" font-size="12">'
                 f'<line x1="-14" y1="0" x2="-14" y2="{bh:.1f}"/><line x1="-19" y1="0" x2="-9" y2="0"/>'
                 f'<line x1="-19" y1="{bh:.1f}" x2="-9" y2="{bh:.1f}"/>'
                 f'<text x="-22" y="{bh/2:.1f}" stroke="none" text-anchor="middle" '
                 f'transform="rotate(-90 -22 {bh/2:.1f})">{f(d.W)} mm</text></g>')
        o.append('</g>')

    ly = top + n * block + 5
    o.append(f'<g transform="translate({left},{ly:.1f})" font-size="12" fill="#222">')
    o.append('<line x1="0" y1="8" x2="30" y2="8" stroke="#c0392b" stroke-width="1.5" stroke-dasharray="6 4"/>')
    o.append('<text x="38" y="12">saw cut: put the blade just outside this line, on the waste side; the line stays on your piece</text>')
    o.append('<rect x="0" y="22" width="30" height="14" fill="url(#waste)" stroke="#c0392b"/>')
    o.append('<text x="38" y="34">waste from the angled cuts</text>')
    o.append('<rect x="0" y="44" width="30" height="14" fill="url(#scrap)" stroke="#999"/>')
    o.append(f'<text x="38" y="56">trim (squares the board end, {f(d.trim)} mm) and leftover scrap</text>')
    o.append('<circle cx="15" cy="74" r="5" fill="#fff" stroke="#222"/>')
    o.append('<text x="38" y="78">drilled holes (entrance, hanging, vent, drain)</text>')
    o.append('</g>')
    return svg_document(width, height, "\n".join(o), definitions=DEFS,
                        font_family="Arial, Helvetica, sans-serif")


# --------------------------------------------------------------------------
# SVG 2: front view and side section
# --------------------------------------------------------------------------
def svg_views(d: Design) -> str:
    W, T, H, D = d.W, d.T, d.H, d.outer_d
    apex = d.apex
    hmax = H + max(apex, d.rise) + 1.5 * T
    s = min(0.8, 300.0 / hmax, 340.0 / (1.5 * W))
    oy = 95 + hmax * s
    width, height = 820, int(oy + 100)
    top_front = H + apex
    top_back = H + (apex if d.gable else d.rise)

    o = [f'<rect width="{width}" height="{height}" fill="#ffffff"/>',
         f'<text x="{width/2:.0f}" y="30" text-anchor="middle" font-size="20" font-weight="bold" fill="#222">'
         f'Assembled box ({"45° gable roof" if d.gable else "flat roof, slightly tilted"})</text>']

    def poly(c, world, fill, stroke="#222", extra=""):
        return (f'<polygon points="{pts_str(c.pts(world))}" fill="{fill}" stroke="{stroke}" '
                f'stroke-width="1.5" {extra}/>')

    def label_at(c, x, y, txt, rot=0, size=11):
        return (f'<text transform="translate({c.X(x):.1f} {c.Y(y)+4:.1f}) rotate({rot})" '
                f'text-anchor="middle" font-size="{size}" fill="#222">{escape(txt)}</text>')

    # ------------------------- front view -------------------------------
    cf = Canvas(120, oy, s)
    o.append(f'<text x="{cf.X(W/2):.1f}" y="68" text-anchor="middle" font-size="15" font-weight="bold" fill="#222">Front view</text>')
    wall = ([(0, 0), (W, 0), (W, H), (W / 2, H + apex), (0, H)] if d.gable
            else [(0, 0), (W, 0), (W, H), (0, H)])
    o.append(poly(cf, wall, WALL))
    # floor (hidden behind the front panel)
    o.append(poly(cf, [(T, FLOOR_RECESS), (W - T, FLOOR_RECESS), (W - T, FLOOR_RECESS + T), (T, FLOOR_RECESS + T)],
                  "none", "#777", 'stroke-dasharray="4 3"'))
    o.append(f'<circle cx="{cf.X(W/2):.1f}" cy="{cf.Y(d.hole_center):.1f}" r="{d.hole_r*s:.1f}" '
             f'fill="#fff" stroke="#222" stroke-width="1.5"/>')
    o.append(label_at(cf, W / 2, d.hole_center - d.hole_r - 12, f"Ø{f(d.entrance)} mm"))

    if d.gable:
        ap = (W / 2, H + apex)
        nl, dl, nr, dr = (-S2, S2), (-S2, -S2), (S2, S2), (S2, -S2)
        add = lambda p, v, k: (p[0] + v[0] * k, p[1] + v[1] * k)
        a1 = add(ap, dl, W)
        A = [ap, a1, add(a1, nl, T), add(ap, nl, T)]
        s0 = add(ap, nl, T)
        b1 = add(s0, dr, W)
        B = [s0, b1, add(b1, nr, T), add(s0, nr, T)]
        o.append(poly(cf, A, ROOF_A))
        o.append(poly(cf, B, ROOF_B))
        ca = (sum(p[0] for p in A) / 4, sum(p[1] for p in A) / 4)
        cb = (sum(p[0] for p in B) / 4, sum(p[1] for p in B) / 4)
        o.append(label_at(cf, ca[0], ca[1], "roof A", -45, 10))
        o.append(label_at(cf, cb[0], cb[1], "roof B (lid)", 45, 10))
        o.append(f'<line x1="{cf.X(0):.1f}" y1="{cf.Y(H):.1f}" x2="{cf.X(W):.1f}" y2="{cf.Y(H):.1f}" '
                 f'stroke="#222" stroke-dasharray="3 3"/>')
        o.append(angle_mark(cf.X(0), cf.Y(H), 315, 360, "45°"))
        o.append(angle_mark(cf.X(W), cf.Y(H), 180, 225, "45°"))
        min_x, max_x = a1[0], b1[0] + S2 * T
    else:
        edge = H - (T + ROOF_OVERHANG) * d.slope          # underside of the roof at its front edge
        rear = H + d.rise + (T + ROOF_OVERHANG) * d.slope + T
        o.append(poly(cf, [(0, edge + T), (W, edge + T), (W, rear), (0, rear)], ROOF_A))
        o.append(poly(cf, [(0, edge), (W, edge), (W, edge + T), (0, edge + T)], ROOF_B))
        o.append(label_at(cf, W / 2, edge + T / 2, "roof (lid)", 0, 10))
        min_x, max_x = 0.0, W

    o.append(hdim(cf, 0, W, cf.Y(0) + 30, f"{f(W)} mm"))
    o.append(vdim(cf, 0, H, cf.X(min_x) - 20, f"{f(H)} mm"))
    if d.gable:
        o.append(vdim(cf, 0, top_front, cf.X(max_x) + 22, f"{f(top_front)} mm to the peak"))
    o.append(vdim(cf, 0, d.hole_center, cf.X(W * 0.82), f"{f(d.hole_center)} mm"))

    # ------------------------- side section -----------------------------
    cs = Canvas(530, oy, s)
    o.append(f'<text x="{cs.X(D/2):.1f}" y="68" text-anchor="middle" font-size="15" font-weight="bold" fill="#222">'
             f'Side view, cut through the middle (side wall removed)</text>')
    o.append(poly(cs, [(0, 0), (T, 0), (T, top_front), (0, top_front - d.bevel)], WALL))
    o.append(poly(cs, [(D - T, 0), (D, 0), (D, top_back), (D - T, top_back)], WALL))
    o.append(poly(cs, [(T, FLOOR_RECESS), (D - T, FLOOR_RECESS), (D - T, FLOOR_RECESS + T), (T, FLOOR_RECESS + T)],
                  FLOOR_COL))
    # entrance hole through the front panel
    o.append(poly(cs, [(0, d.hole_center - d.hole_r), (T, d.hole_center - d.hole_r),
                       (T, d.hole_center + d.hole_r), (0, d.hole_center + d.hole_r)],
                  "#fff", "#222", 'stroke-dasharray="3 2"'))
    if d.gable:
        apex_y = H + apex
        low = apex_y - W * S2
        high = apex_y + 2 * T * S2
        o.append(poly(cs, [(-ROOF_OVERHANG, low), (D + ROOF_OVERHANG, low),
                           (D + ROOF_OVERHANG, high), (-ROOF_OVERHANG, high)], ROOF_A,
                      "#222", 'fill-opacity="0.55"'))
        o.append(label_at(cs, D / 2, (low + high) / 2 - 3, "roof boards (seen from the side)", 0, 11))
    else:
        def under(x):                                    # underside of the roof
            return H + (x - T) * d.slope
        xa, xb = -ROOF_OVERHANG, D + ROOF_OVERHANG
        o.append(poly(cs, [(xa, under(xa)), (xb, under(xb)), (xb, under(xb) + T), (xa, under(xa) + T)], ROOF_B))
        o.append(label_at(cs, D / 2, under(D / 2) + T + 24,
                          f"roof slopes {f(d.roof_angle)}° to the front", 0, 11))
        o.append(label_at(cs, D / 2, H - 22, f"front top edge: {f(d.roof_angle)}° bevel", 0, 10))

    o.append(vdim(cs, FLOOR_RECESS + T, d.hole_center - d.hole_r, cs.X(D / 2),
                  f"{f(d.hole_above_floor)} mm floor to entrance"))
    o.append(hdim(cs, T, D - T, cs.Y(0) + 30, f"inside depth {f(d.inside_depth)} mm"))
    o.append(hdim(cs, 0, D, cs.Y(0) + 58, f"outside depth {f(D)} mm"))
    back_h = H + d.rise
    o.append(vdim(cs, 0, back_h, cs.X(D + ROOF_OVERHANG) + 26, f"{f(back_h)} mm"))
    o.append(label_at(cs, T / 2, -13, "front", 0, 11))
    o.append(label_at(cs, D - T / 2, -13, "back", 0, 11))

    o.append(f'<text x="60" y="{height-12}" font-size="12" fill="#444">'
             f'Inside floor {f(d.floor_len)} × {f(d.inside_depth)} mm. The floor sits {f(FLOOR_RECESS)} mm above the '
             f'bottom edge of the walls. Dashed line (left) = floor hidden behind the front panel.</text>')
    return svg_document(width, height, "\n".join(o),
                        font_family="Arial, Helvetica, sans-serif")


# --------------------------------------------------------------------------
# Guide content
# --------------------------------------------------------------------------
def design_settings(d: Design, name: str, limit: float = LIMIT) -> list:
    return [
        setting("Board width", d.W, "mm"),
        setting("Board length", d.L, "mm"),
        setting("Board thickness", d.T, "mm"),
        setting("Wall height", d.H, "mm"),
        setting("Roof", d.roof),
        setting("Entrance diameter", d.entrance, "mm"),
        setting("Saw kerf", d.kerf, "mm"),
        setting("End trim", d.trim, "mm"),
        limit_setting(limit),
        setting("Design name", name),
    ]


def guide_content(d: Design, name: str, suggestions=None) -> Guide:
    W, T, H, L = d.W, d.T, d.H, d.L
    F = d.floor_len
    screws = d.screws_total
    lid = d.lid_name
    n_boards = len(d.boards)
    eave_run = W * S2 - W / 2

    # grouped cut list
    groups = {}
    for p in d.pieces:
        group = groups.setdefault(p.key, {"label": p.label, "len": p.length, "qty": 0, "boards": set()})
        group["qty"] += 1
        group["boards"].add(p.board)
    names = {"front": "Front", "back": "Back", "side": "Side", "floor": "Floor",
             "roofA": "Roof A (fixed)", "roofB": "Roof B (removable lid)", "roof": "Roof (removable lid)"}

    g = Guide()
    g.heading(1, TITLE)
    g.text(f"**{MODEL}**")
    g.text(f"Generated for boards **{f(W)} mm wide, {f(T)} mm thick and {f(L)} mm long**. "
        f"Only crosscuts are needed, so every piece keeps the full {f(W)} mm width. "
        f"You need **{n_boards} board{'s' if n_boards != 1 else ''}**.")
    g.text("**Parameters given to the script**")
    g.table(["Parameter", "Value"], settings_rows(design_settings(d, name, suggestions["limit"] if suggestions else LIMIT)))
    summary_rows = [
        ("Outside size", f"{f(W)} mm wide × {f(d.outer_d)} mm deep"),
        ("Wall height", f"{f(H)} mm" + (f" ({f(H + d.apex)} mm to the peak)" if d.gable else f" (back wall {f(H + d.rise)} mm)")),
        ("Inside floor", f"{f(F)} × {f(d.inside_depth)} mm"),
        ("Entrance", f"Ø{f(d.entrance)} mm, {f(d.hole_center)} mm from the bottom of the front"),
        ("Floor to bottom of entrance", f"{f(d.hole_above_floor)} mm"),
        ("Roof", "45° gable, two boards, one removable" if d.gable else f"flat, back {f(d.rise)} mm higher than the front, one removable board"),
    ]
    g.table(["", ""], summary_rows)

    g.heading(2, "Drawings")
    g.figure("Cutting plan", f"{name}-cut-plan.svg", svg_cut_plan(d))
    g.figure("Assembled views", f"{name}-views.svg", svg_views(d))

    g.heading(2, "1. What you need")
    g.bullet(f"**Wood:** {n_boards} board{'s' if n_boards != 1 else ''}, {f(W)} × {f(T)} × {f(L)} mm, untreated. No preservative or paint inside.")
    g.bullet("**Tools:** hand circular saw, drill, hole saw or Forstner bit "
        f"({f(d.entrance)} mm), 3 mm bit (pilot holes), 5 and 6 mm bits, tape measure, square, pencil, clamps, "
        "a straightedge to guide the saw.")
    g.bullet(f"**Hardware:** about {screws + 4} exterior or stainless screws 4 × {d.screw} mm "
        f"(the build uses {screws}, the rest is spare) and 2 longer screws (5 × 60 mm) for hanging.")

    g.heading(2, "2. Cut list")
    cut_rows = []
    for key, group in groups.items():
        boards = ", ".join(str(board) for board in sorted(group["boards"]))
        cut_rows.append((names[key], group["qty"], f(group["len"]), f(W), boards))
    g.table(["Piece", "Qty", "Length (mm)", "Width (mm)", "Board"], cut_rows)
    for i, b in enumerate(d.boards):
        used = sum(p.length for p in b.items)
        g.text(f"Board {i+1} uses {f(used)} mm of {f(L)} mm; about {f(d.scrap(b))} mm is left as scrap "
            f"(after the saw kerf and the {f(d.trim)} mm trim).")

    g.heading(2, "3. How to cut")
    g.text(f"The saw blade turns about **{f(d.kerf)} mm** of wood into sawdust at every cut. "
        "This is already counted in the plan, so you only have to place the blade correctly.")

    g.heading(3, "Cutting order for the circular saw")
    add_cutting_order(g, d.board_pieces(), width=W, thickness=T, kerf=d.kerf, angles=True,
                      suggestions=lambda guide: add_suggestions(guide, suggestions),
                      first=f"Cut {f(d.trim)} mm off one end of every board to get a clean square end."
                      if d.trim else "Check that one end of every board is square. The plan has no allowance for trimming it.")

    g.heading(3, "Without a jig")
    g.text("Keep the same order, and mark each piece by hand:")
    g.step("Draw each cut line with the square.")
    g.step("Clamp the straightedge so the blade runs just **outside** the line, on the side of the waste "
        "or of the next piece. The pencil line must stay on the piece you are keeping.")
    g.step("After each cut the board has a fresh, square end. Measure the next piece from that new end, "
        "never from an old line, so the kerf does not add up.")

    g.heading(3, "Angles and holes")
    if d.gable:
        g.text("**Gable peaks (front and back panels):**")
        g.step(f"On each of these two pieces, mark {f(H)} mm from the bottom end on both long edges.")
        g.step(f"Mark the center of the top end ({f(W/2)} mm from each edge).")
        g.step(f"Join the two {f(H)} mm marks to the center point. Both lines run at **45°** to the long edges.")
        g.step("With the panel already cut free from the board, saw along each line and out through the top end. "
            "Keep the blade upright (0° tilt): the angle is across the face, not through the thickness.")
        g.text("The two roof boards need no angled cuts. Their square ends meet at the peak, "
            "where roof B covers the end of roof A.")
    else:
        g.text("**Slanted tops (side panels):**")
        g.step(f"Mark {f(H)} mm from the bottom end on one long edge and {f(H + d.rise)} mm on the other long edge.")
        g.step("Join the two marks and cut off the corner, with the blade upright (0° tilt). Flip the board over for the second side so you get a mirror image. "
            f"The cut is {f(d.roof_angle)}° off square.")
        g.text("**Bevelled top edge (front panel):**")
        g.text(f"The roof slopes, so a square top edge would hold it up at the outside by about {f(d.bevel)} mm.")
        g.step("Choose the outside face. On it, draw a line across the full width, "
            f"**{f(d.bevel)} mm** below the top edge.")
        g.step(f"Plane or sand the top edge down to that line, or saw it with the blade tilted to **{f(d.roof_angle)}°**. "
            f"The inside edge must stay at {f(H)} mm; only the outside edge gets lower.")
        g.step("Leave the top of the back panel square. The roof rests on its inside edge, "
            "and the thin gap that opens towards the outside is normal.")

    g.text("**Tip for repeatable angles:** a crosscut jig holds the board and guides the saw, so matching pieces "
        "come out the same. One example for hand circular saws is the Kreg Crosscut Station KMA4100. "
        f"Its maker lists crosscuts up to {f(JIG_WIDTH)} mm wide, angles from 0° to 45° and boards up to {f(JIG_THICKNESS)} mm thick. "
        + (f"Your boards are {f(W)} × {f(T)} mm, within its square-cut limits. " if W <= JIG_WIDTH and T <= JIG_THICKNESS
           else f"**Your boards are {f(W)} × {f(T)} mm, too large for it.** ")
        + f"Set it to **{f(45 if d.gable else d.roof_angle)}°** and make a test cut in scrap first, "
        "because an angled cut needs more travel than a square one.")

    g.text("**Holes:**")
    g.bullet(f"Front: entrance hole Ø{f(d.entrance)} mm, centered across the width, {f(d.hole_center)} mm from the bottom end. "
        f"{f(d.entrance)} mm suits blue and coal tits; 32 mm suits great tits but also lets in sparrows.")
    g.bullet("Floor: four 5 mm drainage holes.")
    g.bullet("Sides: two 6 mm ventilation holes near the top of each side.")
    g.bullet("Back: two 5 mm holes near the top for the hanging screws.")
    g.bullet("No perch. Optional: scratch a few horizontal grooves below the entrance on the inside of the front, "
        "so fledglings can climb out.")

    g.heading(2, "4. Assembly")
    g.text(f"Always drill 3 mm pilot holes first so the wood does not split. Use {d.screw} mm screws.")
    g.step("Lay the back panel flat (hanging holes at the top). Stand the two side panels on their long edges against it, "
        "flush with the outer edges of the back. Screw through the back into each side edge, 3 screws per side.")
    g.step(f"Slide the floor between the sides, {f(FLOOR_RECESS)} mm up from the bottom edges, so the walls overhang and water cannot "
        "wick in. Screw through the back (2 screws) and through each side (1 screw).")
    g.step("Fit the front panel the same way: 3 screws into each side edge and 2 into the floor."
        + ("" if d.gable else " The low side of the bevel faces out, in line with the slanted tops of the sides."))
    if d.gable:
        g.step(f"**Roof A (fixed):** lay it on one slope with its top edge exactly at the peak. It overhangs the eave "
            f"by about {f(eave_run)} mm and the front and back by {f(ROOF_OVERHANG)} mm. Screw it down into the sloped edges of the front and "
            "back panels (2 screws at each end).")
        g.step("**Roof B (lid):** lay it on the other slope so its inner end rests on the top end of roof A and covers the seam. "
            "Screw it into the sloped edges of the front and back (2 screws at each end). "
            "These are the 4 screws you remove to open the house.")
    else:
        g.step(f"**Roof (lid):** lay the board on top, flush at the sides and overhanging the front and back by {f(ROOF_OVERHANG)} mm. "
            "Screw it down into the top edges of the front and back panels (2 screws at each end). "
            "These are the 4 screws you remove to open the house. The back is higher than the front, "
            "so the roof tilts and the water runs off the front.")

    g.heading(2, "5. Mounting")
    g.bullet("Height of 2–4 m, on a tree trunk, wall or post.")
    g.bullet("Entrance facing north-east to south-east, away from the prevailing wind and the strong afternoon sun.")
    g.bullet("Tilt it slightly forward so the rain runs off the front.")
    g.bullet("Fix it with screws through the hanging holes in the back. Avoid wire around a growing tree.")
    g.bullet("Keep it out of reach of cats and away from feeders.")

    g.heading(2, "6. Maintenance")
    g.text("**When to clean:** once a year, after the breeding season (late autumn to the end of winter). "
        "Do not open the house from spring to summer while birds may be nesting.")
    g.text("**How to clean:**")
    g.step(f"Unscrew the 4 screws of {lid} and lift it off.")
    g.step("Remove the old nest and droppings, with gloves (and a mask if it is dusty).")
    g.step("Scrape the corners with a small brush or scraper. For more hygiene, wipe with hot water. Do not use chemicals or insecticide.")
    g.step(f"Let it dry completely, then screw {lid} back on.")
    g.step("Leave it empty, since tits sometimes use it as a winter shelter.")
    g.text("**Check each year:** loose or rusty screws, cracks or rot, blocked drain or vent holes, and the hanging screws.")
    return g


# --------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------
def parse_arguments(argv=None):
    ap = argparse.ArgumentParser(
        description="Generate a build guide in Markdown and HTML with SVG drawings for a tit nest box.")
    ap.add_argument("-w", "--width", type=float, default=180.0, help="board width in mm (default 180)")
    ap.add_argument("-l", "--length", type=float, default=1200.0, help="board length in mm (default 1200)")
    ap.add_argument("-t", "--thickness", type=float, default=20.0, help="board thickness in mm (default 20)")
    ap.add_argument("--height", type=float, default=240.0, help="wall height in mm (default 240)")
    ap.add_argument("--roof", choices=["gable", "flat"], default="gable", help="roof type (default gable, 45 degrees)")
    ap.add_argument("--entrance", type=float, default=28.0, help="entrance hole diameter in mm (default 28)")
    ap.add_argument("--kerf", type=float, default=3.0, help="saw blade width in mm (default 3)")
    ap.add_argument("--trim", type=float, default=10.0, help="mm cut off each board end first (default 10)")
    add_limit_option(ap)
    ap.add_argument("--name", type=design_name, default="birdhouse", help="design name, used for its folder and files (default birdhouse)")
    ap.add_argument("-o", "--out", default=".artifacts", help="output folder; files go to <folder>/birdhouse/<name>/ (default .artifacts)")
    a = ap.parse_args(argv)

    for label, v in (("width", a.width), ("length", a.length), ("thickness", a.thickness), ("height", a.height)):
        if v <= 0:
            ap.error(f"--{label} must be positive")
    check_limit(ap, a.limit)
    return a


def make_design(a) -> Design:
    """The birdhouse described by parsed arguments; raises ValueError when it cannot be built."""
    return Design(a.width, a.length, a.thickness, a.height, a.roof, a.kerf, a.trim, a.entrance)


def suggest_sizes(a):
    """Nearby sizes that need fewer length settings on the saw jig."""
    return suggest(make_design, a, ADJUSTABLE, a.limit)


def main(argv=None) -> int:
    a = parse_arguments(argv)
    try:
        d = make_design(a)
    except ValueError as e:
        print("Cannot build this design:\n" + str(e), file=sys.stderr)
        return 1

    guide = guide_content(d, a.name, suggest_sizes(a))
    files = {
        f"{a.name}-cut-plan.svg": sign_drawing(svg_cut_plan(d), MODEL),
        f"{a.name}-views.svg": sign_drawing(svg_views(d), MODEL),
        f"{a.name}-guide.md": to_markdown(guide),
        f"{a.name}-guide.html": to_page(guide, TITLE),
        EXPLANATION.name: EXPLANATION.read_text(encoding="utf-8"),     # the guide links to it
        a.name + SUFFIX: settings_file("birdhouse", VERSION, TITLE, a, design_settings(d, a.name, a.limit)),
    }
    try:
        write_files(design_folder(a.out, "birdhouse", a.name), files)
    except OSError as e:
        print(f"Cannot write to the output folder: {e.strerror or e}: {e.filename or a.out}", file=sys.stderr)
        return 1
    print(f"{len(d.boards)} board(s) of {f(d.W)} x {f(d.L)} mm needed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
