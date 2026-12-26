"""SVG views and drawing primitives for the shoe shelf guide."""

import math
import re
from xml.sax.saxutils import escape

from cutting_order import stop_settings
from guide_common import fmt, svg_document
from shoe_shelf_model import block_screws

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
TRIM = "#C0392B"             # cut off the start of a board, as in the birdhouse plan
CODE_KIND = {"L": "leg", "BL": "leg", "BM": "leg", "R": "rail", "S": "slat", "K": "gray"}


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
    def __init__(self, w, h, title, desc=""):
        # From the title, so a drawing is identical on every run and its marker
        # stays unique when several drawings are embedded in one guide.
        self.uid = "arrow-" + re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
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
        marker = (f'<marker id="{self.uid}" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" '
                  f'markerHeight="6" orient="auto-start-reverse"><path d="M2 1L8 5L2 9" fill="none" '
                  f'stroke="{MUTED}" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>'
                  f'</marker>')
        content = f'<rect width="{self.w}" height="{self.h}" fill="#FFFFFF"/>\n' + "\n".join(self.items)
        return svg_document(self.w, self.h, content, title=self.title, desc=self.desc,
                            definitions=marker, font_family="Helvetica, Arial, sans-serif",
                            header=header, attrs='role="img" style="max-width:100%;height:auto"')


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
    s = min(0.4, 330.0 / H)
    ox, oy = 165, 60
    X = lambda d: ox + d * s
    Y = lambda z: oy + (H - z) * s
    wall_d = D + t + 15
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
    ww = min(100.0, D - 4 * t - 20)
    svg.rect(X(D - 2 * t - ww), Y(sh.surf[0] + 80), ww * s, 80 * s, "gray", 0.6)
    svg.text(X(D - 2 * t - ww / 2), Y(sh.surf[0] + 80) - 9, "rear weight", 11, "middle", fill=MUTED)
    # brace
    if sh.brace:
        lo, hi = sh.brace_silhouette()
        svg.rect(X(D), Y(hi), t * s, (hi - lo) * s, "gray", 0.6)
        svg.text(X(wall_d) + 10, Y((lo + hi) / 2), "diagonal brace" if sh.diag else "back brace", 12)
    # wall + anchor
    svg.line(X(wall_d), 44, X(wall_d), Y(0), MUTED, 2)
    za = sh.anchor_z
    svg.rect(X(D), Y(za + 7.5), (wall_d - D) * s, 15 * s, "gray", 0.6)
    svg.text(X(wall_d) + 10, Y(za), "wall anchor", 12)
    svg.text(X(wall_d) + 10, Y(H * 0.35), "wall", 12, fill=MUTED)
    # screws
    xc_f = sh.xs[0] + w / 2
    for bi, z in sh.leg_block_screws("F", xc_f):
        svg.screw_h(X(0), Y(z), X(sh.block_screw))
    for bi, z in sh.leg_block_screws("B", xc_f):
        svg.screw_h(X(D), Y(z), X(D - sh.block_screw))
    for k in range(n):
        z = (sh.pocket_lo[k] + sh.pocket_hi[k]) / 2
        svg.screw_h(X(0), Y(z), X(sh.rail_screw), CORAL)
        svg.screw_h(X(D), Y(z), X(D - sh.rail_screw), CORAL)
    if sh.brace:
        for z in sh.brace_screw_z(xc_f):
            svg.screw_h(X(D + t), Y(z), X(D + t - sh.brace_screw), CORAL)
    for k in range(n):
        for i in range(sh.ns):
            xx = X(sh.slat_d[i] + w / 2)
            svg.screw_v(xx, Y(sh.surf[k]), Y(sh.surf[k] - sh.block_screw), INK, "2 1.5")
    # dimensions
    svg.dim_h(X(0), X(D), Y(0) + 26, f"depth {fmt(D)} mm")
    svg.dim_v(ox - 100, Y(H), Y(0), f"{fmt(H)} mm", -1)
    svg.dim_v(ox - 62, Y(sh.robot), Y(0), f"{fmt(sh.robot)} mm", 1)
    for k in range(n):
        svg.text(X(0) - 8, Y(sh.surf[k]), fmt(sh.surf[k]), 11, "end", fill=MUTED)
    return svg


