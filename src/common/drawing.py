"""Drawing tools shared by the furniture models: an SVG canvas, exploded views and cutting plans.

Parts are coloured by kind, a key of KIND.
"""

import math
import re
from xml.sax.saxutils import escape

from common.cutting_order import stop_settings
from common.guide_common import fmt, svg_document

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
TRIM = "#C0392B"             # cut off the start of a board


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


def legend(svg, x, y, items, dy=20):
    for i, it in enumerate(items):
        yy = y + i * dy
        if it[0] == "line":
            svg.swatch(x, yy, None, it[2], line=it[1])
        elif it[0] == "dash":
            svg.swatch(x, yy, "white", it[1], dash="3 2")
        else:
            svg.swatch(x, yy, it[0], it[1])


# ----------------------------------------------------------------------------
# exploded views: boxes seen from the front right, from above
# ----------------------------------------------------------------------------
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


class Isometric:
    """Turns mm in space (x right, y back, z up) into places on a drawing that just hold the given boxes.

    boxes: (x0, x1, y0, y1, z0, z1, kind). width, height: the most the picture may take, in px.
    """

    def __init__(self, boxes, width, height, left, top):
        corners = [self._flat(x, y, z) for x0, x1, y0, y1, z0, z1, _ in boxes
                   for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
        xs, ys = zip(*corners)
        self._x, self._y = min(xs), min(ys)
        self.scale = min(width / (max(xs) - self._x), height / (max(ys) - self._y))
        self.left, self.top = left, top
        self.right = left + (max(xs) - self._x) * self.scale
        self.bottom = top + (max(ys) - self._y) * self.scale

    @staticmethod
    def _flat(x, y, z):
        return (x + y) * math.cos(math.radians(30)), (x - y) / 2.0 - z

    def __call__(self, x, y, z):
        px, py = self._flat(x, y, z)
        return self.left + (px - self._x) * self.scale, self.top + (py - self._y) * self.scale

    def draw(self, svg, boxes):
        """Draw boxes that do not intersect, the hidden ones first."""
        for x0, x1, y0, y1, z0, z1, kind in paint_order(boxes):
            base, edge = KIND[kind]
            top = [self(x0, y0, z1), self(x1, y0, z1), self(x1, y1, z1), self(x0, y1, z1)]
            front = [self(x0, y0, z0), self(x1, y0, z0), self(x1, y0, z1), self(x0, y0, z1)]
            right = [self(x1, y0, z0), self(x1, y1, z0), self(x1, y1, z1), self(x1, y0, z1)]
            svg.poly(right, kind, 0.5, fill=mix(base, -0.12), stroke=edge)
            svg.poly(front, kind, 0.5, fill=base, stroke=edge)
            svg.poly(top, kind, 0.5, fill=mix(base, 0.45), stroke=edge)


def label_column(svg, x, labels):
    """Write labels under each other at x, each with a line to its (text, (px, py)) point."""
    last = 0
    for text, (ax, ay) in sorted(labels, key=lambda label: label[1][1]):
        ly = max(ay, last + 19)
        last = ly
        svg.line(ax, ay, x - 4, ly, MUTED, 0.7)
        svg.circle(ax, ay, 2, INK)
        svg.text(x, ly, text, 12)


# ----------------------------------------------------------------------------
# cutting plan
# ----------------------------------------------------------------------------
def cutting_plan(plan, kinds, legend_items):
    """One bar per board of a BoardPlan. kinds: {part code: kind}. legend_items: (kind, text)."""
    sc = 560.0 / plan.stock
    rowh = 46
    svg = Svg(680, 70 + rowh * len(plan.boards) + 60, "Cutting plan",
              "One bar per stock board with the parts to cut from it, in order. The number under a part is its length setting.")
    settings = stop_settings(plan.board_pieces(), plan.cut_first)
    svg.text(340, 24, f"Cutting plan: {len(plan.boards)} board{'s' if len(plan.boards) != 1 else ''} of {fmt(plan.stock)} mm", 15, "middle", "bold")
    y = 50
    for i, board in enumerate(plan.boards):
        svg.text(10, y + 11, f"Board {i + 1}", 12)
        x = 80.0
        if plan.trim:
            svg.rect(x, y, plan.start * sc, 22, fill=TRIM, stroke=TRIM, sw=0)
            x += plan.start * sc
        for part in board:
            wpx = part.length * sc
            svg.rect(x, y, wpx, 22, kinds[part.code], 0.8)
            if wpx > 8 * len(part.id) * 0.62 + 6:
                svg.text(x + wpx / 2, y + 11, part.id, 9, "middle")
            svg.text(x + wpx / 2, y + 30, settings[round(part.length, 2)], 10, "middle", "bold", MUTED)
            x += wpx + plan.kerf * sc
        svg.text(10, y + 27, f"{fmt(plan.free(board))} mm free", 10, fill=MUTED)
        y += rowh
    lx = 80
    for kind, label in legend_items:
        svg.swatch(lx, y + 6, kind, label)
        lx += 40 + 7.0 * len(label)
    if plan.trim:
        svg.rect(lx, y + 6, 12, 12, fill=TRIM, stroke=TRIM)
        svg.text(lx + 20, y + 12, "end trim", 12)
    svg.text(80, y + 30, "Number under a part: its length setting. Cut all the 1s first, from every board, then the 2s.", 11, fill=MUTED)
    return svg
