"""Content of the shoe shelf build guide."""

import math
import shlex

from common.cutting_order import add_cutting_order
from common.guide_common import exact, fmt
from common.guide_document import Guide
from common.guide_settings import setting, settings_rows
from fewer_settings import add_suggestions, limit_setting
from shelf.shoe_shelf_model import NAME, VERSION, block_screws
from shelf.shoe_shelf_views import (clamp_end_view, cutting_plan, flow_view, front_view, frame_view,
                              glue_guide, gauge_view, iso_view, leg_detail, leg_marking,
                              rear_view, side_view, spacer_check, stand_view, top_view)

# ----------------------------------------------------------------------------
# content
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
        setting("End trim", p.trim, "mm"),
        setting("Rail fit tolerance", p.fit, "mm"),
        setting("Spacer sets", p.spacer_sets),
        setting("Load for the sag check", p.load, "kg per level"),
        limit_setting(args.limit),
        setting("Back brace", "none" if p.no_brace else "diagonal" if sh.diag else "horizontal"),
        setting("Design name", args.name),
        setting("Drawings", "embedded in the guide" if args.inline else "separate files"),
    ]


def load_note(sh):
    """The estimated maximum load, for the guide and the browser page."""
    total = f", {fmt(sh.max_load * sh.n)} kg on the whole shelf" if sh.n > 1 else ""
    return f"about {fmt(sh.max_load)} kg per level{total}, standing still and spread evenly. Do not sit or stand on it."


def add_spacers(g, sh, plan, figure):
    """How many spacers to cut, and how to check them before anything is glued."""
    length, t, tape = fmt(sh.spacer_len, 2), fmt(sh.t, 2), "wrapped in packing tape"
    g.text(f"A spacer stands in a pocket and holds it open while the leg is glued, where a rail goes later. One leg "
           f"needs **{sh.n}**, one in each pocket, and they stay in until the clamps come off. "
           "The top pocket is open above, so its spacer is mainly a spare.")
    if sh.spacers:
        sets = f"{sh.p.spacer_sets} sets" if sh.p.spacer_sets > 1 else "one set"
        g.text(f"**Cut {sh.spacers} ({sets}), {length} mm long, before everything else.** To glue more legs at the same "
               "time, generate the guide again with more spacer sets (`--spacer-sets`).")
        extra = sh.boards_for_spacers()
        if extra:
            g.note("Extra wood for the spacers", [f"They do not fit in the leftovers, so this plan has {extra} more "
                   f"board{'s' if extra > 1 else ''}. Spacers from another piece of the same stock work too: set the spacer sets to 0."])
    else:
        g.text(f"You chose not to cut any. Use the ones you have, or offcuts of the same {sh.profile} stock.")
    g.note("Never saw a thin slice", [
        f"The {t} mm that matters is the thickness of the board, so you only cut the length. The spacer then stands on its end.",
        "A slice that thin cannot be clamped, and a loose piece can be thrown back at you.",
        f"Test whether your clamps hold {length} mm in the jig. The cutting order below says how, and what to do if they do not. "
        "The length of a spacer does not have to be exact, so a hand saw is fine."])
    figure("15_spacer_check", "Spacer check")
    rails = [str(i) for i, board in enumerate(plan.boards, 1) if any(part.code == "R" for part in board)]
    g.text("**Check every spacer before you cut the rest**")
    g.check(f"Number the spacers{f' P1 to P{sh.spacers}' if sh.spacers > 1 else ''} and sand off splinters, on the edges only.")
    g.check("Wrap each one in one layer of packing tape, so glue does not bond it. This adds about 0.1 mm of thickness.")
    g.check(f"Measure the thickness of the boards for the rails ({'board' if len(rails) == 1 else 'boards'} {', '.join(rails)}) "
            "in a few places, with a caliper if you have one. Remember the thickest.")
    g.check(f"Each spacer, {tape}, is as thick as that board or at most 0.2 mm thicker, at both ends. "
            "Too thin: add a layer of tape. Too thick: cut a new one from the thickest of those boards.")
    g.check("Lay the spacers and that board flat, side by side, with a straight edge across them. "
            "The spacers are all level, the board is level with them or a hair lower, and nothing rocks.")
    g.check("Stand each spacer on its end next to a square. It stands upright without rocking.")
    g.check("Make a test pocket: push two pieces with square ends tight against the spacer and clamp them to the bench. Pull the spacer "
            "out and push the end of the thickest board or a rail in. It must slide in with light friction, without force and without rattling.")