def front_view(sh):
    W, H, t, w, n = sh.W, sh.H, sh.t, sh.w, sh.n
    s = min(0.36, 330.0 / H, 560.0 / W)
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
            svg.circle(X(xc) + sign * 10 * s, Y(z), 2.0, INK)
            sign = -sign
        for k in range(n):
            svg.circle(X(xc), Y((sh.pocket_lo[k] + sh.pocket_hi[k]) / 2), 2.0, CORAL)
    # robot
    rw = min(330.0, sh.bay - 20)
    cx = sh.xs[0] + w + sh.bay / 2
    svg.rect(X(cx - rw / 2), Y(sh.p.robot_height), rw * s, sh.p.robot_height * s, "gray", 1,
             dash="4 3", fill="none", rx=6)
    svg.text(X(cx), Y(sh.p.robot_height / 2), "robot", 11, "middle", fill=MUTED)
    for k in range(n):
        svg.text(X(0) - 14, Y(sh.surf[k]) + t * s / 2, fmt(sh.surf[k]), 12, "end", fill=MUTED)
        svg.line(X(0) - 10, Y(sh.surf[k]) + t * s / 2, X(0), Y(sh.surf[k]) + t * s / 2, MUTED, 0.6)
    svg.dim_h(X(0), X(W), Y(0) + 26, f"width {fmt(W)} mm")
    if sh.m > 0:
        svg.dim_h(X(sh.xs[0] + w / 2), X(sh.xs[1] + w / 2), Y(0) + 52, f"rail span {fmt(sh.span)} mm")
    return svg


def rear_view(sh):
    W, H, t, w, n = sh.W, sh.H, sh.t, sh.w, sh.n
    s = min(0.36, 330.0 / H, 560.0 / W)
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
            svg.circle(Xm(xc) + sign * 10 * s, Y(z), 2.0, INK)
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
    svg.dim_h(Xm(W), Xm(0), Y(0) + 26, f"width {fmt(W)} mm")
    legend(svg, Xm(W), Y(0) + 50, [("line", INK, f"screw 4x{sh.block_screw} on the outside of the leg (not where the brace sits)"),
                                    ("line", CORAL, f"screw 4x{sh.rail_screw} (rail ends)" if not sh.brace else
                                     f"screw 4x{sh.rail_screw} (rail ends, brace)" if sh.brace_screw == sh.rail_screw else
                                     f"screw 4x{sh.rail_screw} (rail ends), 4x{sh.brace_screw} (brace)")], 18)
    return svg


def top_view(sh):
    W, D, t, w, n = sh.W, sh.D, sh.t, sh.w, sh.n
    s = min(0.55, 540.0 / W)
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
    xcut = X(sh.xs[1] + w + 0.5 * sh.bay) if sh.m == 0 else X(sh.xs[sh.m] + w + 40)
    xcut = max(xcut, X(sh.xs[0] + w + 30))
    for d in sh.slat_d:
        svg.rect(xcut, Y(d + w), X(W) - xcut, w * s, "slat", 0.6)
    svg.line(xcut, Y(D - t) - 3, xcut, Y(t) + 3, INK, 1, dash="4 3")
    svg.rect(xcut + 4, Y(2 * t), X(W) - xcut - 8 - w * s, 2 * t * s - 4, "white", 0.6, dash="3 3", fill="none")
    svg.text((xcut + X(W) - w * s) / 2, Y(t), "edge strip: no slats", 11, "middle", fill=MUTED)
    svg.rect(xcut + 4, Y(D) + 2, X(W) - xcut - 8 - w * s, 2 * t * s - 4, "white", 0.6, dash="3 3", fill="none")
    svg.text((xcut + X(W) - w * s) / 2, Y(D - t), "edge strip: no slats", 11, "middle", fill=MUTED)
    svg.text(24, Y(0) - 8, "front", 12, "middle", fill=MUTED)
    svg.text(24, Y(D) + 8, "back", 12, "middle", fill=MUTED)
    svg.dim_h(X(0), X(W), Y(0) + 34, f"width {fmt(W)} mm")
    svg.dim_v(X(W) + 12, Y(D), Y(0), f"{fmt(D)} mm", 1)
    ly = Y(0) + 62
    legend(svg, 70, ly, [
        ("leg", "leg: long piece + glued blocks (here only the long piece shows), IDs L1..L" + str(len(sh.legs))),
        ("rail", f"rail: {sh.profile} flat in the pockets, front to back, {sh.ncol} per level, IDs R<level>.<column>"),
        ("slat", f"slat: {sh.profile} flat on the rails, left to right, {sh.ns} per level, IDs S<level>.<number>"),
        ("gray", f"back brace K: {sh.profile} on edge, screwed to the outside of the back legs"),
        ("dash", f"edge strip: the {fmt(2 * t)} mm at front and back that stays free of slats"),
    ])
    return svg


