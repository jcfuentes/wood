"""Markdown assembly for the shoe shelf build guide."""

import math
import shlex

from guide_common import exact, fmt, markdown_table
from guide_settings import setting, settings_rows
from shoe_shelf_model import block_screws
from shoe_shelf_views import (clamp_end_view, cutting_plan, flow_view, front_view, frame_view,
                              glue_guide, gauge_view, iso_view, leg_detail, leg_marking,
                              rear_view, side_view, stand_view, top_view)

# ----------------------------------------------------------------------------
# markdown
# ----------------------------------------------------------------------------
def guide_title(sh):
    return f"Shoe shelf with laminated {sh.profile} legs: build guide"


def design_settings(sh, args):
    p = sh.p
    if p.height is not None:
        height = setting("Total height", p.height, "mm (the clear height is derived)")
    else:
        height = setting("Clear height between levels", p.clear, "mm (the total height is derived)")
    return [
        setting("Width (left to right)", p.width, "mm"),
        setting("Depth (front to back)", p.depth, "mm"),
        setting("Levels", p.levels),
        height,
        setting("Robot clearance (floor to rail underside)", sh.robot,
                "mm (derived from the total height)" if sh.robot != p.robot else "mm"),
        setting("Robot vacuum height", p.robot_height, "mm"),
        setting("Stock thickness", p.t, "mm"),
        setting("Stock width", p.w, "mm"),
        setting("Minimum gap between slats", p.slat_gap, "mm"),
        setting("Maximum span between rails", p.max_span, "mm"),
        setting("Stock board length", p.stock, "mm"),
        setting("Saw kerf", p.kerf, "mm"),
        setting("Rail fit tolerance", p.fit, "mm"),
        setting("Load for the sag check", p.load, "kg per level"),
        setting("Back brace", "none" if p.no_brace else "diagonal" if sh.diag else "horizontal"),
        setting("Design name", args.name),
        setting("Drawings", "embedded in the guide" if args.inline else "separate files"),
    ]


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

    total = sum(q[2] for q in sh.pieces())
    bought = len(boards) * p.stock
    waste = bought - total
    glue_g = sh.glue_area() / 100 * 0.015 * 1.5
    d_nc, d_c, lim = sh.sag(sh.span)
    tilt = math.degrees(math.atan2(sh.D, sh.H))

    L = []
    A = L.append
    A(f"# {guide_title(sh)}\n")
    A(f"Generated for a shelf of **{fmt(sh.W)} mm wide, {fmt(sh.D)} mm deep and {fmt(sh.H)} mm high** "
      f"with **{sh.n} levels**, built from one stock profile of **{fmt(sh.t)} x {fmt(sh.w)} mm** "
      f"(boards of {fmt(p.stock)} mm). You need **{len(boards)} boards**. All dimensions in mm.\n")
    if not args.inline:
        A("> Keep the `.md` file and the `.svg` files in the same folder so the images show up.\n")
    if sh.warn:
        A("> **Warnings**\n>")
        for wv in sh.warn:
            A(f"> - {wv}")
        A("")

    coral = f"4x{sh.rail_screw}"
    if sh.brace and sh.brace_screw != sh.rail_screw:
        coral += f" (4x{sh.brace_screw} in the brace)"
    A("## 1. Parameters and derived dimensions\n")
    A("**Parameters given to the script**\n")
    A(markdown_table(["Parameter", "Value"], settings_rows(design_settings(sh, args))))
    A("")
    cmd = (f"python3 shoe_shelf.py -w {exact(p.width)} -d {exact(p.depth)} -n {sh.n} "
           + (f"--height {exact(p.height)}" if p.height is not None else f"--clear {exact(p.clear)}")
           + f" --robot {exact(p.robot)} --thickness {exact(p.t)} --stock-width {exact(p.w)}"
           + f" --robot-height {exact(p.robot_height)}"
           + f" --slat-gap {exact(p.slat_gap)} --max-span {exact(p.max_span)} --stock {exact(p.stock)}"
           + f" --kerf {exact(p.kerf)} --fit {exact(p.fit)} --load {exact(p.load)}"
           + (" --no-brace" if p.no_brace else (" --diagonal" if p.diagonal else ""))
           + (" --inline" if args.inline else "") + f" --name {shlex.quote(args.name)}")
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
    A(markdown_table(["Item", "Value"], rows))
    A("")

    A("## 2. Part names\n")
    A(markdown_table(["Name", "What it is"], [
        ("Leg (L)", f"one long {fmt(sh.t)}x{fmt(sh.w)} piece, full height, plus glued blocks"),
        ("Ledge block (BL)", "block from the floor up to the lowest pocket; it carries the lowest rail"),
        ("Block between rails (BM)", "block between two pockets"),
        ("Pocket", f"the {fmt(sh.t)} mm gap between two blocks, sized by a rail offcut"),
        ("Rail (R)", "flat piece in the pockets running front to back; it carries the slats"),
        ("Slat (S)", "flat piece on the rails running left to right; this is where shoes stand"),
        ("Back brace (K)", "piece on edge, screwed to the outside of the back legs"),
        ("Edge strip", f"the {fmt(2 * sh.t)} mm at front and back that stays free of slats"),
    ]))
    A("")

    A("## 3. Cut list\n")
    A(markdown_table(["Code", "Part", "Length (mm)", "Qty", "IDs"],
            [(c, n_, fmt(l_, 2), q, ids) for c, n_, l_, q, ids in cl]))
    A("")
    A(f"- Total length of all parts: **{fmt(total / 1000, 2)} m**.")
    A(f"- Boards to buy ({fmt(p.stock)} mm each): **{len(boards)}** ({fmt(bought / 1000, 2)} m), "
      f"offcut and kerf about {fmt(waste / 1000, 2)} m.")
    A(f"- Rails are cut {fmt(p.fit)} mm shorter than the pocket ({fmt(sh.rail_nom)} mm) so they slide in.")
    if sh.diag:
        d = sh.diag
        A(f"- Diagonal brace: both ends cut parallel at **{fmt(math.degrees(abs(d['theta'])))} degrees** off square, "
          f"distance between the cuts along the edge **{fmt(d['L'], 1)} mm**; buy for {fmt(d['stock_len'], 1)} mm.")
    A("")
    A(img("14_cutting_plan", "Cutting plan"))
    A("")

    uses = {}
    for length, count, text in (
        (sh.block_screw, scr["block"], "block-to-leg"),
        (sh.block_screw, scr["slat"], "slat-to-rail (2 per crossing)"),
        (sh.rail_screw, scr["rail_end"], "rail ends"),
        (sh.brace_screw, scr["brace"], "back brace"),
    ):
        if count:
            uses.setdefault(length, []).append((count, text))
    screw_rows = [(f"Wood screw 4 x {length} mm, countersunk", sum(count for count, _ in items),
                   ", ".join(f"{count} {text}" for count, text in items))
                  for length, items in sorted(uses.items())]
    A("## 4. Hardware and glue\n")
    A(markdown_table(["Item", "Qty", "Used for"], [
        *screw_rows,
        ("Wall anchor (tip-over protection)", scr["anchors"], "top of the outer back legs"),
        ("PVA wood glue, D3", f"about {fmt(glue_g, 0)} g", "legs and rail pockets (one small bottle)"),
        ("Packing tape", "1 roll", "wrap the spacers so they do not stick"),
        (f"Clamps (G or F, opening {fmt(2 * sh.t + 20)} mm or more)", 4, "move them along; two per block end"),
    ]))
    A("")
    A("Pilot holes 2.5 to 3 mm for every screw, countersink the heads. Slats are screwed, never glued, "
      "so the wood can move.\n")

    A("## 5. Checks\n")
    A(f"- **Slat sag**, {fmt(p.load)} kg per level, span {fmt(sh.span)} mm: about {fmt(d_nc, 2)} mm, "
      f"after years of creep about {fmt(d_c, 2)} mm (limit L/300 = {fmt(lim, 1)} mm).")
    if sh.m > 0:
        d0 = sh.sag(sh.W - sh.w)
        A(f"  Without the centre legs the span would be {fmt(sh.W - sh.w)} mm: {fmt(d0[0], 2)} mm, "
          f"{fmt(d0[1], 2)} mm after creep.")
    A(f"- **Tipping**: with the load centred, the shelf tips at about {fmt(tilt, 0)} degrees. "
      "Fix it to the wall anyway.")
    A(f"- **Robot**: clearance {fmt(sh.robot)} mm under the rails, free gap between legs {fmt(sh.bay)} mm.")
    A("")

    A("## 6. Views\n")
    A("### 6.1 Front view\n")
    A(img("01_front", "Front view"))
    A("")
    A("### 6.2 Side view\n")
    A(f"Dark screws are 4x{sh.block_screw}, coral screws {coral}, dashed lines are hidden slat screws.\n")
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
    A(markdown_table(["Block", "From z", "To z", "Length", "Screw heights z"], mrows))
    A("")
    skipped = sh.skipped_screws()
    if skipped:
        A("**Leave out where the back brace sits**: "
          + "; ".join(f"z {fmt(z)} on {', '.join(ids)}" for z, ids in skipped)
          + ". The brace covers these spots and its own screws go there. The hardware list already leaves them out.\n")
    A(f"**Story stick**: mark all these heights once on a spare piece of {sh.profile} and transfer them to every leg "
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
    A("4. **Clamp.** Let the leg lie along the bench edge so its width overhangs by 30 mm; the clamps grip the "
      f"overhang (see the end view). Two clamps per block, near the block ends, so {2 * nb} clamp positions per "
      "leg; with 4 clamps you move them along.")
    A("5. **Screw.** Drill 2.5 to 3 mm pilot holes from the outside of the long piece, countersink, and drive the "
      f"4x{sh.block_screw} screws in a zig-zag, starting at the block ends"
      + (", except where the marking sheet leaves one out for the back brace" if sh.skipped_screws() else "")
      + ". The screws are a second clamp that stays in the wood.")
    A("6. **Wipe.** After about 10 minutes the squeeze-out turns into rubbery beads: scrape it off with a chisel "
      "or damp cloth. Dried glue in the pockets stops the rails from sliding in.")
    A("7. **Wait.** Keep the clamps on for at least 30 to 45 minutes. Pull the spacers while the glue is still "
      "soft or after the clamps come off. Leave the leg for 24 hours before it carries load.")
    A("8. **Check.** A rail offcut must slide into every pocket with light friction. If it is tight, take off "
      "0.2 mm with a scraper or sandpaper; do not force it.\n")
    A(f"**Common mistakes**: glue in the pockets, blocks not tight to the spacers, screws too long (a 4x{sh.block_screw} screw "
      f"must not come out of a {fmt(2 * sh.t, 2)} mm stack), and blocks put on the wrong face of the long piece.\n")

    A("## 8. Mounting strategy\n")
    A(img("13_flow", "Assembly sequence"))
    A("")
    A("**Stage 0. Prepare.** Cut everything with a stop block so equal parts are identical, write the IDs on the "
      "parts, ease all edges (2 mm chamfer on slat tops and leg corners, small chamfer on the feet), and dry-fit "
      "a frame before gluing.\n")
    A("**Stage 1. Glue the legs.** See section 7. Build all legs the same way.\n")
    A(f"**Stage 2. Side frames.** Lay two legs flat facing each other, put glue on the top and bottom faces of "
      f"the rail ends only, push the rails into the pockets and add one 4x{sh.rail_screw} screw into every rail end. "
      f"Measure the two diagonals ({fmt(math.hypot(sh.D, sh.H))} mm nominal) and equalise them to within 2 mm. "
      f"You build {sh.ncol} identical frames.\n")
    A(img("10_stage_frame", "Side frame"))
    A("")
    A("**Stage 3. Stand up and tie.** Stand the frames upright with a spacer stick between them "
      f"({fmt(sh.bay)} mm). Screw the front and back slat of the lowest and the highest level first; they hold "
      "everything square. Then fill the other slats level by level with the gap gauge, two "
      f"4x{sh.block_screw} screws per rail "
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


