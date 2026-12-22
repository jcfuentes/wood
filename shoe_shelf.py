#!/usr/bin/env python3
"""
shoe_shelf.py - materials, cut list and assembly guide for a shoe shelf with
laminated 2x5 legs (long piece + glued blocks that form pockets for the rails).

Everything is built from ONE stock profile (default 2 x 5 cm).  The script
writes a markdown file with SVG diagrams:
  front / side / rear / top views, exploded 3D view with part IDs,
  leg detail, leg marking sheet, glue and clamping guide for the legs,
  assembly stages, cutting plan per board, parts list, screws, checks.

Usage examples
  python3 shoe_shelf.py                         # defaults: 100 x 32 cm, 3 levels
  python3 shoe_shelf.py -w 50 -n 4              # narrow 4-level shelf
  python3 shoe_shelf.py --height 80             # fix total height, clear height is derived
  python3 shoe_shelf.py --diagonal              # diagonal back brace instead of horizontal
  python3 shoe_shelf.py -o my_shelf --inline    # other folder, SVGs embedded in the markdown

Output (in the output folder, default shoe_shelf_guide): <name>-guide.md and the
<name>-NN-....svg drawings. Keep them together so the images show up.

All lengths are in centimetres.
"""

import argparse
import math
import os
import sys
from dataclasses import dataclass
from typing import Optional
from xml.sax.saxutils import escape

# ----------------------------------------------------------------------------
# small helpers
# ----------------------------------------------------------------------------
INK = "#2C2C2A"
MUTED = "#5F5E5A"
CORAL = "#D85A30"
KIND = {
    "leg": ("#FAEEDA", "#854F0B"),
    "rail": ("#EEEDFE", "#534AB7"),
    "slat": ("#E1F5EE", "#0F6E56"),
    "gray": ("#F1EFE8", "#5F5E5A"),
    "coral": ("#FAECE7", "#993C1D"),
    "white": ("#FFFFFF", "#5F5E5A"),
}
CODE_KIND = {"L": "leg", "BL": "leg", "BM": "leg", "R": "rail", "S": "slat", "K": "gray"}


def fmt(v, nd=1):
    s = f"{v:.{nd}f}"
    if "." in s:
        s = s.rstrip("0").rstrip(".")
    return s


def mix(hexcol, f):
    """f>0 mixes towards white, f<0 towards black."""
    h = hexcol.lstrip("#")
    r, g, b = [int(h[i:i + 2], 16) for i in (0, 2, 4)]
    if f >= 0:
        r, g, b = [round(c + (255 - c) * f) for c in (r, g, b)]
    else:
        r, g, b = [round(c * (1 + f)) for c in (r, g, b)]
    return f"#{r:02X}{g:02X}{b:02X}"