# ---- isometric exploded view -------------------------------------------------
def explode_offsets(sh):
    """Distances the parts are pulled apart: legs (front/back), slats (up), brace (back)."""
    legs = sh.t + 120.0                           # > t, so the blocks clear the rail ends
    slats = 0.45 * sh.clear if sh.n > 1 else 100.0  # < clear, so slats stay below the next rails
    return legs, slats, legs + 120.0


def exploded_boxes(sh):
    """Boxes (x0, x1, y0, y1, z0, z1, kind) of the exploded view; none of them intersect."""
    W, D, t, w = sh.W, sh.D, sh.t, sh.w
    ey_l, ez_s, ey_k = explode_offsets(sh)
    boxes = []
    for lg in sh.legs:
        front = lg["row"] == "F"
        y0 = -ey_l if front else D - t + ey_l
        by0 = y0 + t if front else y0 - t
        boxes.append((lg["x"], lg["x"] + w, y0, y0 + t, 0, sh.H, "leg"))
        for _, z0, z1 in sh.blocks:
            boxes.append((lg["x"], lg["x"] + w, by0, by0 + t, z0, z1, "leg"))
    for k in range(sh.n):
        for x in sh.xs:
            boxes.append((x, x + w, t, D - t, sh.pocket_lo[k], sh.pocket_hi[k], "rail"))
        for d in sh.slat_d:
            boxes.append((0, W, d, d + w, sh.surf[k] - t + ez_s, sh.surf[k] + ez_s, "slat"))
    if sh.brace and sh.diag is None:
        z0, z1 = sh.brace_zone(0)
        boxes.append((0, W, D + ey_k, D + ey_k + t, z0, z1, "gray"))
    return boxes


def paint_order(boxes):
    """Sort disjoint boxes back to front for the isometric view.

    The viewer looks from +x, -y, +z. Sorting by box centre is wrong for long parts, so every
    pair that overlaps on the drawing is compared along an axis that separates it.
    """
    eps = 1e-6

    def overlaps(a, b):
        def meet(a0, a1, b0, b1):
            return a0 < b1 - eps and b0 < a1 - eps
        return (meet(a[0] + a[2], a[1] + a[3], b[0] + b[2], b[1] + b[3])        # x + y
                and meet(a[2] + a[4], a[3] + a[5], b[2] + b[4], b[3] + b[5])    # y + z
                and meet(a[0] - a[5], a[1] - a[4], b[0] - b[5], b[1] - b[4]))   # x - z

    def behind(a, b):
        return a[1] <= b[0] + eps or a[2] >= b[3] - eps or a[5] <= b[4] + eps

    rest = sorted(boxes, key=lambda b: b[0] + b[1] - b[2] - b[3] + b[4] + b[5])
    hidden_by = [[j for j, b in enumerate(rest) if j != i and overlaps(a, b) and behind(b, a)]
                 for i, a in enumerate(rest)]
    order, done = [], set()
    while len(order) < len(rest):
        ready = next((i for i in range(len(rest))
                      if i not in done and all(j in done for j in hidden_by[i])), None)
        if ready is None:
            raise ValueError("the parts of the exploded view cannot be put in drawing order")
        done.add(ready)
        order.append(rest[ready])
    return order