def build(sh, args, suggestions=None):
    p = sh.p
    plan = sh.plan()
    boards = plan.boards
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
        "14_cutting_plan": cutting_plan(sh, plan),
        "15_spacer_check": spacer_check(sh),
    }
    def figure(key, caption):
        g.figure(caption, f"{args.name}-{key}.svg", figs[key].render())

    total = sum(q[2] for q in sh.pieces())
    bought = len(boards) * p.stock
    waste = bought - total
    glue_g = sh.glue_area() / 100 * 0.015 * 1.5
    d_nc, d_c, lim = sh.sag(sh.span)
    tilt = math.degrees(math.atan2(sh.D, sh.H))

    g = Guide()
    g.heading(1, guide_title(sh))
    g.text(f"**{NAME} model {VERSION}**")
    g.text(f"Generated for a shelf of **{fmt(sh.W)} mm wide, {fmt(sh.D)} mm deep and {fmt(sh.H)} mm high** "
      f"with **{sh.n} levels**, built from one stock profile of **{fmt(sh.t)} x {fmt(sh.w)} mm** "
      f"(boards of {fmt(p.stock)} mm). You need **{len(boards)} boards**. All dimensions in mm.")
    g.text(f"**Estimated maximum load**: {load_note(sh)} Section 5 has the details.")
    if sh.warn:
        g.note("Warnings", sh.warn)
    g.index()

    coral = f"4x{sh.rail_screw}"
    if sh.brace and sh.brace_screw != sh.rail_screw:
        coral += f" (4x{sh.brace_screw} in the brace)"
    g.heading(2, "1. Parameters and derived dimensions")
    g.text("**Parameters given to the script**")
    g.table(["Parameter", "Value"], settings_rows(design_settings(sh, args)))
    cmd = (f"python3 src/shoe_shelf.py -w {exact(p.width)} -d {exact(p.depth)} -n {sh.n} "
           + (f"--height {exact(p.height)}" if p.height is not None else f"--clear {exact(p.clear)}")
           + f" --robot {exact(p.robot)} --thickness {exact(p.t)} --stock-width {exact(p.w)}"
           + f" --robot-height {exact(p.robot_height)}"
           + f" --slat-gap {exact(p.slat_gap)} --max-span {exact(p.max_span)} --stock {exact(p.stock)}"
           + f" --kerf {exact(p.kerf)} --trim {exact(p.trim)} --fit {exact(p.fit)} --load {exact(p.load)}"
           + f" --spacer-sets {p.spacer_sets}"
           + f" --limit {exact(args.limit)}"
           + (" --no-brace" if p.no_brace else (" --diagonal" if p.diagonal else ""))
           + (" --inline" if args.inline else "") + f" --name {shlex.quote(args.name)}")
    g.text("To generate this guide again, or to change a value:")
    g.code(cmd)
    g.text("**Derived dimensions**")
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
    g.table(["Item", "Value"], rows)

    g.heading(2, "2. Part names")
    g.table(["Name", "What it is"], [
        ("Leg (L)", f"one long {fmt(sh.t)}x{fmt(sh.w)} piece, full height, plus glued blocks"),
        ("Ledge block (BL)", "block from the floor up to the lowest pocket; it carries the lowest rail"),
        ("Block between rails (BM)", "block between two pockets"),
        ("Pocket", f"the {fmt(sh.t)} mm gap between two blocks, kept open by a spacer during gluing"),
        ("Spacer (P)", "helper that stands in a pocket while the leg is glued; not part of the shelf"),
        ("Rail (R)", "flat piece in the pockets running front to back; it carries the slats"),
        ("Slat (S)", "flat piece on the rails running left to right; this is where shoes stand"),
        ("Back brace (K)", "piece on edge, screwed to the outside of the back legs"),
        ("Edge strip", f"the {fmt(2 * sh.t)} mm at front and back that stays free of slats"),
    ])

    g.heading(2, "3. Cut list")
    g.table(["Code", "Part", "Length (mm)", "Qty", "IDs"],
            [(c, n_, fmt(l_, 2), q, ids) for c, n_, l_, q, ids in cl])
    g.bullet(f"Total length of all parts: **{fmt(total / 1000, 2)} m**.")
    g.bullet(f"Boards to buy ({fmt(p.stock)} mm each): **{len(boards)}** ({fmt(bought / 1000, 2)} m), "
      f"offcut, {'trim ' if p.trim else ''}and kerf about {fmt(waste / 1000, 2)} m.")
    g.bullet(f"Rails are cut {fmt(p.fit)} mm shorter than the pocket ({fmt(sh.rail_nom)} mm) so they slide in.")
    if sh.diag:
        d = sh.diag
        g.bullet(f"Diagonal brace: both ends cut parallel at **{fmt(math.degrees(abs(d['theta'])))} degrees** off square, "
          f"distance between the cuts along the edge **{fmt(d['L'], 1)} mm**; buy for {fmt(d['stock_len'], 1)} mm.")
    figure("14_cutting_plan", "Cutting plan")

    g.heading(3, "Spacers: cut and check these first")
    add_spacers(g, sh, plan, figure)

    g.heading(3, "Cutting order for the circular saw")
    add_cutting_order(g, plan.board_pieces(), width=sh.w, thickness=sh.t, kerf=p.kerf, angles=bool(sh.diag),
                      cut_first=sh.cut_first,
                      after_first="**Stop here and check the spacers**, as described above. Go on when they are all good."
                      if sh.spacers else "",
                      suggestions=lambda guide: add_suggestions(guide, suggestions),
                      first=f"Cut {fmt(p.trim)} mm off one end of every board to get a clean square end. The plan has room for this cut."
                      if p.trim else "Check that one end of every board is square. The plan has no allowance for trimming it: "
                      "the free length in the cutting plan is what each board can spare.")
    if any(plan.free(board) < 1e-6 for board in boards):
        g.text("On a board with nothing free, the last piece already has its length and needs no cut.")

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
    g.heading(2, "4. Hardware and glue")
    g.table(["Item", "Qty", "Used for"], [
        *screw_rows,
        ("Wall anchor (tip-over protection)", scr["anchors"], "top of the outer back legs"),
        ("PVA wood glue, D3", f"about {fmt(glue_g, 0)} g", "legs and rail pockets (one small bottle)"),
        ("Packing tape", "1 roll", "wrap the spacers so they do not stick, and adjust their thickness"),
        (f"Clamps (G or F, opening {fmt(2 * sh.t + 20)} mm or more)", 4 * max(1, p.spacer_sets),
         "two on each block; 4 for each leg you glue at the same time, and move them along"),
    ])
    g.text("Pilot holes 2.5 to 3 mm for every screw, countersink the heads. Slats are screwed, never glued, "
      "so the wood can move.")

    g.heading(2, "5. Checks")
    g.bullet(f"**Slat sag**, {fmt(p.load)} kg per level, span {fmt(sh.span)} mm: about {fmt(d_nc, 2)} mm, "
      f"after years of creep about {fmt(d_c, 2)} mm (limit L/300 = {fmt(lim, 1)} mm).")
    if sh.m > 0:
        d0 = sh.sag(sh.W - sh.w)
        g.bullet(f"Without the centre legs the span would be {fmt(sh.W - sh.w)} mm: {fmt(d0[0], 2)} mm, "
          f"{fmt(d0[1], 2)} mm after creep.")
    parts = sh.load_limits()
    g.bullet(f"**Estimated maximum load**: {load_note(sh)} The {min(parts, key=parts.get)} are the weakest part.")
    g.bullet(f"One heavy object in the middle of a single slat: at most about {fmt(sh.max_slat_load)} kg. "
      "Put heavy things across several slats and close to the legs.")
    g.bullet(f"**Tipping**: with the load centred, the shelf tips at about {fmt(tilt, 0)} degrees. "
      "Fix it to the wall anyway.")
    g.bullet(f"**Robot**: clearance {fmt(sh.robot)} mm under the rails, free gap between legs {fmt(sh.bay)} mm.")
    g.text("The maximum load is a calculation, not a test. It counts on sound softwood without large knots, legs glued as "
      "described here, and wall anchors. It includes a safety margin for a load that stays for years.")

    g.heading(2, "6. Views")
    g.heading(3, "6.1 Front view")
    figure("01_front", "Front view")
    g.heading(3, "6.2 Side view")
    g.text(f"Dark screws are 4x{sh.block_screw}, coral screws {coral}, dashed lines are hidden slat screws.")
    figure("02_side", "Side view")
    g.heading(3, "6.3 Rear view")
    figure("03_rear", "Rear view")
    g.heading(3, "6.4 Top view")
    figure("04_top", "Top view")
    g.heading(3, "6.5 Exploded view with part IDs")
    g.text("Write the ID of every part in pencil on the piece right after cutting it.")
    figure("05_exploded", "Exploded view")
    g.heading(3, "6.6 Leg detail")
    figure("06_leg_detail", "Leg detail")
    g.heading(3, "6.7 Leg marking sheet")
    figure("07_leg_marking", "Leg marking sheet")
    mrows = []
    for bi, (name, z0, z1) in enumerate(sh.blocks):
        mrows.append((name, fmt(z0), fmt(z1), fmt(z1 - z0), ", ".join(fmt(z0 + o) for o in block_screws(z1 - z0))))
    g.table(["Block", "From z", "To z", "Length", "Screw heights z"], mrows)
    skipped = sh.skipped_screws()
    if skipped:
        g.text("**Leave out where the back brace sits**: "
          + "; ".join(f"z {fmt(z)} on {', '.join(ids)}" for z, ids in skipped)
          + ". The brace covers these spots and its own screws go there. The hardware list already leaves them out.")
    g.text(f"**Story stick**: mark all these heights once on a spare piece of {sh.profile} and transfer them to every leg "
      "with a square.")

    g.heading(2, "7. Glue and clamping guide for the legs")
    figure("08_glue_steps", "Glue-up steps")
    figure("09_clamp_end_view", "Clamping on the bench edge")
    nb = len(sh.blocks)
    g.text("**Before you start**")
    g.step("Sight along each long piece and pick the straight edge; put the best face up. All legs are identical.")
    g.step("Mark the heights from the marking sheet on the long piece, one line at each block end.")
    g.step(f"Take {sh.n} checked spacers for each leg, still in their packing tape (see section 3).")
    g.step("Work at 10 degrees or warmer. Keep a damp cloth ready.")
    g.text("**Steps**")
    g.step("**Dry fit.** Lay the long piece flat, put the blocks on it, and stand a spacer on its end in every pocket, "
      f"with its {fmt(sh.w, 2)} mm side across the leg. Nothing may be loose or "
      "stand proud. Fix problems now.")
    g.step("**Glue.** Run a thin zig-zag bead of PVA D3 on the long piece in the block zones only. Spread it with a "
      "stick to a thin even film up to the edges. No glue in the pockets. Work block by block; the open time is "
      "about 5 to 10 minutes.")
    g.step("**Assemble.** Put the blocks on, slide each one tight against its spacers, and align the edges flush with "
      "the long piece. Check with a square.")
    g.step("**Clamp.** Let the leg lie along the bench edge so its width overhangs by 30 mm; the clamps grip the "
      f"overhang (see the end view). Two clamps per block, near the block ends, so {2 * nb} clamp positions per "
      "leg; with 4 clamps you move them along.")
    g.step("**Screw.** Drill 2.5 to 3 mm pilot holes from the outside of the long piece, countersink, and drive the "
      f"4x{sh.block_screw} screws in a zig-zag, starting at the block ends"
      + (", except where the marking sheet leaves one out for the back brace" if sh.skipped_screws() else "")
      + ". The screws are a second clamp that stays in the wood.")
    g.step("**Wipe.** After about 10 minutes the squeeze-out turns into rubbery beads: scrape it off with a chisel "
      "or damp cloth. Dried glue in the pockets stops the rails from sliding in.")
    g.step("**Wait.** Keep the clamps on for at least 30 to 45 minutes. Pull the spacers while the glue is still "
      "soft or after the clamps come off. Leave the leg for 24 hours before it carries load.")
    g.step("**Check.** A rail offcut must slide into every pocket with light friction. If it is tight, take off "
      "0.2 mm with a scraper or sandpaper; do not force it.")
    g.text(f"**Common mistakes**: glue in the pockets, blocks not tight to the spacers, screws too long (a 4x{sh.block_screw} screw "
      f"must not come out of a {fmt(2 * sh.t, 2)} mm stack), and blocks put on the wrong face of the long piece.")

    g.heading(2, "8. Mounting strategy")
    figure("13_flow", "Assembly sequence")
    g.text("**Stage 0. Prepare.** Cut everything in the order of section 3 so equal parts are identical, write the IDs on the "
      "parts, ease all edges (2 mm chamfer on slat tops and leg corners, small chamfer on the feet), and dry-fit "
      "a frame before gluing.")
    g.text("**Stage 1. Glue the legs.** See section 7. Build all legs the same way.")
    g.text(f"**Stage 2. Side frames.** Lay two legs flat facing each other, put glue on the top and bottom faces of "
      f"the rail ends only, push the rails into the pockets and add one 4x{sh.rail_screw} screw into every rail end. "
      f"Measure the two diagonals ({fmt(math.hypot(sh.D, sh.H))} mm nominal) and equalise them to within 2 mm. "
      f"You build {sh.ncol} identical frames.")
    figure("10_stage_frame", "Side frame")
    g.text("**Stage 3. Stand up and tie.** Stand the frames upright with a spacer stick between them "
      f"({fmt(sh.bay)} mm). Screw the front and back slat of the lowest and the highest level first; they hold "
      "everything square. Then fill the other slats level by level with the gap gauge, two "
      f"4x{sh.block_screw} screws per rail "
      "crossing. Measure the diagonals once more.")
    figure("11_stage_stand", "Standing frames")
    marks = ", ".join(fmt(d, 1) for d in sh.slat_d)
    g.text("**These helpers are not in the cut list.** Use a leftover as the spacer stick, or mark the places of the legs on the "
           "first slats."
           + (f" Do not saw a gap gauge of {fmt(sh.gap, 2)} mm: a slice that thin cannot be clamped. Use something of that "
              f"thickness, or mark the front edge of every slat on the rails, at {marks} mm from the front of the shelf."
              if 0 < sh.gap < 100 else ""))
    figure("12_stage_gauge", "Slat gauges")
    g.text("**Stage 4. Finish.** Screw the back brace on while the shelf is square. Fit the wall anchors, oil or wax "
      "the wood, and put the rear weight low on the bottom level. Wait a full day before loading it.")

    g.heading(2, "9. Checklist")
    for item in ["All parts cut and labelled with their ID",
                 "Spacers checked: thickness, square ends and test pocket",
                 "Pencil marks on all legs from the story stick",
                 "Legs glued, screwed and cured; spacer test passed in every pocket",
                 f"{sh.ncol} side frames square (diagonals equal)",
                 "Frames tied with the end slats, shelf square",
                 "All slats screwed, gaps even",
                 "Back brace on, wall anchors fitted",
                 "Edges eased, finish applied"]:
        g.check(f"{item}")
    return g