class Svg:
    n = 0

    def __init__(self, w, h, title, desc=""):
        Svg.n += 1
        self.uid = f"ah{Svg.n}"
        self.w = int(math.ceil(w))
        self.h = int(math.ceil(h))
        self.title = title
        self.desc = desc
        self.items = []

    def rect(self, x, y, w, h, kind="gray", sw=0.8, dash=None, fill=None, rx=0, stroke=None):
        fl, st = KIND[kind]
        if fill is not None:
            fl = fill
        if stroke is not None:
            st = stroke
        d = f' stroke-dasharray="{dash}"' if dash else ""
        self.items.append(
            f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" rx="{rx}" '
            f'fill="{fl}" stroke="{st}" stroke-width="{sw}"{d}/>')

    def poly(self, pts, kind="gray", sw=0.8, fill=None, stroke=None, dash=None):
        fl, st = KIND[kind]
        if fill is not None:
            fl = fill
        if stroke is not None:
            st = stroke
        p = " ".join(f"{x:.2f},{y:.2f}" for x, y in pts)
        d = f' stroke-dasharray="{dash}"' if dash else ""
        self.items.append(
            f'<polygon points="{p}" fill="{fl}" stroke="{st}" stroke-width="{sw}" '
            f'stroke-linejoin="round"{d}/>')

    def line(self, x1, y1, x2, y2, color=MUTED, sw=1.0, dash=None, arrow=False):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        m = f' marker-start="url(#{self.uid})" marker-end="url(#{self.uid})"' if arrow else ""
        self.items.append(
            f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" '
            f'stroke="{color}" stroke-width="{sw}"{d}{m}/>')

    def path(self, d, color=MUTED, sw=1.0, dash=None, fill="none", cap="butt"):
        dd = f' stroke-dasharray="{dash}"' if dash else ""
        self.items.append(
            f'<path d="{d}" fill="{fill}" stroke="{color}" stroke-width="{sw}" '
            f'stroke-linecap="{cap}" stroke-linejoin="round"{dd}/>')

    def circle(self, x, y, r, fill=INK, stroke="none", sw=1.0):
        self.items.append(
            f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{r}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')

    def text(self, x, y, s, size=12, anchor="start", weight="normal", fill=INK):
        self.items.append(
            f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" text-anchor="{anchor}" '
            f'font-weight="{weight}" fill="{fill}" dominant-baseline="central">{escape(str(s))}</text>')

    def dim_h(self, x1, x2, y, label, size=12, below=True):
        self.line(x1, y, x2, y, MUTED, 1, arrow=True)
        self.text((x1 + x2) / 2, y + (15 if below else -15), label, size, "middle", fill=MUTED)

    def dim_v(self, x, y1, y2, label, side=-1, size=12):
        self.line(x, y1, x, y2, MUTED, 1, arrow=True)
        if side < 0:
            self.text(x - 6, (y1 + y2) / 2, label, size, "end", fill=MUTED)
        else:
            self.text(x + 6, (y1 + y2) / 2, label, size, "start", fill=MUTED)

    def screw_h(self, x_head, y, x_tip, color=INK):
        self.line(x_head, y, x_tip, y, color, 1.3)
        sgn = -1 if x_tip > x_head else 1
        self.items.append(
            f'<rect x="{min(x_head, x_head + sgn * 1.6):.2f}" y="{y - 2.4:.2f}" width="1.6" '
            f'height="4.8" fill="{color}"/>')

    def screw_v(self, x, y_head, y_tip, color=INK, dash=None):
        self.line(x, y_head, x, y_tip, color, 1.1, dash=dash)

    def swatch(self, x, y, kind, label, size=12, dash=None, line=None):
        if line:
            self.line(x, y + 5, x + 12, y + 5, line, 2.2)
        else:
            self.rect(x, y, 12, 12, kind, 0.8, dash=dash, fill=("none" if dash else None))
        self.text(x + 20, y + 6, label, size)

    def render(self, header=True):
        hd = '<?xml version="1.0" encoding="UTF-8"?>\n' if header else ""
        out = [
            hd + f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" '
                 f'width="{self.w}" height="{self.h}" '
                 f'font-family="Helvetica, Arial, sans-serif" role="img" style="max-width:100%;height:auto">',
            f"<title>{escape(self.title)}</title>",
            f"<desc>{escape(self.desc)}</desc>",
            f'<defs><marker id="{self.uid}" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" '
            f'markerHeight="6" orient="auto-start-reverse"><path d="M2 1L8 5L2 9" fill="none" '
            f'stroke="{MUTED}" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>'
            f"</marker></defs>",
            f'<rect width="{self.w}" height="{self.h}" fill="#FFFFFF"/>',
        ]
        out += self.items
        out.append("</svg>")
        return "\n".join(out)


def block_screws(length, spacing=12.0, edge=2.5):
    """z offsets (from the lower end of a block) of the screws holding it."""
    n = max(2, math.ceil((length - 2 * edge) / spacing) + 1)
    return [edge + i * (length - 2 * edge) / (n - 1) for i in range(n)]


# ----------------------------------------------------------------------------
# model
# ----------------------------------------------------------------------------
@dataclass
class Params:
    width: float = 100.0       # outer width (left-right)
    depth: float = 32.0        # outer depth (front-back), without back brace
    levels: int = 3
    clear: float = 25.0        # clear height between levels
    height: Optional[float] = None   # if set, overrides 'clear'
    robot: float = 12.0        # floor to underside of the lowest rail
    robot_height: float = 10.0  # robot cleaner height (only drawn)
    t: float = 2.0             # stock thickness
    w: float = 5.0             # stock width
    slat_gap: float = 1.0      # minimum gap between slats
    max_span: float = 60.0     # max centre distance between rails
    stock: float = 240.0       # length of the boards you buy
    kerf: float = 0.3          # saw kerf
    fit: float = 0.1           # rails are cut this much shorter than the pocket
    load: float = 15.0         # kg per level for the sag check
    diagonal: bool = False
    no_brace: bool = False


class Shelf:
    def __init__(self, p: Params):
        self.p = p
        self.t, self.w = p.t, p.w
        self.W, self.D, self.n = p.width, p.depth, p.levels
        t, w, W, D, n = self.t, self.w, self.W, self.D, self.n
        self.warn = []
        if n < 1:
            raise ValueError("levels must be >= 1")
        if D < 4 * t + w:
            raise ValueError("depth too small: needs at least 4*t + w")
        if W < 3 * w:
            raise ValueError("width too small")
        self.struct = 2 * t

        robot = p.robot
        if p.height is not None:
            if n == 1:
                robot = p.height - self.struct
                pitch = 0.0
            else:
                pitch = (p.height - (robot + self.struct)) / (n - 1)
        else:
            pitch = p.clear + self.struct
        if n > 1 and pitch - self.struct < 5:
            raise ValueError("levels are too close together (clear height < 5 cm)")
        if robot < 1:
            raise ValueError("robot clearance too small")
        self.robot, self.pitch = robot, pitch
        self.clear = pitch - self.struct if n > 1 else float("nan")
        self.surf = [robot + self.struct + k * pitch for k in range(n)]
        self.H = self.surf[-1]
        self.pocket_lo = [s - 2 * t for s in self.surf]   # rail underside
        self.pocket_hi = [s - t for s in self.surf]       # rail top

        # blocks: (name, z0, z1)
        self.blocks = [("ledge", 0.0, self.pocket_lo[0])]
        for k in range(n - 1):
            self.blocks.append((f"between {k + 1}-{k + 2}", self.pocket_hi[k], self.pocket_lo[k + 1]))

        # centre legs
        self.m = max(0, math.ceil((W - w) / p.max_span) - 1)
        self.ncol = self.m + 2
        self.xs = [i * (W - w) / (self.m + 1) for i in range(self.ncol)]
        self.span = (W - w) / (self.m + 1)
        self.bay = self.span - w

        # slats
        zone = D - 4 * t
        self.zone = zone
        gap = p.slat_gap
        self.ns = max(1, int((zone + gap + 1e-9) // (w + gap)))
        self.gap = (zone - self.ns * w) / (self.ns - 1) if self.ns > 1 else 0.0
        self.slat_d = [2 * t + i * (w + self.gap) for i in range(self.ns)]
        self.rail_nom = D - 2 * t
        self.rail_len = self.rail_nom - p.fit

        # legs
        self.legs = []
        k = 1
        for row in "FB":
            for x in self.xs:
                self.legs.append({"id": f"L{k}", "x": x, "row": row})
                k += 1

        # brace
        self.brace = not p.no_brace
        self.diag = None
        if self.brace:
            if n >= 2:
                zc = (self.pocket_hi[n - 2] + self.pocket_lo[n - 1]) / 2
            else:
                zc = self.pocket_lo[0] / 2
            self.zc = zc
            blk = self.blocks[-1]
            if (blk[2] - blk[1]) < w + 2:
                self.warn.append("The block that carries the back brace is shorter than the brace + 2 cm; "
                                 "increase the clear height.")
            if p.diagonal:
                if n >= 3:
                    z_lo = (self.pocket_hi[0] + self.pocket_lo[1]) / 2
                    z_hi = zc
                    dz = z_hi - z_lo
                    L = math.hypot(W, dz)
                    th = math.atan2(dz, W)
                    self.diag = {"z_lo": z_lo, "z_hi": z_hi, "dz": dz, "L": L, "theta": th,
                                 "stock_len": L + w * math.tan(abs(th))}
                else:
                    self.warn.append("A diagonal brace needs at least 3 levels; using a horizontal brace.")
            self.brace_len = W if self.diag is None else self.diag["stock_len"]
        else:
            self.zc = None
            self.brace_len = 0.0

        if self.brace:
            self.anchor_z = min(self.brace_silhouette()[1] + 4.5, self.H - 6)
        else:
            self.anchor_z = self.H - 8
        self.check()

    # --- geometry helpers --------------------------------------------------
    def brace_zone(self, xc):
        if not self.brace:
            return None
        if self.diag is None:
            return (self.zc - self.w / 2, self.zc + self.w / 2)
        d = self.diag
        zc = d["z_lo"] + d["dz"] * xc / self.W
        half = self.w / (2 * math.cos(d["theta"]))
        return (zc - half, zc + half)

    def brace_silhouette(self):
        z0 = self.brace_zone(0)
        z1 = self.brace_zone(self.W)
        return (min(z0[0], z1[0]), max(z0[1], z1[1]))

    def leg_block_screws(self, row, xc):
        out = []
        for bi, (_, z0, z1) in enumerate(self.blocks):
            for off in block_screws(z1 - z0):
                z = z0 + off
                if row == "B":
                    zone = self.brace_zone(xc)
                    if zone and zone[0] - 0.8 < z < zone[1] + 0.8:
                        continue
                out.append((bi, z))
        return out

    def brace_screw_z(self, xc):
        zone = self.brace_zone(xc)
        zc = (zone[0] + zone[1]) / 2
        return [zc - self.w / 4, zc + self.w / 4]

    # --- parts -------------------------------------------------------------
    def pieces(self):
        P = []
        for lg in self.legs:
            P.append((lg["id"], "L", self.H))
        for lg in self.legs:
            P.append((f"{lg['id']}.0", "BL", self.robot))
            for j in range(1, self.n):
                P.append((f"{lg['id']}.{j}", "BM", self.pitch - self.t))
        for k in range(self.n):
            for c in range(self.ncol):
                P.append((f"R{k + 1}.{c + 1}", "R", self.rail_len))
        for k in range(self.n):
            for i in range(self.ns):
                P.append((f"S{k + 1}.{i + 1}", "S", self.W))
        if self.brace:
            P.append(("K", "K", self.brace_len))
        return P

    def cut_list(self):
        names = {"L": "Leg, long piece", "BL": "Ledge block (floor to lowest pocket)",
                 "BM": "Block between rails", "R": "Rail", "S": "Slat",
                 "K": "Diagonal back brace" if self.diag else "Back brace (on edge)"}
        rows = []
        for code in ("L", "BL", "BM", "R", "S", "K"):
            ps = [p for p in self.pieces() if p[1] == code]
            if not ps:
                continue
            ids = f"{ps[0][0]} ... {ps[-1][0]}" if len(ps) > 1 else ps[0][0]
            rows.append((code, names[code], ps[0][2], len(ps), ids))
        return rows

    def packing(self):
        pieces = self.pieces()
        mx = max(p[2] for p in pieces)
        if mx > self.p.stock + 1e-9:
            raise ValueError(f"longest piece ({fmt(mx)} cm) is longer than the stock board ({fmt(self.p.stock)} cm)")
        boards = []
        for pid, code, L in sorted(pieces, key=lambda q: -q[2]):
            for b in boards:
                used = sum(x[2] for x in b) + self.p.kerf * len(b)
                if used + L <= self.p.stock + 1e-9:
                    b.append((pid, code, L))
                    break
            else:
                boards.append([(pid, code, L)])
        return boards

    def screws(self):
        n, ncol = self.n, self.ncol
        blk = 0
        for lg in self.legs:
            xc = lg["x"] + self.w / 2
            blk += len(self.leg_block_screws(lg["row"], xc))
        slat = 2 * n * self.ns * ncol
        rail_end = 2 * n * ncol
        brace = 2 * ncol if self.brace else 0
        return {"4x35": blk + slat, "4x50": rail_end + brace,
                "block": blk, "slat": slat, "rail_end": rail_end, "brace": brace,
                "anchors": 2}

    def glue_area(self):
        a = 0.0
        for lg in self.legs:
            a += sum((z1 - z0) * self.w for _, z0, z1 in self.blocks)
        a += self.n * self.ncol * 2 * 2 * self.w * self.t
        return a

    def sag(self, span_cm):
        """mm deflection of one slat, simply supported, uniform load; second value includes creep x2."""
        E = 9000.0                      # N/mm2 softwood
        I = (self.w * 10) * (self.t * 10) ** 3 / 12.0
        W_slat = self.p.load * 9.81 / self.ns
        q = W_slat / (self.W * 10)
        L = span_cm * 10
        d = 5 * q * L ** 4 / (384 * E * I)
        return d, 2 * d, L / 300.0

    def check(self):
        p = self.p
        if self.n > 1 and self.clear < 15:
            self.warn.append(f"Clear height between levels is only {fmt(self.clear)} cm: low shoes only.")
        if self.bay < 35:
            self.warn.append(f"Gap between legs is {fmt(self.bay)} cm: a robot vacuum (about 33 cm) may not pass.")
        if self.robot < p.robot_height + 1:
            self.warn.append("Robot clearance is less than robot height + 1 cm.")
        if self.ns < 2:
            self.warn.append("Only one slat per level: increase the depth.")
        d, dcr, lim = self.sag(self.span)
        if dcr > lim:
            self.warn.append(f"Slat sag after creep ({fmt(dcr, 2)} mm) exceeds L/300 ({fmt(lim, 1)} mm): "
                             "lower the maximum span.")
        if self.H > 3.5 * self.D:
            self.warn.append("Shelf is tall for its depth: wall anchor is mandatory.")


# ----------------------------------------------------------------------------
# diagrams
# ----------------------------------------------------------------------------
def legend(svg, x, y, items, dy=20):
    for i, it in enumerate(items):
        yy = y + i * dy
        if it[0] == "line":
            svg.swatch(x, yy, None, it[2], line=it[1])
        elif it[0] == "dash":
            svg.swatch(x, yy, "white", it[1], dash="3 2")
        else:
            svg.swatch(x, yy, it[0], it[1])


def side_view(sh):
    D, H, t, w, n = sh.D, sh.H, sh.t, sh.w, sh.n
    s = min(4.0, 330.0 / H)
    ox, oy = 165, 60
    X = lambda d: ox + d * s
    Y = lambda z: oy + (H - z) * s
    wall_d = D + t + 1.5
    svg = Svg(X(wall_d) + 170, Y(0) + 80, "Side view",
              "Side view of the shelf: legs with blocks, rails in the pockets, slats, back brace, wall anchor "
              "and screw positions.")
    svg.text(X(D / 2), 26, "Side view", 15, "middle", "bold")
    svg.line(30, Y(0), X(wall_d) + 20, Y(0), MUTED, 1)
    for k in range(n):
        svg.rect(X(t), Y(sh.pocket_hi[k]), (D - 2 * t) * s, t * s, "rail", 0.6)
    for k in range(n):
        for i in range(sh.ns):
            svg.rect(X(sh.slat_d[i]), Y(sh.surf[k]), w * s, t * s, "slat", 0.6)
    svg.rect(X(0), Y(H), t * s, H * s, "leg", 0.6)
    svg.rect(X(D - t), Y(H), t * s, H * s, "leg", 0.6)
    for _, z0, z1 in sh.blocks:
        svg.rect(X(t), Y(z1), t * s, (z1 - z0) * s, "leg", 0.6)
        svg.rect(X(D - 2 * t), Y(z1), t * s, (z1 - z0) * s, "leg", 0.6)
    # rear weight
    ww = min(10.0, D - 4 * t - 2)
    svg.rect(X(D - 2 * t - ww), Y(sh.surf[0] + 8), ww * s, 8 * s, "gray", 0.6)
    svg.text(X(D - 2 * t - ww / 2), Y(sh.surf[0] + 8) - 9, "rear weight", 11, "middle", fill=MUTED)
    # brace
    if sh.brace:
        lo, hi = sh.brace_silhouette()
        svg.rect(X(D), Y(hi), t * s, (hi - lo) * s, "gray", 0.6)
        svg.text(X(wall_d) + 10, Y((lo + hi) / 2), "diagonal brace" if sh.diag else "back brace", 12)
    # wall + anchor
    svg.line(X(wall_d), 44, X(wall_d), Y(0), MUTED, 2)
    za = sh.anchor_z
    svg.rect(X(D + (t if sh.brace else 0)), Y(za + 0.75), (wall_d - D - (t if sh.brace else 0)) * s, 1.5 * s,
             "gray", 0.6)
    svg.text(X(wall_d) + 10, Y(za), "wall anchor", 12)
    svg.text(X(wall_d) + 10, Y(H * 0.35), "wall", 12, fill=MUTED)
    # screws
    xc_f = sh.xs[0] + w / 2
    for bi, z in sh.leg_block_screws("F", xc_f):
        svg.screw_h(X(0), Y(z), X(3.5))
    for bi, z in sh.leg_block_screws("B", xc_f):
        svg.screw_h(X(D), Y(z), X(D - 3.5))
    for k in range(n):
        z = (sh.pocket_lo[k] + sh.pocket_hi[k]) / 2
        svg.screw_h(X(0), Y(z), X(5), CORAL)
        svg.screw_h(X(D), Y(z), X(D - 5), CORAL)
    if sh.brace:
        for z in sh.brace_screw_z(xc_f):
            svg.screw_h(X(D + t), Y(z), X(D + t - 5), CORAL)
    for k in range(n):
        for i in range(sh.ns):
            xx = X(sh.slat_d[i] + w / 2)
            svg.screw_v(xx, Y(sh.surf[k]), Y(sh.surf[k] - 3.5), INK, "2 1.5")
    # dimensions
    svg.dim_h(X(0), X(D), Y(0) + 26, f"depth {fmt(D)} cm")
    svg.dim_v(ox - 100, Y(H), Y(0), f"{fmt(H)} cm", -1)
    svg.dim_v(ox - 62, Y(sh.robot), Y(0), f"{fmt(sh.robot)} cm", 1)
    for k in range(n):
        svg.text(X(0) - 8, Y(sh.surf[k]), fmt(sh.surf[k]), 11, "end", fill=MUTED)
    return svg


def front_view(sh):
    W, H, t, w, n = sh.W, sh.H, sh.t, sh.w, sh.n
    s = min(3.6, 330.0 / H, 560.0 / W)
    ox, oy = 100, 70
    X = lambda x: ox + x * s
    Y = lambda z: oy + (H - z) * s
    svg = Svg(X(W) + 60, Y(0) + 90, "Front view",
              "Front view: front legs with part IDs, slat edges at every level, level heights and the robot vacuum.")
    svg.text(X(W / 2), 26, "Front view", 15, "middle", "bold")
    svg.line(40, Y(0), X(W) + 30, Y(0), MUTED, 1)
    for k in range(n):
        svg.rect(X(0), Y(sh.surf[k]), W * s, t * s, "slat", 0.6)
    for lg in [l for l in sh.legs if l["row"] == "F"]:
        svg.rect(X(lg["x"]), Y(H), w * s, H * s, "leg", 0.6)
        svg.text(X(lg["x"] + w / 2), Y(H) - 12, lg["id"], 12, "middle", "bold")
        xc = lg["x"] + w / 2
        sign = 1
        for bi, z in sh.leg_block_screws("F", xc):
            svg.circle(X(xc) + sign * 1.0 * s, Y(z), 2.0, INK)
            sign = -sign
        for k in range(n):
            svg.circle(X(xc), Y((sh.pocket_lo[k] + sh.pocket_hi[k]) / 2), 2.0, CORAL)
    # robot
    rw = min(33.0, sh.bay - 2)
    cx = sh.xs[0] + w + sh.bay / 2
    svg.rect(X(cx - rw / 2), Y(sh.p.robot_height), rw * s, sh.p.robot_height * s, "gray", 1,
             dash="4 3", fill="none", rx=6)
    svg.text(X(cx), Y(sh.p.robot_height / 2), "robot", 11, "middle", fill=MUTED)
    for k in range(n):
        svg.text(X(0) - 14, Y(sh.surf[k]) + t * s / 2, fmt(sh.surf[k]), 12, "end", fill=MUTED)
        svg.line(X(0) - 10, Y(sh.surf[k]) + t * s / 2, X(0), Y(sh.surf[k]) + t * s / 2, MUTED, 0.6)
    svg.dim_h(X(0), X(W), Y(0) + 26, f"width {fmt(W)} cm")
    if sh.m > 0:
        svg.dim_h(X(sh.xs[0] + w / 2), X(sh.xs[1] + w / 2), Y(0) + 52, f"rail span {fmt(sh.span)} cm")
    return svg


def rear_view(sh):
    W, H, t, w, n = sh.W, sh.H, sh.t, sh.w, sh.n
    s = min(3.6, 330.0 / H, 560.0 / W)
    ox, oy = 100, 70
    Xm = lambda x: ox + (W - x) * s          # mirrored: we look at the back of the shelf
    Y = lambda z: oy + (H - z) * s
    svg = Svg(ox + W * s + 120, Y(0) + 110, "Rear view",
              "Rear view, mirrored left to right: back legs, back brace with screws, wall anchors and block screws.")
    svg.text(Xm(W / 2), 26, "Rear view (looking at the back, the shelf stands against the wall)", 15, "middle", "bold")
    svg.line(40, Y(0), Xm(0) + 30, Y(0), MUTED, 1)
    backs = [l for l in sh.legs if l["row"] == "B"]
    for lg in backs:
        svg.rect(Xm(lg["x"] + w), Y(H), w * s, H * s, "leg", 0.6)
        svg.text(Xm(lg["x"] + w / 2), Y(H) - 12, lg["id"], 12, "middle", "bold")
        xc = lg["x"] + w / 2
        sign = 1
        for bi, z in sh.leg_block_screws("B", xc):
            svg.circle(Xm(xc) + sign * 1.0 * s, Y(z), 2.0, INK)
            sign = -sign
        for k in range(n):
            svg.circle(Xm(xc), Y((sh.pocket_lo[k] + sh.pocket_hi[k]) / 2), 2.0, CORAL)
    if sh.brace:
        if sh.diag is None:
            z0, z1 = sh.brace_zone(0)
            svg.rect(Xm(W), Y(z1), W * s, (z1 - z0) * s, "gray", 0.8)
        else:
            a0 = sh.brace_zone(0)
            a1 = sh.brace_zone(W)
            svg.poly([(Xm(0), Y(a0[1])), (Xm(W), Y(a1[1])), (Xm(W), Y(a1[0])), (Xm(0), Y(a0[0]))], "gray")
        for lg in backs:
            xc = lg["x"] + w / 2
            for z in sh.brace_screw_z(xc):
                svg.circle(Xm(xc), Y(z), 2.2, CORAL)
        lo, hi = sh.brace_silhouette()
        svg.text(Xm(0) + 14, Y((lo + hi) / 2), "diagonal brace" if sh.diag else "back brace", 12)
    za = sh.anchor_z
    for xc in (sh.xs[0] + w / 2, sh.xs[-1] + w / 2):
        svg.circle(Xm(xc), Y(za), 6, "#F1EFE8", MUTED, 1)
        svg.line(Xm(xc) - 4, Y(za), Xm(xc) + 4, Y(za), MUTED, 1)
        svg.line(Xm(xc), Y(za) - 4, Xm(xc), Y(za) + 4, MUTED, 1)
    svg.text(Xm(0) + 14, Y(za), "wall anchors", 12)
    for k in range(n):
        svg.text(Xm(W) - 14, Y(sh.surf[k]), fmt(sh.surf[k]), 12, "end", fill=MUTED)
    svg.dim_h(Xm(W), Xm(0), Y(0) + 26, f"width {fmt(W)} cm")
    legend(svg, Xm(W), Y(0) + 50, [("line", INK, "screw 4x35 on the outside of the leg (not where the brace sits)"),
                                    ("line", CORAL, "screw 4x50 (rail ends, brace)")], 18)
    return svg


def top_view(sh):
    W, D, t, w, n = sh.W, sh.D, sh.t, sh.w, sh.n
    s = min(5.5, 540.0 / W)
    ox, oy = 70, 80
    X = lambda x: ox + x * s
    Y = lambda d: oy + (D + t - d) * s
    svg = Svg(X(W) + 110, Y(0) + 200, "Top view",
              "Top view of one level. Left part without slats shows the rails and the legs, right part shows the "
              "slats and the edge strips at front and back.")
    svg.text(X(W / 2), 26, "Top view of one level, left part without slats", 15, "middle", "bold")
    svg.line(X(0) - 15, Y(D + t) - 24, X(W) + 15, Y(D + t) - 24, MUTED, 2)
    svg.text(X(W) + 22, Y(D + t) - 24, "wall", 12, fill=MUTED)
    if sh.brace:
        svg.rect(X(0), Y(D + t), W * s, t * s, "gray", 0.6)
    for x in sh.xs:
        svg.rect(X(x), Y(D - t), w * s, (D - 2 * t) * s, "rail", 0.6)
    for lg in sh.legs:
        if lg["row"] == "F":
            svg.rect(X(lg["x"]), Y(t), w * s, t * s, "leg", 0.6)
            svg.text(X(lg["x"] + w / 2), Y(0) + 14, lg["id"], 12, "middle", "bold")
        else:
            svg.rect(X(lg["x"]), Y(D), w * s, t * s, "leg", 0.6)
            svg.text(X(lg["x"] + w / 2), Y(D + t) - 12, lg["id"], 12, "middle", "bold")
    xcut = X(sh.xs[1] + w + 0.5 * sh.bay) if sh.m == 0 else X(sh.xs[sh.m] + w + 4)
    xcut = max(xcut, X(sh.xs[0] + w + 3))
    for d in sh.slat_d:
        svg.rect(xcut, Y(d + w), X(W) - xcut, w * s, "slat", 0.6)
    svg.line(xcut, Y(D - t) - 3, xcut, Y(t) + 3, INK, 1, dash="4 3")
    svg.rect(xcut + 4, Y(2 * t), X(W) - xcut - 8 - w * s, 2 * t * s - 4, "white", 0.6, dash="3 3", fill="none")
    svg.text((xcut + X(W) - w * s) / 2, Y(t), "edge strip: no slats", 11, "middle", fill=MUTED)
    svg.rect(xcut + 4, Y(D) + 2, X(W) - xcut - 8 - w * s, 2 * t * s - 4, "white", 0.6, dash="3 3", fill="none")
    svg.text((xcut + X(W) - w * s) / 2, Y(D - t), "edge strip: no slats", 11, "middle", fill=MUTED)
    svg.text(24, Y(0) - 8, "front", 12, "middle", fill=MUTED)
    svg.text(24, Y(D) + 8, "back", 12, "middle", fill=MUTED)
    svg.dim_h(X(0), X(W), Y(0) + 34, f"width {fmt(W)} cm")
    svg.dim_v(X(W) + 12, Y(D), Y(0), f"{fmt(D)} cm", 1)
    ly = Y(0) + 62
    legend(svg, 70, ly, [
        ("leg", "leg: long piece + glued blocks (here only the long piece shows), IDs L1..L" + str(len(sh.legs))),
        ("rail", f"rail: 2x5 flat in the pockets, front to back, {sh.ncol} per level, IDs R<level>.<column>"),
        ("slat", f"slat: 2x5 flat on the rails, left to right, {sh.ns} per level, IDs S<level>.<number>"),
        ("gray", "back brace K: 2x5 on edge, screwed to the outside of the back legs"),
        ("dash", f"edge strip: the {fmt(2 * t)} cm at front and back that stays free of slats"),
    ])
    return svg


# ---- isometric exploded view -------------------------------------------------
def iso_view(sh):
    W, D, H, t, w, n = sh.W, sh.D, sh.H, sh.t, sh.w, sh.n
    c = math.cos(math.radians(30))
    ez_s = 0.45 * sh.pitch if n > 1 else 12.0
    ez_r = 0.2 * sh.pitch if n > 1 else 5.0
    ey_k = 12.0

    def P(x, y, z):
        return ((x + y - D) * c, (x + D - y) / 2.0 - z)

    boxes = []

    def box(x0, x1, y0, y1, z0, z1, kind):
        boxes.append((x0, x1, y0, y1, z0, z1, kind))

    for lg in sh.legs:
        y0 = 0 if lg["row"] == "F" else D - t
        box(lg["x"], lg["x"] + w, y0, y0 + t, 0, sh.H, "leg")
        by0 = t if lg["row"] == "F" else D - 2 * t
        for _, z0, z1 in sh.blocks:
            box(lg["x"], lg["x"] + w, by0, by0 + t, z0, z1, "leg")
    for k in range(n):
        for x in sh.xs:
            box(x, x + w, t, D - t, sh.pocket_lo[k] + ez_r, sh.pocket_hi[k] + ez_r, "rail")
    for k in range(n):
        for d in sh.slat_d:
            box(0, W, d, d + w, sh.surf[k] - t + ez_s, sh.surf[k] + ez_s, "slat")
    diag_poly = None
    if sh.brace:
        if sh.diag is None:
            z0, z1 = sh.brace_zone(0)
            box(0, W, D + ey_k, D + ey_k + t, z0, z1, "gray")
        else:
            diag_poly = (sh.brace_zone(0), sh.brace_zone(W))

    # bounds
    pts = []
    for x0, x1, y0, y1, z0, z1, _ in boxes:
        for x in (x0, x1):
            for y in (y0, y1):
                for z in (z0, z1):
                    pts.append(P(x, y, z))
    if diag_poly:
        for x in (0, W):
            for y in (D + ey_k, D + ey_k + t):
                for z in (min(diag_poly[0][0], diag_poly[1][0]), max(diag_poly[0][1], diag_poly[1][1])):
                    pts.append(P(x, y, z))
    minx = min(p[0] for p in pts)
    maxx = max(p[0] for p in pts)
    miny = min(p[1] for p in pts)
    maxy = max(p[1] for p in pts)
    sc = min(520.0 / (maxx - minx), 560.0 / (maxy - miny))
    padl, padt = 30, 56
    right_col = 220
    cw = padl + (maxx - minx) * sc + right_col
    ch = padt + (maxy - miny) * sc + 30
    svg = Svg(cw, ch, "Exploded view with part IDs",
              "Exploded isometric view: legs stay assembled, rails lifted above their pockets, slats lifted above "
              "the rails, back brace pulled backwards. Part IDs match the cut list.")
    svg.text(padl + (maxx - minx) * sc / 2, 26, "Exploded view with part IDs", 15, "middle", "bold")

    def T(x, y, z):
        px, py = P(x, y, z)
        return (padl + (px - minx) * sc, padt + (py - miny) * sc)

    # the diagonal brace is behind everything: draw it first
    if diag_poly:
        a0, a1 = diag_poly
        y0, y1 = D + ey_k, D + ey_k + t
        front = [T(0, y0, a0[0]), T(W, y0, a1[0]), T(W, y0, a1[1]), T(0, y0, a0[1])]
        right = [T(W, y0, a1[0]), T(W, y1, a1[0]), T(W, y1, a1[1]), T(W, y0, a1[1])]
        svg.poly(right, "gray", 0.5, fill=mix(KIND["gray"][0], -0.12))
        svg.poly(front, "gray", 0.5)

    order = sorted(boxes, key=lambda b: (b[0] + b[1]) / 2 - (b[2] + b[3]) / 2 + (b[4] + b[5]) / 2)
    for x0, x1, y0, y1, z0, z1, kind in order:
        base, edge = KIND[kind]
        top = [T(x0, y0, z1), T(x1, y0, z1), T(x1, y1, z1), T(x0, y1, z1)]
        front = [T(x0, y0, z0), T(x1, y0, z0), T(x1, y0, z1), T(x0, y0, z1)]
        right = [T(x1, y0, z0), T(x1, y1, z0), T(x1, y1, z1), T(x1, y0, z1)]
        svg.poly(right, kind, 0.5, fill=mix(base, -0.12), stroke=edge)
        svg.poly(front, kind, 0.5, fill=base, stroke=edge)
        svg.poly(top, kind, 0.5, fill=mix(base, 0.45), stroke=edge)

    # dashed guides
    for k in range(n):
        for xi in (sh.xs[0], sh.xs[-1]):
            xx = xi + w / 2
            a = T(xx, D / 2, sh.pocket_lo[k] + ez_r)
            b = T(xx, D / 2, sh.pocket_lo[k])
            svg.line(a[0], a[1], b[0], b[1], MUTED, 0.8, dash="3 3")
            a = T(xx, D / 2, sh.surf[k] - t + ez_s)
            b = T(xx, D / 2, sh.surf[k] - t)
            svg.line(a[0], a[1], b[0], b[1], MUTED, 0.8, dash="3 3")
    if sh.brace:
        xg = w / 2 if sh.diag is None else W - w / 2
        zg = sh.zc if sh.diag is None else sum(sh.brace_zone(xg)) / 2
        a, b = T(xg, D + ey_k, zg), T(xg, D, zg)
        svg.line(a[0], a[1], b[0], b[1], MUTED, 0.8, dash="3 3")

    # labels in a right column
    labels = []
    xr = sh.xs[-1] + w
    labels.append((f"L1 ... L{len(sh.legs)}  legs", T(xr, t / 2, sh.H * 0.55)))
    blk_mid = (sh.blocks[-1][1] + sh.blocks[-1][2]) / 2
    labels.append(("BL ledge / BM middle blocks", T(xr, 1.5 * t, blk_mid)))
    for k in range(n):
        labels.append((f"R{k + 1}.1 ... R{k + 1}.{sh.ncol}  rails",
                       T(xr, D / 2, (sh.pocket_lo[k] + sh.pocket_hi[k]) / 2 + ez_r)))
        labels.append((f"S{k + 1}.1 ... S{k + 1}.{sh.ns}  slats",
                       T(W, sh.slat_d[0] + w / 2, sh.surf[k] - t / 2 + ez_s)))
    if sh.brace:
        lo, hi = sh.brace_silhouette()
        zz = (lo + hi) / 2 if sh.diag is None else sum(sh.brace_zone(W)) / 2
        labels.append(("K  diagonal brace" if sh.diag else "K  back brace",
                       T(W, D + ey_k + t / 2, zz)))
    labels.sort(key=lambda q: q[1][1])
    xl = padl + (maxx - minx) * sc + 26
    last = 0
    for text, (ax, ay) in labels:
        ly = max(ay, last + 19)
        last = ly
        svg.line(ax, ay, xl - 4, ly, MUTED, 0.7)
        svg.circle(ax, ay, 2, INK)
        svg.text(xl, ly, text, 12)
    return svg


# ---- leg detail ---------------------------------------------------------------
def leg_detail(sh):
    H, t, w, n = sh.H, sh.t, sh.w, sh.n
    s = min(3.2, 250.0 / H)
    oy = 70
    Y = lambda z: oy + (H - z) * s
    svg = Svg(680, Y(0) + 70, "Leg, exploded, and screw sections",
              "One leg pulled apart: the long piece, the blocks and the rail-offcut spacers, plus two sections "
              "showing the 4x35 block screw and the 4x50 rail end screw.")
    svg.text(170, 26, "Leg, exploded", 15, "middle", "bold")
    svg.text(545, 26, "Screw sections", 15, "middle", "bold")
    lx, bx = 120, 190
    bw = w * s * 0.5 + 8
    svg.text(lx + bw / 2, 50, "long piece", 12, "middle")
    svg.text(bx + bw / 2, 50, "blocks", 12, "middle")
    svg.line(100, Y(0), 235, Y(0), MUTED, 1)
    svg.rect(lx, Y(H), bw, H * s, "leg", 0.6)
    for name, z0, z1 in sh.blocks:
        svg.rect(bx, Y(z1), bw, (z1 - z0) * s, "leg", 0.6)
    for k in range(n):
        svg.rect(bx, Y(sh.pocket_hi[k]), bw, t * s, "rail", 0.6)
    ys = []
    for name, z0, z1 in sh.blocks:
        for z in (z0, z1):
            ys.append(Y(z))
    for yy in sorted(set(round(v, 1) for v in ys)):
        svg.line(lx + bw, yy, bx, yy, MUTED, 0.5, dash="3 3")
    svg.dim_v(106, Y(H), Y(0), f"{fmt(H)} cm", -1)
    for name, z0, z1 in sh.blocks:
        svg.dim_v(bx + bw + 16, Y(z1), Y(z0), f"{fmt(z1 - z0)} cm", 1)
    yp = Y((sh.pocket_lo[min(1, n - 1)] + sh.pocket_hi[min(1, n - 1)]) / 2)
    svg.line(bx + bw, yp, bx + bw + 100, yp, MUTED, 0.7)
    svg.text(bx + bw + 104, yp, f"pocket, {fmt(t)} cm", 12)
    # sections
    sx = 430
    k9 = 9.0
    svg.text(sx, 98, "A: through a block", 12)
    svg.rect(sx, 112, w * k9, t * k9, "leg", 0.6)
    svg.rect(sx, 112 + t * k9, w * k9, t * k9, "leg", 0.6)
    svg.text(sx + w * k9 + 10, 112 + t * k9 / 2, "block", 12)
    svg.text(sx + w * k9 + 10, 112 + 1.5 * t * k9, "long piece (outside)", 12)
    xs_ = sx + w * k9 / 2
    svg.path(f"M{xs_} {112 + 2 * t * k9 + 3}V{112 + 2 * t * k9 - 3.5 * k9}", INK, 1.5)
    svg.path(f"M{xs_ - 3} {112 + 2 * t * k9 + 2}H{xs_ + 3}", INK, 3)
    svg.text(sx + w * k9 + 10, 112 + 2 * t * k9 + 18, "4x35, tip stays in block", 12)
    by = 200
    svg.text(sx, by - 16, "B: through a pocket", 12)
    rail_h = 70
    svg.rect(sx, by, w * k9, rail_h, "rail", 0.6)
    svg.rect(sx, by + rail_h, w * k9, t * k9, "leg", 0.6)
    svg.text(sx + w * k9 + 10, by + 14, f"rail, {fmt(sh.rail_nom)} cm", 12)
    svg.text(sx + w * k9 + 10, by + rail_h + t * k9 / 2, "long piece (outside)", 12)
    svg.path(f"M{xs_} {by + rail_h + t * k9 + 3}V{by + rail_h + t * k9 - 5.0 * k9}", CORAL, 1.5)
    svg.path(f"M{xs_ - 3} {by + rail_h + t * k9 + 2}H{xs_ + 3}", CORAL, 3)
    svg.text(sx + w * k9 + 10, by + rail_h + t * k9 + 18, "4x50 into the end grain", 12)
    legend(svg, 60, Y(0) + 28, [("rail", "purple slivers: spacers = rail offcut, removed after clamping")])
    return svg


# ---- leg marking sheet --------------------------------------------------------
def leg_marking(sh):
    H, t, w, n = sh.H, sh.t, sh.w, sh.n
    s = min(3.2, 420.0 / H)
    oy = 70
    Y = lambda z: oy + (H - z) * s
    svg = Svg(680, Y(0) + 80, "Leg marking sheet",
              "Heights from the floor of every pocket, block and screw on one leg. Horizontal scale is exaggerated.")
    svg.text(340, 26, "Leg marking sheet (heights from the floor end, in cm)", 15, "middle", "bold")
    lx, lw = 300, 44
    svg.rect(lx, Y(H), lw, H * s, "leg", 0.8)
    for name, z0, z1 in sh.blocks:
        svg.rect(lx + lw + 10, Y(z1), 16, (z1 - z0) * s, "leg", 0.6)
    for k in range(n):
        svg.rect(lx + lw + 10, Y(sh.pocket_hi[k]), 16, t * s, "rail", 0.6)
        svg.line(lx - 70, Y(sh.pocket_lo[k]), lx + lw + 40, Y(sh.pocket_lo[k]), MUTED, 0.5, dash="3 3")
        svg.line(lx - 70, Y(sh.pocket_hi[k]), lx + lw + 40, Y(sh.pocket_hi[k]), MUTED, 0.5, dash="3 3")
        svg.text(lx - 76, Y(sh.pocket_lo[k]) + 7, fmt(sh.pocket_lo[k]), 11, "end", fill=MUTED)
        svg.text(lx - 76, Y(sh.pocket_hi[k]) - 7, fmt(sh.pocket_hi[k]), 11, "end", fill=MUTED)
        svg.text(lx + lw + 44, Y((sh.pocket_lo[k] + sh.pocket_hi[k]) / 2),
                 f"pocket {k + 1}: {fmt(sh.pocket_lo[k])} to {fmt(sh.pocket_hi[k])}", 12)
        svg.circle(lx + lw / 2, Y((sh.pocket_lo[k] + sh.pocket_hi[k]) / 2), 2.6, CORAL)
    svg.line(lx - 70, Y(0), lx + lw + 40, Y(0), MUTED, 1)
    svg.line(lx - 70, Y(H), lx + lw + 40, Y(H), MUTED, 0.5, dash="3 3")
    svg.text(lx - 76, Y(0), "0", 11, "end", fill=MUTED)
    for bi, (name, z0, z1) in enumerate(sh.blocks):
        svg.text(lx + lw + 44, Y((z0 + z1) / 2), f"block {name}: {fmt(z1 - z0)} cm", 12)
        sign = 1
        for off in block_screws(z1 - z0):
            z = z0 + off
            svg.circle(lx + lw / 2 + sign * 9, Y(z), 2.6, INK)
            sign = -sign
    svg.text(lx + lw / 2, Y(H) - 14, f"top end, z {fmt(H)}", 11, "middle", fill=MUTED)
    svg.text(lx + lw / 2, Y(0) + 14, "floor end", 11, "middle", fill=MUTED)
    legend(svg, 60, Y(0) + 34, [("line", INK, "block screw 4x35 (zig-zag, drill from the outside)"),
                                 ("line", CORAL, "rail end screw 4x50 at pocket centre")])
    return svg


# ---- glue and clamping guide ----------------------------------------------------
def glue_guide(sh):
    H, t, w, n = sh.H, sh.t, sh.w, sh.n
    s = min(7.0, 500.0 / H)
    ox = 50
    X = lambda z: ox + z * s
    lh = w * s
    svg = Svg(680, 470, "Glue-up of one leg in four steps",
              "Top-down view of a leg lying flat on the bench: dry fit, glue, assemble with spacers, clamp and screw.")
    svg.text(340, 24, "Glue-up of one leg, seen from above (glue face up)", 15, "middle", "bold")
    zones = [(z0, z1) for _, z0, z1 in sh.blocks]
    pockets = [(sh.pocket_lo[k], sh.pocket_hi[k]) for k in range(n)]
    y = 56
    # 1 dry fit
    svg.text(ox, y, "1  Dry fit: lay out the parts, spacers between the blocks", 12, "start", "bold")
    ya = y + 18
    yb = ya + lh + 34
    for z0, z1 in zones:
        svg.rect(X(z0), ya, (z1 - z0) * s, lh, "leg", 0.6)
        svg.line(X(z0), ya + lh, X(z0), yb, MUTED, 0.5, dash="3 3")
        svg.line(X(z1), ya + lh, X(z1), yb, MUTED, 0.5, dash="3 3")
    for z0, z1 in pockets:
        svg.rect(X(z0), ya, (z1 - z0) * s, lh, "rail", 0.6)
    svg.rect(X(0), yb, H * s, lh, "leg", 0.6, fill="#FFFFFF")
    svg.text(X(H) + 6, yb + lh / 2, "long piece", 11, fill=MUTED)
    y = yb + lh + 26
    # 2 glue
    svg.text(ox, y, "2  Glue: thin zig-zag bead on the block zones only, spread to the edges", 12, "start", "bold")
    ya = y + 18
    svg.rect(X(0), ya, H * s, lh, "leg", 0.6, fill="#FFFFFF")
    for z0, z1 in zones:
        d = f"M{X(z0) + 2:.1f} {ya + 4:.1f}"
        x = X(z0) + 2
        up = False
        while x < X(z1) - 2:
            x += 7
            d += f"L{min(x, X(z1) - 2):.1f} {ya + (4 if up else lh - 4):.1f}"
            up = not up
        svg.path(d, CORAL, 1.6)
    for z0, z1 in pockets:
        svg.line(X(z0), ya, X(z0), ya + lh, MUTED, 0.5, dash="2 2")
        svg.line(X(z1), ya, X(z1), ya + lh, MUTED, 0.5, dash="2 2")
    svg.text(X(H) + 6, ya + lh / 2, "no glue in pockets", 11, fill=MUTED)
    y = ya + lh + 26
    # 3 assemble
    svg.text(ox, y, "3  Assemble: blocks tight against the spacers, flush with both edges", 12, "start", "bold")
    ya = y + 18
    svg.rect(X(0), ya, H * s, lh, "leg", 0.6, fill="#FFFFFF")
    for z0, z1 in zones:
        svg.rect(X(z0), ya + 1.5, (z1 - z0) * s, lh - 3, "leg", 0.6)
    for z0, z1 in pockets:
        svg.rect(X(z0), ya + 1.5, (z1 - z0) * s, lh - 3, "rail", 0.6)
    svg.text(X(H) + 6, ya + lh / 2, "spacer: rail offcut", 11, fill=MUTED)
    y = ya + lh + 26
    # 4 clamp and screw
    svg.text(ox, y, "4  Clamp at both ends of every block, then drive the screws (zig-zag)", 12, "start", "bold")
    ya = y + 22
    svg.rect(X(0), ya, H * s, lh, "leg", 0.6, fill="#FFFFFF")
    for z0, z1 in zones:
        svg.rect(X(z0), ya + 1.5, (z1 - z0) * s, lh - 3, "leg", 0.6)
    for z0, z1 in pockets:
        svg.rect(X(z0), ya + 1.5, (z1 - z0) * s, lh - 3, "rail", 0.6)
    bench_y = ya + lh - 3 * s
    svg.line(X(0) - 15, bench_y, X(H) + 15, bench_y, MUTED, 1, dash="6 3")
    svg.text(X(H) + 6, bench_y - 10, "bench edge", 11, fill=MUTED)
    for z0, z1 in zones:
        for zz in (z0 + 2.5, z1 - 2.5):
            svg.rect(X(zz) - 5, bench_y + 2, 10, ya + lh + 8 - bench_y - 2, "gray", 0.8, fill="#B4B2A9")
            svg.line(X(zz), ya + lh + 8, X(zz), ya + lh + 14, MUTED, 2)
        sign = 1
        for off in block_screws(z1 - z0):
            svg.circle(X(z0 + off), ya + lh / 2 + sign * 4, 2.4, INK)
            sign = -sign
    svg.text(X(H) + 6, ya + lh + 10, "clamp", 11, fill=MUTED)
    return svg


def clamp_end_view(sh):
    t, w = sh.t, sh.w
    k = 10.0
    svg = Svg(560, 250, "Clamping on the bench edge",
              "End view: the leg lies along the bench edge with its width overhanging by 3 cm; a G or F clamp grips "
              "the long piece and the block on the overhang.")
    svg.text(280, 24, "End view: clamp on the bench edge", 15, "middle", "bold")
    ex = 200
    svg.rect(40, 110, ex - 40, 36, "gray", 0.8)
    svg.text(120, 128, "bench", 12, "middle", fill=MUTED)
    lx0 = ex - (w - 3) * k
    svg.rect(lx0, 110 - t * k, w * k, t * k, "leg", 0.8)
    svg.rect(lx0, 110 - 2 * t * k, w * k, t * k, "leg", 0.8)
    svg.line(lx0, 110 - t * k, lx0 + w * k, 110 - t * k, CORAL, 2.5)
    svg.text(lx0 - 10, 72, "block", 12, "end")
    svg.text(lx0 - 10, 90, "glue line", 11, "end", fill=CORAL)
    svg.text(lx0 - 10, 105, "long piece", 12, "end")
    cx = ex + 3 * k + 30
    top = 110 - 2 * t * k
    svg.path(f"M{ex + 2:.0f} {top - 8}H{cx}V{110 + 28}H{ex + 2:.0f}", INK, 5)
    svg.path(f"M{ex + 14:.0f} {top - 22}V{top - 8}", INK, 3)
    svg.path(f"M{ex + 6:.0f} {top - 24}H{ex + 22:.0f}", INK, 4)
    svg.rect(ex + 6, top - 8, 3 * k - 6, 6, "gray", 0.8, fill="#B4B2A9")
    svg.rect(ex + 6, 110 + 4, 3 * k - 6, 6, "gray", 0.8, fill="#B4B2A9")
    svg.text(cx + 12, 110 - t * k, "G / F clamp", 12)
    svg.dim_h(lx0, ex, 190, "3 cm overhang", below=True)
    svg.line(lx0, 110, lx0, 196, MUTED, 0.5, dash="3 3")
    svg.line(ex, 146, ex, 196, MUTED, 0.5, dash="3 3")
    return svg


# ---- assembly stages ---------------------------------------------------------------
def frame_view(sh):
    D, H, t, w, n = sh.D, sh.H, sh.t, sh.w, sh.n
    s = min(4.0, 330.0 / H)
    ox, oy = 160, 60
    X = lambda d: ox + d * s
    Y = lambda z: oy + (H - z) * s
    svg = Svg(X(D) + 250, Y(0) + 70, "Stage 2: side frame",
              "A side frame lying flat: two legs and the rails, with both diagonals to measure for squareness.")
    svg.text(X(D / 2), 26, "Stage 2: one side frame, check both diagonals", 15, "middle", "bold")
    for k in range(n):
        svg.rect(X(t), Y(sh.pocket_hi[k]), (D - 2 * t) * s, t * s, "rail", 0.6)
    svg.rect(X(0), Y(H), t * s, H * s, "leg", 0.6)
    svg.rect(X(D - t), Y(H), t * s, H * s, "leg", 0.6)
    for _, z0, z1 in sh.blocks:
        svg.rect(X(t), Y(z1), t * s, (z1 - z0) * s, "leg", 0.6)
        svg.rect(X(D - 2 * t), Y(z1), t * s, (z1 - z0) * s, "leg", 0.6)
    svg.line(X(0), Y(0), X(D), Y(H), CORAL, 1.3, dash="6 3")
    svg.line(X(D), Y(0), X(0), Y(H), CORAL, 1.3, dash="6 3")
    dd = math.hypot(D, H)
    svg.text(X(D) + 14, Y(H * 0.62), "diagonal 1 = diagonal 2", 12, fill=CORAL)
    svg.text(X(D) + 14, Y(H * 0.62) + 18, f"= {fmt(dd)} cm (nominal)", 12, fill=CORAL)
    svg.text(X(D) + 14, Y(H * 0.62) + 40, "tolerance: 2 mm", 12, fill=MUTED)
    svg.text(X(D) + 14, Y(H * 0.62) + 58, "if not equal: push the", 12, fill=MUTED)
    svg.text(X(D) + 14, Y(H * 0.62) + 76, "frame square, then", 12, fill=MUTED)
    svg.text(X(D) + 14, Y(H * 0.62) + 94, "tighten the screws", 12, fill=MUTED)
    svg.text(X(0) - 12, Y(H / 2), "front", 12, "end", fill=MUTED)
    svg.text(X(D) + 14, Y(H) + 6, "back", 12, "start", fill=MUTED)
    svg.line(X(0) - 20, Y(0), X(D) + 20, Y(0), MUTED, 1)
    legend(svg, 20, Y(0) + 36, [("rail", "rail glued into the pockets, then 4x50 screw into the end")])
    return svg


def stand_view(sh):
    W, H, t, w, n = sh.W, sh.H, sh.t, sh.w, sh.n
    s = min(3.6, 330.0 / H, 560.0 / W)
    ox, oy = 100, 70
    X = lambda x: ox + x * s
    Y = lambda z: oy + (H - z) * s
    svg = Svg(X(W) + 60, Y(0) + 110, "Stage 3: stand up and tie",
              "The side frames standing with a spacer stick between them; the end slats of the lowest and the "
              "highest level are screwed on first.")
    svg.text(X(W / 2), 26, "Stage 3: frames standing, spacer stick, end slats first", 15, "middle", "bold")
    svg.line(40, Y(0), X(W) + 30, Y(0), MUTED, 1)
    for lg in [l for l in sh.legs if l["row"] == "F"]:
        svg.rect(X(lg["x"]), Y(H), w * s, H * s, "leg", 0.6)
    for k in (0, n - 1):
        svg.rect(X(0), Y(sh.surf[k]), W * s, t * s, "slat", 0.8)
        svg.text(X(W / 2), Y(sh.surf[k]) - 10, "front slat first" if k == 0 else "front slat first (top level)",
                 11, "middle", fill=MUTED)
    zst = sh.surf[0] + 0.5 * (sh.surf[-1] - sh.surf[0]) if n > 1 else H / 2
    for i in range(sh.m + 1):
        x0 = sh.xs[i] + w
        x1 = sh.xs[i + 1]
        svg.rect(X(x0), Y(zst) - 4, (x1 - x0) * s, 8, "rail", 0.8)
        svg.text(X((x0 + x1) / 2), Y(zst) + 18, f"spacer stick {fmt(sh.bay)} cm", 11, "middle", fill=MUTED)
    svg.dim_h(X(0), X(W), Y(0) + 26, f"width {fmt(W)} cm")
    svg.text(X(W / 2), Y(0) + 56,
             "Repeat the same on the back side. Then measure both diagonals of the frame set.", 12, "middle",
             fill=MUTED)
    return svg


def gauge_view(sh):
    D, t, w = sh.D, sh.t, sh.w
    s = 9.0
    ox, oy = 90, 70
    X = lambda x: ox + x * s
    Y = lambda d: oy + (D - d) * s
    xw = 30
    svg = Svg(X(xw) + 230, Y(0) + 60, "Stage 3: slat spacing gauge",
              "Top view detail: how to space the slats with a gauge block equal to the gap and a gauge for the "
              "edge strip.")
    svg.text(X(xw / 2) + 40, 26, "Slat spacing gauges (top view detail, left end of a level)", 15, "middle", "bold")
    svg.rect(X(0), Y(D - t), w * s, (D - 2 * t) * s, "rail", 0.6)
    svg.text(X(w / 2), Y(D / 2), "rail", 11, "middle")
    svg.rect(X(0), Y(t), w * s, t * s, "leg", 0.6)
    svg.rect(X(0), Y(D), w * s, t * s, "leg", 0.6)
    for d in sh.slat_d:
        svg.rect(X(w / 2), Y(d + w), (xw - w / 2) * s, w * s, "slat", 0.6)
    svg.rect(X(w + 1), Y(2 * t), 6 * s, 2 * t * s - 0.5, "coral", 1, dash="3 2")
    svg.text(X(w + 1) + 6 * s + 8, Y(t), f"edge gauge {fmt(2 * t)} cm", 12)
    if sh.ns > 1:
        d1 = sh.slat_d[0] + w
        svg.rect(X(w + 8), Y(d1 + sh.gap), 4 * s, sh.gap * s, "coral", 1)
        svg.text(X(w + 8) + 4 * s + 8, Y(d1 + sh.gap / 2), f"gap gauge {fmt(sh.gap, 2)} cm", 12)
    svg.dim_v(X(0) - 14, Y(2 * t), Y(D - 2 * t), f"{fmt(sh.zone)} cm", -1)
    svg.text(X(w / 2), Y(0) + 14, "leg", 12, "middle", fill=MUTED)
    svg.text(X(xw) + 10, Y(D / 2), "start at the front edge gauge,", 12)
    svg.text(X(xw) + 10, Y(D / 2) + 18, "then use the gap gauge", 12)
    svg.text(X(xw) + 10, Y(D / 2) + 36, "for every following slat", 12)
    return svg


def flow_view(sh):
    svg = Svg(680, 110, "Assembly sequence", "Four stages: glue legs, side frames, stand up, finish.")
    boxes = [("1. Glue legs", "legs flat, clamped", "leg"), ("2. Side frames", "check diagonals", "rail"),
             ("3. Stand up", "tie with end slats", "slat"), ("4. Finish", "slats, brace, anchor", "gray")]
    for i, (a, b, k) in enumerate(boxes):
        x = 24 + i * 162
        svg.rect(x, 24, 146, 56, k, 0.8, rx=8)
        svg.text(x + 73, 44, a, 14, "middle", "bold")
        svg.text(x + 73, 63, b, 12, "middle", fill=MUTED)
        if i < 3:
            svg.line(x + 148, 52, x + 160, 52, MUTED, 1.3)
            svg.path(f"M{x + 154} 47L{x + 160} 52L{x + 154} 57", MUTED, 1.3)
    return svg


def cutting_plan(sh, boards):
    stock = sh.p.stock
    sc = 560.0 / stock
    rowh = 46
    svg = Svg(680, 70 + rowh * len(boards) + 60, "Cutting plan",
              "One bar per stock board with the parts to cut from it, in order, with part IDs and lengths.")
    svg.text(340, 24, f"Cutting plan: {len(boards)} boards of {fmt(stock)} cm", 15, "middle", "bold")
    y = 50
    for i, b in enumerate(boards):
        svg.text(10, y + 11, f"Board {i + 1}", 12)
        x = 80.0
        for pid, code, L in b:
            wpx = L * sc
            svg.rect(x, y, wpx, 22, CODE_KIND[code], 0.8)
            if wpx > 8 * len(pid) * 0.62 + 6:
                svg.text(x + wpx / 2, y + 11, pid, 9, "middle")
            x += wpx + sh.p.kerf * sc
        used = sum(q[2] for q in b) + sh.p.kerf * (len(b) - 1)
        svg.text(644, y + 34, f"free: {fmt(stock - used)} cm", 11, "end", fill=MUTED)
        y += rowh
    lx = 80
    for kind, label in (("leg", "L legs, BL/BM blocks"), ("rail", "R rails"), ("slat", "S slats"), ("gray", "K brace")):
        svg.swatch(lx, y + 6, kind, label)
        lx += 40 + 7.0 * len(label)
    return svg


# ----------------------------------------------------------------------------
# markdown
# ----------------------------------------------------------------------------
def table(headers, rows):
    out = ["| " + " | ".join(headers) + " |", "|" + "|".join("---" for _ in headers) + "|"]
    for r in rows:
        out.append("| " + " | ".join(str(c) for c in r) + " |")
    return "\n".join(out)


def build(sh, args):
    p = sh.p
    boards = sh.packing()
    scr = sh.screws()
    cl = sh.cut_list()

    figs = {
        "01_front": front_view(sh),
        "02_side": side_view(sh),
        "03_rear": rear_view(sh),
        "04_top": top_view(sh),
        "05_exploded": iso_view(sh),
        "06_leg_detail": leg_detail(sh),
        "07_leg_marking": leg_marking(sh),
        "08_glue_steps": glue_guide(sh),
        "09_clamp_end_view": clamp_end_view(sh),
        "10_stage_frame": frame_view(sh),
        "11_stage_stand": stand_view(sh),
        "12_stage_gauge": gauge_view(sh),
        "13_flow": flow_view(sh),
        "14_cutting_plan": cutting_plan(sh, boards),
    }
    def img(key, alt):
        if args.inline:
            return figs[key].render(header=False)
        return f"![{alt}]({args.name}-{key}.svg)"

    totalcm = sum(q[2] for q in sh.pieces())
    bought = len(boards) * p.stock
    waste = bought - totalcm
    glue_g = sh.glue_area() * 0.015 * 1.5
    d_nc, d_c, lim = sh.sag(sh.span)
    tilt = math.degrees(math.atan2(sh.D, sh.H))

    L = []
    A = L.append
    A("# Shoe shelf with laminated 2x5 legs: build guide\n")
    A(f"Generated for a shelf of **{fmt(sh.W)} cm wide, {fmt(sh.D)} cm deep and {fmt(sh.H)} cm high** "
      f"with **{sh.n} levels**, built from one stock profile of **{fmt(sh.t)} x {fmt(sh.w)} cm** "
      f"(boards of {fmt(p.stock)} cm). You need **{len(boards)} boards**. All dimensions in cm.\n")
    if not args.inline:
        A("> Keep the `.md` file and the `.svg` files in the same folder so the images show up.\n")
    if sh.warn:
        A("> **Warnings**\n>")
        for wv in sh.warn:
            A(f"> - {wv}")
        A("")

    A("## 1. Parameters and derived dimensions\n")
    A("**Parameters given to the script**\n")
    if p.height is not None:
        height_row = ("Total height", f"{fmt(p.height)} (given; the clear height is derived)")
    else:
        height_row = ("Clear height between levels", f"{fmt(p.clear)} (the total height is derived)")
    prow = [
        ("Width (left to right)", fmt(sh.W)),
        ("Depth (front to back)", fmt(sh.D)),
        ("Levels", sh.n),
        height_row,
        ("Robot clearance (floor to rail underside)", fmt(p.robot)),
        ("Stock profile (thickness x width)", f"{fmt(p.t)} x {fmt(p.w)}"),
        ("Minimum gap between slats", fmt(p.slat_gap)),
        ("Maximum span between rails", fmt(p.max_span)),
        ("Stock board length", fmt(p.stock)),
        ("Saw kerf", fmt(p.kerf, 2)),
        ("Rail fit tolerance", fmt(p.fit, 2)),
        ("Load for the sag check (kg per level)", fmt(p.load)),
        ("Back brace", "none" if p.no_brace else ("diagonal" if p.diagonal else "horizontal")),
    ]
    A(table(["Parameter", "Value (cm unless noted)"], prow))
    A("")
    cmd = (f"python3 shoe_shelf.py -w {fmt(sh.W)} -d {fmt(sh.D)} -n {sh.n} "
           + (f"--height {fmt(p.height)}" if p.height is not None else f"--clear {fmt(p.clear)}")
           + f" --robot {fmt(p.robot)} --thickness {fmt(p.t)} --stock-width {fmt(p.w)}"
           + f" --slat-gap {fmt(p.slat_gap)} --max-span {fmt(p.max_span)} --stock {fmt(p.stock)}"
           + f" --kerf {fmt(p.kerf, 2)} --fit {fmt(p.fit, 2)} --load {fmt(p.load)}"
           + (" --no-brace" if p.no_brace else (" --diagonal" if p.diagonal else "")))
    A("To generate this guide again, or to change a value:\n")
    A("```")
    A(cmd)
    A("```\n")
    A("**Derived dimensions**\n")
    rows = [
        ("Outside size (width x depth x height)", f"{fmt(sh.W)} x {fmt(sh.D)} x {fmt(sh.H)}"),
        ("Clear height between levels", fmt(sh.clear) if sh.n > 1 else "n/a"),
        ("Level surface heights", ", ".join(fmt(z) for z in sh.surf)),
        ("Rail pockets (underside to top)", "; ".join(f"{fmt(a_)}-{fmt(b_)}" for a_, b_ in zip(sh.pocket_lo, sh.pocket_hi))),
        ("Leg columns (front and back)", f"{sh.ncol} ({sh.m} centre pair(s)), rail span {fmt(sh.span)}"),
        ("Free gap between legs", fmt(sh.bay)),
        ("Slats per level", f"{sh.ns}, real gap {fmt(sh.gap, 2)}"),
        ("Edge strips (no slats)", f"{fmt(2 * sh.t)} each, front and back"),
        ("Rail length", f"{fmt(sh.rail_len, 2)} (pocket {fmt(sh.rail_nom)} minus fit)"),
    ]
    A(table(["Item", "Value"], rows))
    A("")

    A("## 2. Part names\n")
    A(table(["Name", "What it is"], [
        ("Leg (L)", f"one long {fmt(sh.t)}x{fmt(sh.w)} piece, full height, plus glued blocks"),
        ("Ledge block (BL)", "block from the floor up to the lowest pocket; it carries the lowest rail"),
        ("Block between rails (BM)", "block between two pockets"),
        ("Pocket", f"the {fmt(sh.t)} cm gap between two blocks, sized by a rail offcut"),
        ("Rail (R)", "flat piece in the pockets running front to back; it carries the slats"),
        ("Slat (S)", "flat piece on the rails running left to right; this is where shoes stand"),
        ("Back brace (K)", "piece on edge, screwed to the outside of the back legs"),
        ("Edge strip", f"the {fmt(2 * sh.t)} cm at front and back that stays free of slats"),
    ]))
    A("")

    A("## 3. Cut list\n")
    A(table(["Code", "Part", "Length (cm)", "Qty", "IDs"],
            [(c, n_, fmt(l_, 2), q, ids) for c, n_, l_, q, ids in cl]))
    A("")
    A(f"- Total length of all parts: **{fmt(totalcm / 100, 2)} m**.")
    A(f"- Boards to buy ({fmt(p.stock)} cm each): **{len(boards)}** ({fmt(bought / 100, 2)} m), "
      f"offcut and kerf about {fmt(waste / 100, 2)} m.")
    A(f"- Rails are cut {fmt(p.fit * 10)} mm shorter than the pocket ({fmt(sh.rail_nom)} cm) so they slide in.")
    if sh.diag:
        d = sh.diag
        A(f"- Diagonal brace: both ends cut parallel at **{fmt(math.degrees(abs(d['theta'])))} degrees** off square, "
          f"distance between the cuts along the edge **{fmt(d['L'], 1)} cm**; buy for {fmt(d['stock_len'], 1)} cm.")
    A("")
    A(img("14_cutting_plan", "Cutting plan"))
    A("")

    A("## 4. Hardware and glue\n")
    A(table(["Item", "Qty", "Used for"], [
        ("Wood screw 4 x 35 mm, countersunk", scr["4x35"],
         f"{scr['block']} block-to-leg, {scr['slat']} slat-to-rail (2 per crossing)"),
        ("Wood screw 4 x 50 mm, countersunk", scr["4x50"], f"{scr['rail_end']} rail ends, {scr['brace']} back brace"),
        ("Wall anchor (tip-over protection)", scr["anchors"], "top of the outer back legs"),
        ("PVA wood glue, D3", f"about {fmt(glue_g, 0)} g", "legs and rail pockets (one small bottle)"),
        ("Packing tape", "1 roll", "wrap the spacers so they do not stick"),
        ("Clamps (G or F, opening 6 cm or more)", 4, "move them along; two per block end"),
    ]))
    A("")
    A("Pilot holes 2.5 to 3 mm for every screw, countersink the heads. Slats are screwed, never glued, "
      "so the wood can move.\n")

    A("## 5. Checks\n")
    A(f"- **Slat sag**, {fmt(p.load)} kg per level, span {fmt(sh.span)} cm: about {fmt(d_nc, 2)} mm, "
      f"after years of creep about {fmt(d_c, 2)} mm (limit L/300 = {fmt(lim, 1)} mm).")
    if sh.m > 0:
        d0 = sh.sag(sh.W - sh.w)
        A(f"  Without the centre legs the span would be {fmt(sh.W - sh.w)} cm: {fmt(d0[0], 2)} mm, "
          f"{fmt(d0[1], 2)} mm after creep.")
    A(f"- **Tipping**: with the load centred, the shelf tips at about {fmt(tilt, 0)} degrees. "
      "Fix it to the wall anyway.")
    A(f"- **Robot**: clearance {fmt(sh.robot)} cm under the rails, free gap between legs {fmt(sh.bay)} cm.")
    A("")

    A("## 6. Views\n")
    A("### 6.1 Front view\n")
    A(img("01_front", "Front view"))
    A("")
    A("### 6.2 Side view\n")
    A("Dark screws are 4x35, coral screws 4x50, dashed lines are hidden slat screws.\n")
    A(img("02_side", "Side view"))
    A("")
    A("### 6.3 Rear view\n")
    A(img("03_rear", "Rear view"))
    A("")
    A("### 6.4 Top view\n")
    A(img("04_top", "Top view"))
    A("")
    A("### 6.5 Exploded view with part IDs\n")
    A("Write the ID of every part in pencil on the piece right after cutting it.\n")
    A(img("05_exploded", "Exploded view"))
    A("")
    A("### 6.6 Leg detail\n")
    A(img("06_leg_detail", "Leg detail"))
    A("")
    A("### 6.7 Leg marking sheet\n")
    A(img("07_leg_marking", "Leg marking sheet"))
    A("")
    mrows = []
    for bi, (name, z0, z1) in enumerate(sh.blocks):
        mrows.append((name, fmt(z0), fmt(z1), fmt(z1 - z0), ", ".join(fmt(z0 + o) for o in block_screws(z1 - z0))))
    A(table(["Block", "From z", "To z", "Length", "Screw heights z"], mrows))
    A("")
    A("**Story stick**: mark all these heights once on a spare piece of 2x5 and transfer them to every leg "
      "with a square.\n")

    A("## 7. Glue and clamping guide for the legs\n")
    A(img("08_glue_steps", "Glue-up steps"))
    A("")
    A(img("09_clamp_end_view", "Clamping on the bench edge"))
    A("")
    nb = len(sh.blocks)
    A("**Before you start**\n")
    A("1. Sight along each long piece and pick the straight edge; put the best face up. All legs are identical.")
    A("2. Mark the heights from the marking sheet on the long piece, one line at each block end.")
    A("3. Wrap every spacer (a rail offcut) in packing tape, so glue does not bond it.")
    A("4. Work at 10 degrees or warmer. Keep a damp cloth ready.\n")
    A("**Steps**\n")
    A("1. **Dry fit.** Lay the long piece flat, put the blocks and the spacers on it. Nothing may be loose or "
      "stand proud. Fix problems now.")
    A("2. **Glue.** Run a thin zig-zag bead of PVA D3 on the long piece in the block zones only. Spread it with a "
      "stick to a thin even film up to the edges. No glue in the pockets. Work block by block; the open time is "
      "about 5 to 10 minutes.")
    A("3. **Assemble.** Put the blocks on, slide each one tight against its spacers, and align the edges flush with "
      "the long piece. Check with a square.")
    A("4. **Clamp.** Let the leg lie along the bench edge so its width overhangs by 3 cm; the clamps grip the "
      f"overhang (see the end view). Two clamps per block, near the block ends, so {2 * nb} clamp positions per "
      "leg; with 4 clamps you move them along.")
    A("5. **Screw.** Drill 2.5 to 3 mm pilot holes from the outside of the long piece, countersink, and drive the "
      "4x35 screws in a zig-zag, starting at the block ends. The screws are a second clamp that stays in the wood.")
    A("6. **Wipe.** After about 10 minutes the squeeze-out turns into rubbery beads: scrape it off with a chisel "
      "or damp cloth. Dried glue in the pockets stops the rails from sliding in.")
    A("7. **Wait.** Keep the clamps on for at least 30 to 45 minutes. Pull the spacers while the glue is still "
      "soft or after the clamps come off. Leave the leg for 24 hours before it carries load.")
    A("8. **Check.** A rail offcut must slide into every pocket with light friction. If it is tight, take off "
      "0.2 mm with a scraper or sandpaper; do not force it.\n")
    A("**Common mistakes**: glue in the pockets, blocks not tight to the spacers, screws too long (a 4x35 screw "
      "must not come out of a 4 cm stack), and blocks put on the wrong face of the long piece.\n")

    A("## 8. Mounting strategy\n")
    A(img("13_flow", "Assembly sequence"))
    A("")
    A("**Stage 0. Prepare.** Cut everything with a stop block so equal parts are identical, write the IDs on the "
      "parts, ease all edges (2 mm chamfer on slat tops and leg corners, small chamfer on the feet), and dry-fit "
      "a frame before gluing.\n")
    A("**Stage 1. Glue the legs.** See section 7. Build all legs the same way.\n")
    A("**Stage 2. Side frames.** Lay two legs flat facing each other, put glue on the top and bottom faces of "
      "the rail ends only, push the rails into the pockets and add one 4x50 screw into every rail end. "
      f"Measure the two diagonals ({fmt(math.hypot(sh.D, sh.H))} cm nominal) and equalise them to within 2 mm. "
      f"You build {sh.ncol} identical frames.\n")
    A(img("10_stage_frame", "Side frame"))
    A("")
    A("**Stage 3. Stand up and tie.** Stand the frames upright with a spacer stick between them "
      f"({fmt(sh.bay)} cm). Screw the front and back slat of the lowest and the highest level first; they hold "
      "everything square. Then fill the other slats level by level with the gap gauge, two 4x35 screws per rail "
      "crossing. Measure the diagonals once more.\n")
    A(img("11_stage_stand", "Standing frames"))
    A("")
    A(img("12_stage_gauge", "Slat gauges"))
    A("")
    A("**Stage 4. Finish.** Screw the back brace on while the shelf is square. Fit the wall anchors, oil or wax "
      "the wood, and put the rear weight low on the bottom level. Wait a full day before loading it.\n")

    A("## 9. Checklist\n")
    for item in ["All parts cut and labelled with their ID",
                 "Pencil marks on all legs from the story stick",
                 "Legs glued, screwed and cured; spacer test passed in every pocket",
                 f"{sh.ncol} side frames square (diagonals equal)",
                 "Frames tied with the end slats, shelf square",
                 "All slats screwed, gaps even",
                 "Back brace on, wall anchors fitted",
                 "Edges eased, finish applied"]:
        A(f"- [ ] {item}")
    A("")
    return "\n".join(L), figs


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="Generate a Markdown build guide with SVG drawings for a shoe shelf with laminated 2x5 legs.")
    ap.add_argument("-w", "--width", type=float, default=100.0, help="outer width in cm (default 100)")
    ap.add_argument("-d", "--depth", type=float, default=32.0, help="outer depth in cm (default 32)")
    ap.add_argument("-n", "--levels", type=int, default=3, help="number of levels (default 3)")
    ap.add_argument("--clear", type=float, default=25.0, help="clear height between levels in cm (default 25)")
    ap.add_argument("--height", type=float, default=None, help="total height in cm (overrides --clear)")
    ap.add_argument("--robot", type=float, default=12.0, help="floor to rail underside in cm (default 12)")
    ap.add_argument("-t", "--thickness", type=float, default=2.0, help="stock thickness in cm (default 2)")
    ap.add_argument("--stock-width", type=float, default=5.0, help="stock width in cm (default 5)")
    ap.add_argument("--slat-gap", type=float, default=1.0, help="minimum gap between slats in cm (default 1)")
    ap.add_argument("--max-span", type=float, default=60.0, help="maximum span between rails in cm (default 60)")
    ap.add_argument("-l", "--stock", type=float, default=240.0, help="length of the boards you buy in cm (default 240)")
    ap.add_argument("--kerf", type=float, default=0.3, help="saw kerf in cm (default 0.3)")
    ap.add_argument("--fit", type=float, default=0.1, help="rails are cut this much shorter than the pocket, cm (default 0.1)")
    ap.add_argument("--load", type=float, default=15.0, help="kg per level for the sag check (default 15)")
    ap.add_argument("--diagonal", action="store_true", help="diagonal back brace (3 levels or more)")
    ap.add_argument("--no-brace", action="store_true", help="leave out the back brace")
    ap.add_argument("--name", default="shoe-shelf", help="file name prefix (default shoe-shelf)")
    ap.add_argument("-o", "--out", default="shoe_shelf_guide", help="output folder (default shoe_shelf_guide)")
    ap.add_argument("--inline", action="store_true", help="embed the SVGs in the markdown instead of separate files")
    a = ap.parse_args(argv)

    for label, v in (("width", a.width), ("depth", a.depth), ("thickness", a.thickness),
                     ("stock-width", a.stock_width), ("stock", a.stock)):
        if v <= 0:
            ap.error(f"--{label} must be positive")
    if a.height is not None and a.height <= 0:
        ap.error("--height must be positive")

    p = Params(width=a.width, depth=a.depth, levels=a.levels, clear=a.clear, height=a.height,
               robot=a.robot, t=a.thickness, w=a.stock_width, slat_gap=a.slat_gap, max_span=a.max_span,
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