def iso_view(sh):
    W, D, t, w, n = sh.W, sh.D, sh.t, sh.w, sh.n
    c = math.cos(math.radians(30))
    ey_l, ez_s, ey_k = explode_offsets(sh)

    def P(x, y, z):
        return ((x + y - D) * c, (x + D - y) / 2.0 - z)

    boxes = exploded_boxes(sh)
    diag_poly = (sh.brace_zone(0), sh.brace_zone(W)) if sh.diag else None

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
              "Exploded isometric view: glued legs pulled to the front and to the back, rails level with their "
              "pockets, slats lifted above the rails, back brace pulled backwards. Part IDs match the cut list.")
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

    for x0, x1, y0, y1, z0, z1, kind in paint_order(boxes):
        base, edge = KIND[kind]
        top = [T(x0, y0, z1), T(x1, y0, z1), T(x1, y1, z1), T(x0, y1, z1)]
        front = [T(x0, y0, z0), T(x1, y0, z0), T(x1, y0, z1), T(x0, y0, z1)]
        right = [T(x1, y0, z0), T(x1, y1, z0), T(x1, y1, z1), T(x1, y0, z1)]
        svg.poly(right, kind, 0.5, fill=mix(base, -0.12), stroke=edge)
        svg.poly(front, kind, 0.5, fill=base, stroke=edge)
        svg.poly(top, kind, 0.5, fill=mix(base, 0.45), stroke=edge)

    # dashed guides on the right-hand end, which no other part covers
    def guide(p, q):
        a, b = T(*p), T(*q)
        svg.line(a[0], a[1], b[0], b[1], MUTED, 0.8, dash="3 3")

    for k in range(n):
        z = (sh.pocket_lo[k] + sh.pocket_hi[k]) / 2
        guide((W, t, z), (W, t - ey_l, z))
        guide((W, D - t, z), (W, D - t + ey_l, z))
        for d in (sh.slat_d[0], sh.slat_d[-1]):
            guide((W, d + w / 2, sh.surf[k] - t + ez_s), (W, d + w / 2, sh.pocket_hi[k]))
    if sh.brace:
        zg = sum(sh.brace_zone(W)) / 2
        guide((W, D + ey_k, zg), (W, D + ey_l, zg))

    # labels in a right column
    labels = []
    xr = sh.xs[-1] + w
    labels.append((f"L1 ... L{len(sh.legs)}  legs", T(xr, t / 2 - ey_l, sh.H * 0.55)))
    blk_mid = (sh.blocks[-1][1] + sh.blocks[-1][2]) / 2
    labels.append(("BL ledge / BM middle blocks", T(xr, 1.5 * t - ey_l, blk_mid)))
    for k in range(n):
        labels.append((f"R{k + 1}.1 ... R{k + 1}.{sh.ncol}  rails",
                       T(xr, D / 2, (sh.pocket_lo[k] + sh.pocket_hi[k]) / 2)))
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
    s = min(0.32, 250.0 / H)
    oy = 70
    Y = lambda z: oy + (H - z) * s
    svg = Svg(680, max(Y(0) + 70, 112 + 3 * t * 0.9 + 52 + 70 + 40), "Leg, exploded, and screw sections",
              "One leg pulled apart: the long piece, the blocks and the rail-offcut spacers, plus two sections "
              f"showing the 4x{sh.block_screw} block screw and the 4x{sh.rail_screw} rail end screw.")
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
    svg.dim_v(106, Y(H), Y(0), f"{fmt(H)} mm", -1)
    for name, z0, z1 in sh.blocks:
        svg.dim_v(bx + bw + 16, Y(z1), Y(z0), f"{fmt(z1 - z0)} mm", 1)
    yp = Y((sh.pocket_lo[min(1, n - 1)] + sh.pocket_hi[min(1, n - 1)]) / 2)
    svg.line(bx + bw, yp, bx + bw + 100, yp, MUTED, 0.7)
    svg.text(bx + bw + 104, yp, f"pocket, {fmt(t)} mm", 12)
    # sections
    sx = 430
    k9 = 0.9
    svg.text(sx, 98, "A: through a block", 12)
    svg.rect(sx, 112, w * k9, t * k9, "leg", 0.6)
    svg.rect(sx, 112 + t * k9, w * k9, t * k9, "leg", 0.6)
    svg.text(sx + w * k9 + 10, 112 + t * k9 / 2, "block", 12)
    svg.text(sx + w * k9 + 10, 112 + 1.5 * t * k9, "long piece (outside)", 12)
    xs_ = sx + w * k9 / 2
    svg.path(f"M{xs_} {112 + 2 * t * k9 + 3}V{112 + 2 * t * k9 - sh.block_screw * k9}", INK, 1.5)
    svg.path(f"M{xs_ - 3} {112 + 2 * t * k9 + 2}H{xs_ + 3}", INK, 3)
    svg.text(sx + w * k9 + 10, 112 + 2 * t * k9 + 18, f"4x{sh.block_screw}, tip stays in block", 12)
    by = 112 + 2 * t * k9 + 52
    svg.text(sx, by - 16, "B: through a pocket", 12)
    rail_h = 70
    svg.rect(sx, by, w * k9, rail_h, "rail", 0.6)
    svg.rect(sx, by + rail_h, w * k9, t * k9, "leg", 0.6)
    svg.text(sx + w * k9 + 10, by + 14, f"rail, {fmt(sh.rail_nom)} mm", 12)
    svg.text(sx + w * k9 + 10, by + rail_h + t * k9 / 2, "long piece (outside)", 12)
    svg.path(f"M{xs_} {by + rail_h + t * k9 + 3}V{by + rail_h + t * k9 - sh.rail_screw * k9}", CORAL, 1.5)
    svg.path(f"M{xs_ - 3} {by + rail_h + t * k9 + 2}H{xs_ + 3}", CORAL, 3)
    svg.text(sx + w * k9 + 10, by + rail_h + t * k9 + 18, f"4x{sh.rail_screw} into the end grain", 12)
    legend(svg, 60, Y(0) + 28, [("rail", "purple slivers: spacers = rail offcut, removed after clamping")])
    return svg


