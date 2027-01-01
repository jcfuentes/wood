"""Dimensions, parts, and checks for the shoe shelf design. All sizes are in millimetres."""

import math
from dataclasses import dataclass
from typing import Optional

from common.boards import BoardPlan, Part, cut_list
from common.guide_common import check_sizes, fmt, require_millimetres
from common.strength import GRAVITY, longest_screw, most_force, most_post_force, round_down, sag, shortest_screw

VERSION = "1.7"      # of this design; docs/shoe-shelf.md says when to raise it
NAME = "Shoe shelf"
SCREW_HOLES = 8.0    # mm of a board's width lost where two 4 mm screws sit side by side
SPACER_LENGTHS = 100.0, 200.0    # mm: shorter is hard to clamp at the saw, longer falls over in a pocket
SPACER_LENGTH = 120.0            # mm, when no other part has a length in that range


def block_screws(length, spacing=120.0, edge=25.0):
    """z offsets (from the lower end of a block) of the screws holding it."""
    n = max(2, math.ceil((length - 2 * edge) / spacing) + 1)
    return [edge + i * (length - 2 * edge) / (n - 1) for i in range(n)]


# ----------------------------------------------------------------------------
# model
# ----------------------------------------------------------------------------
@dataclass
class Params:
    width: float = 1000.0      # outer width (left-right)
    depth: float = 320.0       # outer depth (front-back), without back brace
    levels: int = 3
    clear: float = 250.0       # clear height between levels
    height: Optional[float] = None   # if set, overrides 'clear'
    robot: float = 120.0       # floor to underside of the lowest rail
    robot_height: float = 100.0 # robot cleaner height (only drawn)
    t: float = 20.0            # stock thickness
    w: float = 50.0            # stock width
    slat_gap: float = 10.0     # minimum gap between slats
    max_span: float = 600.0    # max centre distance between rails
    stock: float = 2400.0      # length of the boards you buy
    kerf: float = 3.0          # saw kerf
    trim: float = 10.0         # cut off one end of each board first; 0 for none
    fit: float = 1.0           # rails are cut this much shorter than the pocket
    load: float = 15.0         # kg per level for the sag check
    spacer_sets: int = 1       # spacers to cut, in sets for one leg; 0 for none
    diagonal: bool = False
    no_brace: bool = False


