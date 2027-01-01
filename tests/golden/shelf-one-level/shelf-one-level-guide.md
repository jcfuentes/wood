# Shoe shelf with laminated 20x50 legs: build guide

> Keep this file and the `.svg` files in the same folder so the images show up.

**Shoe shelf model 1.7**

Generated for a shelf of **500 mm wide, 320 mm deep and 160 mm high** with **1 levels**, built from one stock profile of **20 x 50 mm** (boards of 2400 mm). You need **2 boards**. All dimensions in mm.

**Estimated maximum load**: about 85 kg per level, standing still and spread evenly. Do not sit or stand on it. Section 5 has the details.

**Contents**

- [1. Parameters and derived dimensions](#1-parameters-and-derived-dimensions)
- [2. Part names](#2-part-names)
- [3. Cut list](#3-cut-list)
  - [Spacers: cut and check these first](#spacers-cut-and-check-these-first)
  - [Cutting order for the circular saw](#cutting-order-for-the-circular-saw)
- [4. Hardware and glue](#4-hardware-and-glue)
- [5. Checks](#5-checks)
- [6. Views](#6-views)
  - [6.1 Front view](#61-front-view)
  - [6.2 Side view](#62-side-view)
  - [6.3 Rear view](#63-rear-view)
  - [6.4 Top view](#64-top-view)
  - [6.5 Exploded view with part IDs](#65-exploded-view-with-part-ids)
  - [6.6 Leg detail](#66-leg-detail)
  - [6.7 Leg marking sheet](#67-leg-marking-sheet)
- [7. Glue and clamping guide for the legs](#7-glue-and-clamping-guide-for-the-legs)
- [8. Mounting strategy](#8-mounting-strategy)
- [9. Checklist](#9-checklist)

## 1. Parameters and derived dimensions

**Parameters given to the script**

| Parameter | Value |
|---|---|
| Width (left to right) | 500 mm |
| Depth (front to back) | 320 mm |
| Levels | 1 |
| Clear height between levels | 250 mm (the total height is derived) |
| Robot clearance (floor to rail underside) | 120 mm |
| Robot vacuum height | 100 mm |
| Stock thickness | 20 mm |
| Stock width | 50 mm |
| Minimum gap between slats | 10 mm |
| Maximum span between rails | 600 mm |
| Stock board length | 2400 mm |
| Saw kerf | 3 mm |
| End trim | 10 mm |
| Rail fit tolerance | 1 mm |
| Spacer sets | 1 |
| Load for the sag check | 15 kg per level |
| Largest size change for fewer saw settings | 30 mm |
| Back brace | none |
| Design name | shelf-one-level |
| Drawings | separate files |

To generate this guide again, or to change a value:

```
python3 src/shoe_shelf.py -w 500 -d 320 -n 1 --clear 250 --robot 120 --thickness 20 --stock-width 50 --robot-height 100 --slat-gap 10 --max-span 600 --stock 2400 --kerf 3 --trim 10 --fit 1 --load 15 --spacer-sets 1 --limit 30 --no-brace --name shelf-one-level
```

**Derived dimensions**

| Item | Value |
|---|---|
| Outside size (width x depth x height) | 500 x 320 x 160 |
| Clear height between levels | n/a |
| Level surface heights | 160 |
| Rail pockets (underside to top) | 120-140 |
| Leg columns (front and back) | 2 (0 centre pair(s)), rail span 450 |
| Free gap between legs | 400 |
| Slats per level | 4, real gap 13.33 |
| Edge strips (no slats) | 40 each, front and back |
| Rail length | 279 (pocket 280 minus fit) |

## 2. Part names

| Name | What it is |
|---|---|
| Leg (L) | one long 20x50 piece, full height, plus glued blocks |
| Ledge block (BL) | block from the floor up to the lowest pocket; it carries the lowest rail |
| Block between rails (BM) | block between two pockets |
| Pocket | the 20 mm gap between two blocks, kept open by a spacer during gluing |
| Spacer (P) | helper that stands in a pocket while the leg is glued; not part of the shelf |
| Rail (R) | flat piece in the pockets running front to back; it carries the slats |
| Slat (S) | flat piece on the rails running left to right; this is where shoes stand |
| Back brace (K) | piece on edge, screwed to the outside of the back legs |
| Edge strip | the 40 mm at front and back that stays free of slats |

## 3. Cut list

| Code | Part | Length (mm) | Qty | IDs |
|---|---|---|---|---|
| P | Spacer (a helper, not part of the shelf) | 120 | 1 | P1 |
| L | Leg, long piece | 160 | 4 | L1 ... L4 |
| BL | Ledge block (floor to lowest pocket) | 120 | 4 | L1.0 ... L4.0 |
| R | Rail | 279 | 2 | R1.1 ... R1.2 |
| S | Slat | 500 | 4 | S1.1 ... S1.4 |

- Total length of all parts: **3.8 m**.
- Boards to buy (2400 mm each): **2** (4.8 m), offcut, trim and kerf about 1 m.
- Rails are cut 1 mm shorter than the pocket (280 mm) so they slide in.

![Cutting plan](shelf-one-level-14_cutting_plan.svg)

### Spacers: cut and check these first

A spacer stands in a pocket and holds it open while the leg is glued, where a rail goes later. One leg needs **1**, one in each pocket, and they stay in until the clamps come off. The top pocket is open above, so its spacer is mainly a spare.

**Cut 1 (one set), 120 mm long, before everything else.** To glue more legs at the same time, generate the guide again with more spacer sets (`--spacer-sets`).

> **Never saw a thin slice**
>
> - The 20 mm that matters is the thickness of the board, so you only cut the length. The spacer then stands on its end.
> - A slice that thin cannot be clamped, and a loose piece can be thrown back at you.
> - Test whether your clamps hold 120 mm in the jig. The cutting order below says how, and what to do if they do not. The length of a spacer does not have to be exact, so a hand saw is fine.

![Spacer check](shelf-one-level-15_spacer_check.svg)

**Check every spacer before you cut the rest**

- [ ] Number the spacers and sand off splinters, on the edges only.
- [ ] Wrap each one in one layer of packing tape, so glue does not bond it. This adds about 0.1 mm of thickness.
- [ ] Measure the thickness of the boards for the rails (boards 1, 2) in a few places, with a caliper if you have one. Remember the thickest.
- [ ] Each spacer, wrapped in packing tape, is as thick as that board or at most 0.2 mm thicker, at both ends. Too thin: add a layer of tape. Too thick: cut a new one from the thickest of those boards.
- [ ] Lay the spacers and that board flat, side by side, with a straight edge across them. The spacers are all level, the board is level with them or a hair lower, and nothing rocks.
- [ ] Stand each spacer on its end next to a square. It stands upright without rocking.
- [ ] Make a test pocket: push two pieces with square ends tight against the spacer and clamp them to the bench. Pull the spacer out and push the end of the thickest board or a rail in. It must slide in with light friction, without force and without rattling.

### Cutting order for the circular saw

For a hand circular saw in a crosscut jig, such as the Kreg Crosscut Station KMA4100. Set the length once, cut every piece of that length from all the boards, and only then set the next length. This design needs **4 settings**, the 120 mm pieces first and then the longest.

| Setting | Length (mm) | Pieces | From boards |
|---|---|---|---|
| 1 | **120** | 5 | 2 |
| 2 | **500** | 4 | 1 |
| 3 | **279** | 2 | 1, 2 |
| 4 | **160** | 4 | 2 |

> **Fewer settings are not possible within 30 mm**
>
> - The script tried other values for the width, depth and robot clearance, up to 30 mm more or less for each. It found no design with fewer than 4 settings that can be built without a new warning.
> - To look further, generate the guide again with a larger limit (`--limit`, or "Largest size change" on the browser page).

**How this is calculated**

Your computer works this out with ordinary arithmetic when it makes the guide:

1. **Measure.** Make one size 1 mm larger, calculate the design again, and see which lengths move and by how much.
2. **Find matches.** From that, calculate which change makes two different lengths equal: the difference between the lengths, divided by the difference in how fast they grow.
3. **Rebuild and check.** Calculate the complete design with that change. Drop it if a size moves by more than 30 mm, if it cannot be built, if it gives a new warning, or if it needs more settings.
4. **Repeat.** Start again from the designs that are left, up to 4 rounds, to find combinations. Then show those that need the fewest settings.

[The full explanation, with a drawing and the limits](fewer-settings.html)

[Kreg Crosscut Station KMA4100](https://www.kregtool.com/de/produkte/saegesysteme/fuer-handkreissaegen/mobile-kappstation/KMA4100.html)

**Before the first cut**

1. Number the boards as in the cutting plan. The numbers under the pieces there are the settings below.
2. Cut 10 mm off one end of every board to get a clean square end. The plan has room for this cut.
3. The Kreg manual shows no length stop, so clamp a straight block to the bench, or to a long board fixed in line with the jig, as the stop. Support long pieces along their whole length.

**At every setting**

1. Measure from the stop to the **near** side of the saw's 3 mm cut line, so the sawdust comes off the rest of the board and not off your piece.
2. Push the square end of the board against the stop, clamp the board on both sides of the cut, and saw. Let the blade stop before you lift the saw.
3. Measure the first piece. Correct the stop if needed before you cut the others.
4. Write the name on each piece straight away. Push the fresh end of the board against the stop for the next one.
5. Put the rest of the board aside for the later settings. Do not cut a piece of a later setting early.

> **Short pieces: settings 1 (120 mm), 4 (160 mm)**
>
> - **Test the clamp first.** With the saw unplugged or its battery out, clamp a piece of this length in the jig and push it hard with your hand. Use the jig only if it does not move. Kreg says not to cut pieces that are too small to be securely held or clamped, and gives no smallest length.
> - **If it moves, or the clamp cannot reach it, leave the jig.** The easiest way is a hand saw, in a mitre box if the board fits. With the circular saw: clamp only the long part of the board, let the short piece stick out over the edge of the bench, run the saw along a square clamped to the long part, and let the piece drop.
> - **Never hold a short piece with your hand**, and use no stop when the piece must drop: it would be pinched between the stop and the blade.

[Cutting hints: short pieces, straight cuts and clean edges, with drawings](cutting-hints.html)

**Setting 1: 120 mm** (5 pieces)

- [ ] Board 2: L1.0, L2.0, L3.0, L4.0, P1

**Stop here and check the spacers**, as described above. Go on when they are all good.

**Setting 2: 500 mm** (4 pieces)

- [ ] Board 1: S1.1, S1.2, S1.3, S1.4

**Setting 3: 279 mm** (2 pieces)

- [ ] Board 1: R1.1
- [ ] Board 2: R1.2

**Setting 4: 160 mm** (4 pieces)

- [ ] Board 2: L1, L2, L3, L4

## 4. Hardware and glue

| Item | Qty | Used for |
|---|---|---|
| Wood screw 4 x 35 mm, countersunk | 24 | 8 block-to-leg, 16 slat-to-rail (2 per crossing) |
| Wood screw 4 x 50 mm, countersunk | 4 | 4 rail ends |
| Wall anchor (tip-over protection) | 2 | top of the outer back legs |
| PVA wood glue, D3 | about 7 g | legs and rail pockets (one small bottle) |
| Packing tape | 1 roll | wrap the spacers so they do not stick, and adjust their thickness |
| Clamps (G or F, opening 60 mm or more) | 4 | two on each block; 4 for each leg you glue at the same time, and move them along |

Pilot holes 2.5 to 3 mm for every screw, countersink the heads. Slats are screwed, never glued, so the wood can move.

## 5. Checks

- **Slat sag**, 15 kg per level, span 450 mm: about 0.13 mm, after years of creep about 0.26 mm (limit L/300 = 1.5 mm).
- **Estimated maximum load**: about 85 kg per level, standing still and spread evenly. Do not sit or stand on it. The slats are the weakest part.
- One heavy object in the middle of a single slat: at most about 10 kg. Put heavy things across several slats and close to the legs.
- **Tipping**: with the load centred, the shelf tips at about 63 degrees. Fix it to the wall anyway.
- **Robot**: clearance 120 mm under the rails, free gap between legs 400 mm.

The maximum load is a calculation, not a test. It counts on sound softwood without large knots, legs glued as described here, and wall anchors. It includes a safety margin for a load that stays for years.

## 6. Views

### 6.1 Front view

![Front view](shelf-one-level-01_front.svg)

### 6.2 Side view

Dark screws are 4x35, coral screws 4x50, dashed lines are hidden slat screws.

![Side view](shelf-one-level-02_side.svg)

### 6.3 Rear view

![Rear view](shelf-one-level-03_rear.svg)

### 6.4 Top view

![Top view](shelf-one-level-04_top.svg)

### 6.5 Exploded view with part IDs

Write the ID of every part in pencil on the piece right after cutting it.

![Exploded view](shelf-one-level-05_exploded.svg)

### 6.6 Leg detail

![Leg detail](shelf-one-level-06_leg_detail.svg)

### 6.7 Leg marking sheet

![Leg marking sheet](shelf-one-level-07_leg_marking.svg)

| Block | From z | To z | Length | Screw heights z |
|---|---|---|---|---|
| ledge | 0 | 120 | 120 | 25, 95 |

**Story stick**: mark all these heights once on a spare piece of 20x50 and transfer them to every leg with a square.

## 7. Glue and clamping guide for the legs

![Glue-up steps](shelf-one-level-08_glue_steps.svg)

![Clamping on the bench edge](shelf-one-level-09_clamp_end_view.svg)

**Before you start**

1. Sight along each long piece and pick the straight edge; put the best face up. All legs are identical.
2. Mark the heights from the marking sheet on the long piece, one line at each block end.
3. Take 1 checked spacers for each leg, still in their packing tape (see section 3).
4. Work at 10 degrees or warmer. Keep a damp cloth ready.

**Steps**

1. **Dry fit.** Lay the long piece flat, put the blocks on it, and stand a spacer on its end in every pocket, with its 50 mm side across the leg. Nothing may be loose or stand proud. Fix problems now.
2. **Glue.** Run a thin zig-zag bead of PVA D3 on the long piece in the block zones only. Spread it with a stick to a thin even film up to the edges. No glue in the pockets. Work block by block; the open time is about 5 to 10 minutes.
3. **Assemble.** Put the blocks on, slide each one tight against its spacers, and align the edges flush with the long piece. Check with a square.
4. **Clamp.** Let the leg lie along the bench edge so its width overhangs by 30 mm; the clamps grip the overhang (see the end view). Two clamps per block, near the block ends, so 2 clamp positions per leg; with 4 clamps you move them along.
5. **Screw.** Drill 2.5 to 3 mm pilot holes from the outside of the long piece, countersink, and drive the 4x35 screws in a zig-zag, starting at the block ends. The screws are a second clamp that stays in the wood.
6. **Wipe.** After about 10 minutes the squeeze-out turns into rubbery beads: scrape it off with a chisel or damp cloth. Dried glue in the pockets stops the rails from sliding in.
7. **Wait.** Keep the clamps on for at least 30 to 45 minutes. Pull the spacers while the glue is still soft or after the clamps come off. Leave the leg for 24 hours before it carries load.
8. **Check.** A rail offcut must slide into every pocket with light friction. If it is tight, take off 0.2 mm with a scraper or sandpaper; do not force it.

**Common mistakes**: glue in the pockets, blocks not tight to the spacers, screws too long (a 4x35 screw must not come out of a 40 mm stack), and blocks put on the wrong face of the long piece.

## 8. Mounting strategy

![Assembly sequence](shelf-one-level-13_flow.svg)

**Stage 0. Prepare.** Cut everything in the order of section 3 so equal parts are identical, write the IDs on the parts, ease all edges (2 mm chamfer on slat tops and leg corners, small chamfer on the feet), and dry-fit a frame before gluing.

**Stage 1. Glue the legs.** See section 7. Build all legs the same way.

**Stage 2. Side frames.** Lay two legs flat facing each other, put glue on the top and bottom faces of the rail ends only, push the rails into the pockets and add one 4x50 screw into every rail end. Measure the two diagonals (357.8 mm nominal) and equalise them to within 2 mm. You build 2 identical frames.

![Side frame](shelf-one-level-10_stage_frame.svg)

**Stage 3. Stand up and tie.** Stand the frames upright with a spacer stick between them (400 mm). Screw the front and back slat of the lowest and the highest level first; they hold everything square. Then fill the other slats level by level with the gap gauge, two 4x35 screws per rail crossing. Measure the diagonals once more.

![Standing frames](shelf-one-level-11_stage_stand.svg)

**These helpers are not in the cut list.** Use a leftover as the spacer stick, or mark the places of the legs on the first slats. Do not saw a gap gauge of 13.33 mm: a slice that thin cannot be clamped. Use something of that thickness, or mark the front edge of every slat on the rails, at 40, 103.3, 166.7, 230 mm from the front of the shelf.

![Slat gauges](shelf-one-level-12_stage_gauge.svg)

**Stage 4. Finish.** Screw the back brace on while the shelf is square. Fit the wall anchors, oil or wax the wood, and put the rear weight low on the bottom level. Wait a full day before loading it.

## 9. Checklist

- [ ] All parts cut and labelled with their ID
- [ ] Spacers checked: thickness, square ends and test pocket
- [ ] Pencil marks on all legs from the story stick
- [ ] Legs glued, screwed and cured; spacer test passed in every pocket
- [ ] 2 side frames square (diagonals equal)
- [ ] Frames tied with the end slats, shelf square
- [ ] All slats screwed, gaps even
- [ ] Back brace on, wall anchors fitted
- [ ] Edges eased, finish applied