# ---- leg marking sheet --------------------------------------------------------
def leg_marking(sh):
    H, t, w, n = sh.H, sh.t, sh.w, sh.n
    s = min(0.32, 420.0 / H)
    oy = 70
    Y = lambda z: oy + (H - z) * s
    svg = Svg(680, Y(0) + (100 if sh.skipped_screws() else 80), "Leg marking sheet",
              "Heights from the floor of every pocket, block and screw on one leg. Horizontal scale is exaggerated.")
    svg.text(340, 26, "Leg marking sheet (heights from the floor end, in mm)", 15, "middle", "bold")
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
    skipped = dict(sh.skipped_screws())
    for bi, (name, z0, z1) in enumerate(sh.blocks):
        svg.text(lx + lw + 44, Y((z0 + z1) / 2), f"block {name}: {fmt(z1 - z0)} mm", 12)
        sign = 1
        for off in block_screws(z1 - z0):
            z = z0 + off
            if round(z, 6) in skipped:
                svg.circle(lx + lw / 2 + sign * 9, Y(z), 2.6, "#FFFFFF", INK, 1.2)
            else:
                svg.circle(lx + lw / 2 + sign * 9, Y(z), 2.6, INK)
            sign = -sign
    svg.text(lx + lw / 2, Y(H) - 14, f"top end, z {fmt(H)}", 11, "middle", fill=MUTED)
    svg.text(lx + lw / 2, Y(0) + 14, "floor end", 11, "middle", fill=MUTED)
    legend(svg, 60, Y(0) + 34, [("line", INK, f"block screw 4x{sh.block_screw} (zig-zag, drill from the outside)"),
                                 ("line", CORAL, f"rail end screw 4x{sh.rail_screw} at pocket centre")])
    if skipped:
        svg.circle(66, Y(0) + 81, 2.6, "#FFFFFF", INK, 1.2)
        svg.text(80, Y(0) + 80, "hollow: left out where the back brace sits (the guide lists the legs)", 12)
    return svg