class Shelf:
    def __init__(self, p: Params):
        self.p = p
        self.validate(p)
        self.t, self.w = p.t, p.w
        self.W, self.D, self.n = p.width, p.depth, p.levels
        t, w, W, D, n = self.t, self.w, self.W, self.D, self.n
        self.warn = []
        self.profile = f"{fmt(t, 2)}x{fmt(w, 2)}"
        # Screws in mm: block to leg and slat to rail (two layers), rail end (through the leg and
        # 30 mm into the end grain), and brace (through brace and leg into the block, three layers).
        self.block_screw = longest_screw(2 * t)
        self.rail_screw = shortest_screw(t + 30)
        if self.rail_screw is None:
            raise ValueError("stock too thick: no common screw reaches through a leg into a rail")
        self.brace_screw = min(self.rail_screw, longest_screw(3 * t))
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
        if n > 1 and pitch - self.struct < 50:
            raise ValueError("levels are too close together (clear height < 50 mm)")
        if robot < 10:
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
        if self.bay <= 0:
            raise ValueError("maximum span too small: the legs would overlap")

        # slats
        zone = D - 4 * t
        self.zone = zone
        gap = p.slat_gap
        self.ns = max(1, int((zone + gap + 1e-9) // (w + gap)))
        self.gap = (zone - self.ns * w) / (self.ns - 1) if self.ns > 1 else 0.0
        self.slat_d = [2 * t + i * (w + self.gap) for i in range(self.ns)]
        self.rail_nom = D - 2 * t
        self.rail_len = self.rail_nom - p.fit
        if self.rail_len <= 0:
            raise ValueError("rail fit tolerance is larger than the rail")

        # legs
        self.legs = []
        k = 1
        for row in "FB":
            for x in self.xs:
                self.legs.append({"id": f"L{k}", "x": x, "row": row})
                k += 1

        # Spacers hold the pockets open while a leg is glued, one in each. They stand on end, so a board is
        # exactly as thick as they must be, and their length is free: a length the saw is set to anyway saves a setting.
        if not 0 <= p.spacer_sets <= len(self.legs):
            raise ValueError(f"spacer sets must be from 0 to {len(self.legs)}, the number of legs")
        shortest, longest = SPACER_LENGTHS
        self.spacer_len = min((length for length in (self.robot, self.pitch - t, self.rail_len)
                               if shortest <= length <= longest), default=SPACER_LENGTH)
        self.spacers = p.spacer_sets * n
        self.cut_first = self.spacer_len if self.spacers else None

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
            if (blk[2] - blk[1]) < w + 20:
                self.warn.append("The block that carries the back brace is shorter than the brace + 20 mm; "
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
            self.anchor_z = min(self.brace_silhouette()[1] + 45, self.H - 60)
        else:
            self.anchor_z = self.H - 80
        self.anchor_z = max(self.anchor_z, self.H / 2)    # very low shelves
        self.check()

    @staticmethod
    def validate(p):
        heights = [("total height", p.height, 50)] if p.height is not None else []
        clear = p.height is None and p.clear > 0             # otherwise not used, or explained by the design itself
        check_sizes([("width", p.width, 150), ("depth", p.depth, 90), ("thickness", p.t, 5), ("stock width", p.w, 10),
                     ("maximum span", p.max_span, 100), ("stock length", p.stock, 300), *heights],
                    [("slat gap", p.slat_gap), ("saw kerf", p.kerf), ("end trim", p.trim), ("rail fit tolerance", p.fit),
                     ("load", p.load), ("robot height", p.robot_height)])
        for name, v in (("clear height", p.clear), ("robot clearance", p.robot)):
            if not math.isfinite(v):
                raise ValueError(f"{name} must be a finite number")
        if clear:
            require_millimetres("clear height", p.clear, 50)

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
                    if zone and zone[0] - 8 < z < zone[1] + 8:
                        continue
                out.append((bi, z))
        return out

    def skipped_screws(self):
        """[(z, [leg ids])] of the marked block screws left out because the back brace sits there."""
        skipped = {}
        for lg in self.legs:
            driven = {round(z, 6) for _, z in self.leg_block_screws(lg["row"], lg["x"] + self.w / 2)}
            for _, z0, z1 in self.blocks:
                for off in block_screws(z1 - z0):
                    z = round(z0 + off, 6)
                    if z not in driven:
                        skipped.setdefault(z, []).append(lg["id"])
        return sorted(skipped.items())

    def brace_screw_z(self, xc):
        zone = self.brace_zone(xc)
        zc = (zone[0] + zone[1]) / 2
        return [zc - self.w / 4, zc + self.w / 4]

    # --- parts -------------------------------------------------------------
    def pieces(self):
        P = []
        for lg in self.legs:
            P.append(Part(lg["id"], "L", self.H))
        for lg in self.legs:
            P.append(Part(f"{lg['id']}.0", "BL", self.robot))
            for j in range(1, self.n):
                P.append(Part(f"{lg['id']}.{j}", "BM", self.pitch - self.t))
        for k in range(self.n):
            for c in range(self.ncol):
                P.append(Part(f"R{k + 1}.{c + 1}", "R", self.rail_len))
        for k in range(self.n):
            for i in range(self.ns):
                P.append(Part(f"S{k + 1}.{i + 1}", "S", self.W))
        if self.brace:
            P.append(Part("K", "K", self.brace_len))
        for k in range(self.spacers):
            P.append(Part(f"P{k + 1}", "P", self.spacer_len))
        return P

    def cut_list(self):
        names = {"P": "Spacer (a helper, not part of the shelf)", "L": "Leg, long piece", "BL": "Ledge block (floor to lowest pocket)",
                 "BM": "Block between rails", "R": "Rail", "S": "Slat",
                 "K": "Diagonal back brace" if self.diag else "Back brace (on edge)"}
        return cut_list(self.pieces(), names)

    def plan(self):
        """The parts laid out on boards; raises ValueError when one is longer than a board."""
        return BoardPlan(self.pieces(), self.p.stock, self.p.kerf, self.p.trim, self.cut_first)

    def boards_for_spacers(self):
        """How many more boards the spacers need."""
        parts = [part for part in self.pieces() if part.code != "P"]
        return len(self.plan().boards) - len(BoardPlan(parts, self.p.stock, self.p.kerf, self.p.trim).boards)

    @property
    def outside(self):
        """Width, depth and height in mm."""
        return self.W, self.D, self.H

    def board_pieces(self):
        """The (part ID, length) pairs on each board, in cutting order."""
        return self.plan().board_pieces()

    def screws(self):
        n, ncol = self.n, self.ncol
        blk = 0
        for lg in self.legs:
            xc = lg["x"] + self.w / 2
            blk += len(self.leg_block_screws(lg["row"], xc))
        slat = 2 * n * self.ns * ncol
        rail_end = 2 * n * ncol
        brace = 2 * ncol if self.brace else 0
        return {"block": blk, "slat": slat, "rail_end": rail_end, "brace": brace,
                "anchors": 2}

    def glue_area(self):
        a = 0.0
        for lg in self.legs:
            a += sum((z1 - z0) * self.w for _, z0, z1 in self.blocks)
        a += self.n * self.ncol * 2 * 2 * self.w * self.t
        return a

    def sag(self, span):
        """mm deflection of one slat, simply supported, uniform load; second value includes creep x2."""
        slat_load = self.p.load * GRAVITY / self.ns / self.W
        return sag(span, slat_load, self.w, self.t)

    def load_limits(self):
        """{part: kg on one level, spread evenly, that this part can carry when every level has the same load}.

        Counts on glued legs and a shelf that is fixed to the wall. Glue, screws and the wood's own weight are
        not calculated: they matter little beside the margin in the strength of the wood.
        """
        t, w = self.t, self.w
        bay = self.span / self.W                     # part of a level's load between two rails
        # A slat over three or more rails presses harder on the middle ones: 5/4 of a bay. Over two, each gets half.
        rail = 1.25 * bay if self.ncol > 2 else 0.5
        slat_force = most_force(self.span / 8, 0.625, w, t, SCREW_HOLES) / bay
        slat_sag = self.span / 300 / sag(self.span, 1 / self.W, w, t)[1]
        # A rail rests on the blocks at its ends; the slats press on the part between the legs.
        length = self.D - 3 * t
        zone = self.zone if self.ns > 1 else w
        rail_force = most_force(length / 4 - zone / 8, 0.5, w, t, SCREW_HOLES)
        rail_sag = length / 300 / sag(length, 1 / zone, w, t)[1]
        # Beside a rail only the long piece of the leg goes on. Count on that piece alone from rail to rail.
        leg_force = most_post_force(max(self.robot + t, self.pitch), w, t)
        newtons = {"slats": self.ns * min(slat_force, slat_sag),
                   "rails": min(rail_force, rail_sag) / rail,
                   "legs": 2 * leg_force / rail / self.n}
        return {part: force / GRAVITY for part, force in newtons.items()}

    @property
    def max_load(self):
        """Estimated most kg on one level, spread evenly, with the same load on every level."""
        return round_down(min(self.load_limits().values()))

    @property
    def max_slat_load(self):
        """Estimated most kg in the middle of a single slat, halfway between two rails."""
        bends = 1.6 * sag(self.span, 1 / self.span, self.w, self.t)[1]      # 8/5 of the same load spread evenly
        return round_down(min(most_force(self.span / 4, 1, self.w, self.t), self.span / 300 / bends) / GRAVITY)

    def check(self):
        p = self.p
        if self.n > 1 and self.clear < 150:
            self.warn.append(f"Clear height between levels is only {fmt(self.clear)} mm: low shoes only.")
        if self.bay < 350:
            self.warn.append(f"Gap between legs is {fmt(self.bay)} mm: a robot vacuum (about 330 mm) may not pass.")
        if self.robot < p.robot_height + 10:
            self.warn.append("Robot clearance is less than robot height + 10 mm.")
        if self.ns < 2:
            self.warn.append("Only one slat per level: increase the depth.")
        d, dcr, lim = self.sag(self.span)
        if dcr > lim:
            self.warn.append(f"Slat sag after creep ({fmt(dcr, 2)} mm) exceeds L/300 ({fmt(lim, 1)} mm): "
                             "lower the maximum span.")
        if p.load > self.max_load:
            self.warn.append(f"The load per level ({fmt(p.load)} kg) is more than the estimated maximum "
                             f"({fmt(self.max_load)} kg): use thicker boards or a smaller maximum rail span.")
        if self.H > 3.5 * self.D:
            self.warn.append("Shelf is tall for its depth: wall anchor is mandatory.")