# ---- glue and clamping guide ----------------------------------------------------
def glue_guide(sh):
    H, t, w, n = sh.H, sh.t, sh.w, sh.n
    s = min(0.7, 500.0 / H)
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
    bench_y = ya + lh - 30 * s
    svg.line(X(0) - 15, bench_y, X(H) + 15, bench_y, MUTED, 1, dash="6 3")
    svg.text(X(H) + 6, bench_y - 10, "bench edge", 11, fill=MUTED)
    for z0, z1 in zones:
        for zz in (z0 + 25, z1 - 25):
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
    k = 1.0
    svg = Svg(560, 250, "Clamping on the bench edge",
              "End view: the leg lies along the bench edge with its width overhanging by 30 mm; a G or F clamp grips "
              "the long piece and the block on the overhang.")
    svg.text(280, 24, "End view: clamp on the bench edge", 15, "middle", "bold")
    ex = 200
    svg.rect(40, 110, ex - 40, 36, "gray", 0.8)
    svg.text(120, 128, "bench", 12, "middle", fill=MUTED)
    lx0 = ex - (w - 30) * k
    svg.rect(lx0, 110 - t * k, w * k, t * k, "leg", 0.8)
    svg.rect(lx0, 110 - 2 * t * k, w * k, t * k, "leg", 0.8)
    svg.line(lx0, 110 - t * k, lx0 + w * k, 110 - t * k, CORAL, 2.5)
    svg.text(lx0 - 10, 70, "block", 12, "end")
    svg.text(lx0 - 10, 86, "glue line", 11, "end", fill=CORAL)
    svg.text(lx0 - 10, 102, "long piece", 12, "end")
    cx = ex + 30 * k + 30
    top = 110 - 2 * t * k
    svg.path(f"M{ex + 2:.0f} {top - 8}H{cx}V{110 + 28}H{ex + 2:.0f}", INK, 5)
    svg.path(f"M{ex + 14:.0f} {top - 22}V{top - 8}", INK, 3)
    svg.path(f"M{ex + 6:.0f} {top - 24}H{ex + 22:.0f}", INK, 4)
    svg.rect(ex + 6, top - 8, 30 * k - 6, 6, "gray", 0.8, fill="#B4B2A9")
    svg.rect(ex + 6, 110 + 4, 30 * k - 6, 6, "gray", 0.8, fill="#B4B2A9")
    svg.text(cx + 12, 110 - t * k, "G / F clamp", 12)
    svg.dim_h(ex, ex + 30 * k, 190, "30 mm overhang", below=True)
    svg.line(ex, 146, ex, 196, MUTED, 0.5, dash="3 3")
    svg.line(ex + 30 * k, 110, ex + 30 * k, 196, MUTED, 0.5, dash="3 3")
    return svg


# ---- assembly stages ---------------------------------------------------------------
def frame_view(sh):
    D, H, t, w, n = sh.D, sh.H, sh.t, sh.w, sh.n
    s = min(0.4, 330.0 / H)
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
    svg.text(X(D) + 14, Y(H * 0.62) + 18, f"= {fmt(dd)} mm (nominal)", 12, fill=CORAL)
    svg.text(X(D) + 14, Y(H * 0.62) + 40, "tolerance: 2 mm", 12, fill=MUTED)
    svg.text(X(D) + 14, Y(H * 0.62) + 58, "if not equal: push the", 12, fill=MUTED)
    svg.text(X(D) + 14, Y(H * 0.62) + 76, "frame square, then", 12, fill=MUTED)
    svg.text(X(D) + 14, Y(H * 0.62) + 94, "tighten the screws", 12, fill=MUTED)
    svg.text(X(0) - 12, Y(H / 2), "front", 12, "end", fill=MUTED)
    svg.text(X(D) + 14, Y(H) + 6, "back", 12, "start", fill=MUTED)
    svg.line(X(0) - 20, Y(0), X(D) + 20, Y(0), MUTED, 1)
    legend(svg, 20, Y(0) + 36, [("rail", f"rail glued into the pockets, then 4x{sh.rail_screw} screw into the end")])
    return svg


def stand_view(sh):
    W, H, t, w, n = sh.W, sh.H, sh.t, sh.w, sh.n
    s = min(0.36, 330.0 / H, 560.0 / W)
    ox, oy = 100, 70
    X = lambda x: ox + x * s
    Y = lambda z: oy + (H - z) * s
    svg = Svg(X(W) + 60, Y(0) + 110, "Stage 3: stand up and tie",
              "The side frames standing with a spacer stick between them; the end slats of the lowest and the "
              "highest level are screwed on first.")
    svg.text(X(W / 2), 26, "Stage 3: frames standing, spacer stick, end slats first", 15, "middle", "bold")
    svg.line(40, Y(0), X(W) + 30, Y(0), MUTED, 1)
    for k in sorted({0, n - 1}):
        svg.rect(X(0), Y(sh.surf[k]), W * s, t * s, "slat", 0.8)
        svg.text(X(w + sh.bay / 2), Y(sh.surf[k]) - 10,
                 "front slat first" if k == 0 else "front slat first (top level)", 11, "middle", fill=MUTED)
    for lg in [l for l in sh.legs if l["row"] == "F"]:
        svg.rect(X(lg["x"]), Y(H), w * s, H * s, "leg", 0.6)
    zst = sh.surf[0] + 0.5 * (sh.surf[-1] - sh.surf[0]) if n > 1 else H / 2
    for i in range(sh.m + 1):
        x0 = sh.xs[i] + w
        x1 = sh.xs[i + 1]
        svg.rect(X(x0), Y(zst) - 4, (x1 - x0) * s, 8, "rail", 0.8)
        svg.text(X((x0 + x1) / 2), Y(zst) + 18, f"spacer stick {fmt(sh.bay)} mm", 11, "middle", fill=MUTED)
    svg.dim_h(X(0), X(W), Y(0) + 26, f"width {fmt(W)} mm")
    svg.text(X(W / 2), Y(0) + 56,
             "Repeat the same on the back side. Then measure both diagonals of the frame set.", 12, "middle",
             fill=MUTED)
    return svg


def gauge_view(sh):
    D, t, w = sh.D, sh.t, sh.w
    s = 0.9
    ox, oy = 90, 70
    X = lambda x: ox + x * s
    Y = lambda d: oy + (D - d) * s
    xw = 300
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
    svg.rect(X(w + 10), Y(2 * t), 60 * s, 2 * t * s - 0.5, "coral", 1, dash="3 2")
    svg.text(X(w + 10) + 60 * s + 8, Y(t), f"edge gauge {fmt(2 * t)} mm", 12)
    if sh.ns > 1:
        d1 = sh.slat_d[0] + w
        svg.rect(X(w + 80), Y(d1 + sh.gap), 40 * s, sh.gap * s, "coral", 1)
        svg.text(X(w + 80) + 40 * s + 8, Y(d1 + sh.gap / 2), f"gap gauge {fmt(sh.gap, 2)} mm", 12)
    svg.dim_v(X(0) - 14, Y(2 * t), Y(D - 2 * t), f"{fmt(sh.zone)} mm", -1)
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
              "One bar per stock board with the parts to cut from it, in order. The number under a part is its length setting.")
    settings = stop_settings([[(pid, length) for pid, _, length in board] for board in boards])
    svg.text(340, 24, f"Cutting plan: {len(boards)} boards of {fmt(stock)} mm", 15, "middle", "bold")
    y = 50
    for i, b in enumerate(boards):
        svg.text(10, y + 11, f"Board {i + 1}", 12)
        x = 80.0
        if sh.p.trim:
            svg.rect(x, y, sh.board_start * sc, 22, fill=TRIM, stroke=TRIM, sw=0)
            x += sh.board_start * sc
        for pid, code, L in b:
            wpx = L * sc
            svg.rect(x, y, wpx, 22, CODE_KIND[code], 0.8)
            if wpx > 8 * len(pid) * 0.62 + 6:
                svg.text(x + wpx / 2, y + 11, pid, 9, "middle")
            svg.text(x + wpx / 2, y + 30, settings[round(L, 2)], 10, "middle", "bold", MUTED)
            x += wpx + sh.p.kerf * sc
        svg.text(10, y + 27, f"{fmt(sh.free_length([q[2] for q in b]))} mm free", 10, fill=MUTED)
        y += rowh
    lx = 80
    for kind, label in (("leg", "L legs, BL/BM blocks"), ("rail", "R rails"), ("slat", "S slats"), ("gray", "K brace")):
        svg.swatch(lx, y + 6, kind, label)
        lx += 40 + 7.0 * len(label)
    if sh.p.trim:
        svg.rect(lx, y + 6, 12, 12, fill=TRIM, stroke=TRIM)
        svg.text(lx + 20, y + 12, "end trim", 12)
    svg.text(80, y + 30, "Number under a part: its length setting. Cut all the 1s first, from every board, then the 2s.", 11, fill=MUTED)
    return svg


