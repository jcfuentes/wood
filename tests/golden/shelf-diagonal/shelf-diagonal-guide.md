# Shoe shelf with laminated 20x50 legs: build guide

> Keep this file and the `.svg` files in the same folder so the images show up.

**Shoe shelf model 1.7**

Generated for a shelf of **1500 mm wide, 320 mm deep and 1030 mm high** with **4 levels**, built from one stock profile of **20 x 50 mm** (boards of 2400 mm). You need **21 boards**. All dimensions in mm.

**Estimated maximum load**: about 110 kg per level, 440 kg on the whole shelf, standing still and spread evenly. Do not sit or stand on it. Section 5 has the details.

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
| Width (left to right) | 1500 mm |
| Depth (front to back) | 320 mm |
| Levels | 4 |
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
| Back brace | diagonal |
| Design name | shelf-diagonal |
| Drawings | separate files |

To generate this guide again, or to change a value:

```
python3 src/shoe_shelf.py -w 1500 -d 320 -n 4 --clear 250 --robot 120 --thickness 20 --stock-width 50 --robot-height 100 --slat-gap 10 --max-span 600 --stock 2400 --kerf 3 --trim 10 --fit 1 --load 15 --spacer-sets 1 --limit 30 --diagonal --name shelf-diagonal
```

**Derived dimensions**

| Item | Value |
|---|---|
| Outside size (width x depth x height) | 1500 x 320 x 1030 |
| Clear height between levels | 250 |
| Level surface heights | 160, 450, 740, 1030 |
| Rail pockets (underside to top) | 120-140; 410-430; 700-720; 990-1010 |
| Leg columns (front and back) | 4 (2 centre pair(s)), rail span 483.3 |
| Free gap between legs | 433.3 |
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
| P | Spacer (a helper, not part of the shelf) | 120 | 4 | P1 ... P4 |
| L | Leg, long piece | 1030 | 8 | L1 ... L8 |
| BL | Ledge block (floor to lowest pocket) | 120 | 8 | L1.0 ... L8.0 |
| BM | Block between rails | 270 | 24 | L1.1 ... L8.3 |
| R | Rail | 279 | 16 | R1.1 ... R4.4 |
| S | Slat | 1500 | 16 | S1.1 ... S4.4 |
| K | Diagonal back brace | 1627.56 | 1 | K |

- Total length of all parts: **46.25 m**.
- Boards to buy (2400 mm each): **21** (50.4 m), offcut, trim and kerf about 4.15 m.
- Rails are cut 1 mm shorter than the pocket (280 mm) so they slide in.
- Diagonal brace: both ends cut parallel at **21.1 degrees** off square, distance between the cuts along the edge **1608.2 mm**; buy for 1627.6 mm.

![Cutting plan](shelf-diagonal-14_cutting_plan.svg)

### Spacers: cut and check these first

A spacer stands in a pocket and holds it open while the leg is glued, where a rail goes later. One leg needs **4**, one in each pocket, and they stay in until the clamps come off. The top pocket is open above, so its spacer is mainly a spare.

**Cut 4 (one set), 120 mm long, before everything else.** To glue more legs at the same time, generate the guide again with more spacer sets (`--spacer-sets`).

> **Never saw a thin slice**
>
> - The 20 mm that matters is the thickness of the board, so you only cut the length. The spacer then stands on its end.
> - A slice that thin cannot be clamped, and a loose piece can be thrown back at you.
> - Test whether your clamps hold 120 mm in the jig. The cutting order below says how, and what to do if they do not. The length of a spacer does not have to be exact, so a hand saw is fine.

![Spacer check](shelf-diagonal-15_spacer_check.svg)

**Check every spacer before you cut the rest**

- [ ] Number the spacers P1 to P4 and sand off splinters, on the edges only.
- [ ] Wrap each one in one layer of packing tape, so glue does not bond it. This adds about 0.1 mm of thickness.
- [ ] Measure the thickness of the boards for the rails (boards 1, 2, 3, 4, 5, 6) in a few places, with a caliper if you have one. Remember the thickest.
- [ ] Each spacer, wrapped in packing tape, is as thick as that board or at most 0.2 mm thicker, at both ends. Too thin: add a layer of tape. Too thick: cut a new one from the thickest of those boards.
- [ ] Lay the spacers and that board flat, side by side, with a straight edge across them. The spacers are all level, the board is level with them or a hair lower, and nothing rocks.
- [ ] Stand each spacer on its end next to a square. It stands upright without rocking.
- [ ] Make a test pocket: push two pieces with square ends tight against the spacer and clamp them to the bench. Pull the spacer out and push the end of the thickest board or a rail in. It must slide in with light friction, without force and without rattling.

### Cutting order for the circular saw

For a hand circular saw in a crosscut jig, such as the Kreg Crosscut Station KMA4100. Set the length once, cut every piece of that length from all the boards, and only then set the next length. This design needs **6 settings**, the 120 mm pieces first and then the longest.

| Setting | Length (mm) | Pieces | From boards |
|---|---|---|---|
| 1 | **120** | 12 | 1, 14, 15, 16 |
| 2 | **1627.56** | 1 | 1 |
| 3 | **1500** | 16 | 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17 |
| 4 | **1030** | 8 | 18, 19, 20, 21 |
| 5 | **279** | 16 | 1, 2, 3, 4, 5, 6 |
| 6 | **270** | 24 | 6, 7, 8, 9, 10, 11, 12, 13, 14 |

> **Fewer settings are possible**
>
> - **5 instead of 6 settings** (120, 1627.56, 1500, 1030, 270 mm): depth 311 instead of 320 mm (`--depth 311`). Outside size 1500 × 311 × 1030 mm, 21 boards.
> - **5 instead of 6 settings** (120, 1634.74, 1500, 1057, 279 mm): clear height between levels 259 instead of 250 mm (`--clear 259`). Outside size 1500 × 320 × 1057 mm, 21 boards.

To use one of these, generate the guide again with that size. Everything else is recalculated.

**How this is calculated**

Your computer works this out with ordinary arithmetic when it makes the guide:

1. **Measure.** Make one size 1 mm larger, calculate the design again, and see which lengths move and by how much.
2. **Find matches.** From that, calculate which change makes two different lengths equal: the difference between the lengths, divided by the difference in how fast they grow.
3. **Rebuild and check.** Calculate the complete design with that change. Drop it if a size moves by more than 30 mm, if it cannot be built, if it gives a new warning, or if it needs more settings.
4. **Repeat.** Start again from the designs that are left, up to 4 rounds, to find combinations. Then show those that need the fewest settings.

In this design: change the depth from 320 to 311 mm, and the parts of 279 and 270 mm all become 270 mm. They then share one setting.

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

> **Short pieces: setting 1 (120 mm)**
>
> - **Test the clamp first.** With the saw unplugged or its battery out, clamp a piece of this length in the jig and push it hard with your hand. Use the jig only if it does not move. Kreg says not to cut pieces that are too small to be securely held or clamped, and gives no smallest length.
> - **If it moves, or the clamp cannot reach it, leave the jig.** The easiest way is a hand saw, in a mitre box if the board fits. With the circular saw: clamp only the long part of the board, let the short piece stick out over the edge of the bench, run the saw along a square clamped to the long part, and let the piece drop.
> - **Never hold a short piece with your hand**, and use no stop when the piece must drop: it would be pinched between the stop and the blade.

[Cutting hints: short pieces, straight cuts and clean edges, with drawings](cutting-hints.html)

**Setting 1: 120 mm** (12 pieces)

- [ ] Board 1: L1.0
- [ ] Board 14: L2.0, L3.0
- [ ] Board 15: L4.0, L5.0, L6.0, L7.0, L8.0, P1, P2
- [ ] Board 16: P3, P4

**Stop here and check the spacers**, as described above. Go on when they are all good.

**Setting 2: 1627.56 mm** (1 piece)

- [ ] Board 1: K

**Setting 3: 1500 mm** (16 pieces)

- [ ] Board 2: S1.1
- [ ] Board 3: S1.2
- [ ] Board 4: S1.3
- [ ] Board 5: S1.4
- [ ] Board 6: S2.1
- [ ] Board 7: S2.2
- [ ] Board 8: S2.3
- [ ] Board 9: S2.4
- [ ] Board 10: S3.1
- [ ] Board 11: S3.2
- [ ] Board 12: S3.3
- [ ] Board 13: S3.4
- [ ] Board 14: S4.1
- [ ] Board 15: S4.2
- [ ] Board 16: S4.3
- [ ] Board 17: S4.4

**Setting 4: 1030 mm** (8 pieces)

- [ ] Board 18: L1, L2
- [ ] Board 19: L3, L4
- [ ] Board 20: L5, L6
- [ ] Board 21: L7, L8

**Setting 5: 279 mm** (16 pieces)

- [ ] Board 1: R1.1, R1.2
- [ ] Board 2: R1.3, R1.4, R2.1
- [ ] Board 3: R2.2, R2.3, R2.4
- [ ] Board 4: R3.1, R3.2, R3.3
- [ ] Board 5: R3.4, R4.1, R4.2
- [ ] Board 6: R4.3, R4.4

**Setting 6: 270 mm** (24 pieces)

- [ ] Board 6: L1.1
- [ ] Board 7: L1.2, L1.3, L2.1
- [ ] Board 8: L2.2, L2.3, L3.1
- [ ] Board 9: L3.2, L3.3, L4.1
- [ ] Board 10: L4.2, L4.3, L5.1
- [ ] Board 11: L5.2, L5.3, L6.1
- [ ] Board 12: L6.2, L6.3, L7.1
- [ ] Board 13: L7.2, L7.3, L8.1
- [ ] Board 14: L8.2, L8.3

Make the angled cuts last, when every piece has its length.

## 4. Hardware and glue

| Item | Qty | Used for |
|---|---|---|
| Wood screw 4 x 35 mm, countersunk | 212 | 84 block-to-leg, 128 slat-to-rail (2 per crossing) |
| Wood screw 4 x 50 mm, countersunk | 40 | 32 rail ends, 8 back brace |
| Wall anchor (tip-over protection) | 2 | top of the outer back legs |
| PVA wood glue, D3 | about 98 g | legs and rail pockets (one small bottle) |
| Packing tape | 1 roll | wrap the spacers so they do not stick, and adjust their thickness |
| Clamps (G or F, opening 60 mm or more) | 4 | two on each block; 4 for each leg you glue at the same time, and move them along |

Pilot holes 2.5 to 3 mm for every screw, countersink the heads. Slats are screwed, never glued, so the wood can move.

## 5. Checks

- **Slat sag**, 15 kg per level, span 483.3 mm: about 0.06 mm, after years of creep about 0.12 mm (limit L/300 = 1.6 mm).
- Without the centre legs the span would be 1450 mm: 4.71 mm, 9.41 mm after creep.
- **Estimated maximum load**: about 110 kg per level, 440 kg on the whole shelf, standing still and spread evenly. Do not sit or stand on it. The rails are the weakest part.
- One heavy object in the middle of a single slat: at most about 10 kg. Put heavy things across several slats and close to the legs.
- **Tipping**: with the load centred, the shelf tips at about 17 degrees. Fix it to the wall anyway.
- **Robot**: clearance 120 mm under the rails, free gap between legs 433.3 mm.

The maximum load is a calculation, not a test. It counts on sound softwood without large knots, legs glued as described here, and wall anchors. It includes a safety margin for a load that stays for years.

## 6. Views

### 6.1 Front view

![Front view](shelf-diagonal-01_front.svg)

### 6.2 Side view

Dark screws are 4x35, coral screws 4x50, dashed lines are hidden slat screws.

![Side view](shelf-diagonal-02_side.svg)

### 6.3 Rear view

![Rear view](shelf-diagonal-03_rear.svg)

### 6.4 Top view

![Top view](shelf-diagonal-04_top.svg)

### 6.5 Exploded view with part IDs

Write the ID of every part in pencil on the piece right after cutting it.

![Exploded view](shelf-diagonal-05_exploded.svg)

### 6.6 Leg detail

![Leg detail](shelf-diagonal-06_leg_detail.svg)

### 6.7 Leg marking sheet

![Leg marking sheet](shelf-diagonal-07_leg_marking.svg)

| Block | From z | To z | Length | Screw heights z |
|---|---|---|---|---|
| ledge | 0 | 120 | 120 | 25, 95 |
| between 1-2 | 140 | 410 | 270 | 165, 275, 385 |
| between 2-3 | 430 | 700 | 270 | 455, 565, 675 |
| between 3-4 | 720 | 990 | 270 | 745, 855, 965 |

**Leave out where the back brace sits**: z 275 on L5; z 455 on L6; z 675 on L7; z 855 on L8. The brace covers these spots and its own screws go there. The hardware list already leaves them out.

**Story stick**: mark all these heights once on a spare piece of 20x50 and transfer them to every leg with a square.

## 7. Glue and clamping guide for the legs

![Glue-up steps](shelf-diagonal-08_glue_steps.svg)

![Clamping on the bench edge](shelf-diagonal-09_clamp_end_view.svg)

**Before you start**

1. Sight along each long piece and pick the straight edge; put the best face up. All legs are identical.
2. Mark the heights from the marking sheet on the long piece, one line at each block end.
3. Take 4 checked spacers for each leg, still in their packing tape (see section 3).
4. Work at 10 degrees or warmer. Keep a damp cloth ready.

**Steps**

1. **Dry fit.** Lay the long piece flat, put the blocks on it, and stand a spacer on its end in every pocket, with its 50 mm side across the leg. Nothing may be loose or stand proud. Fix problems now.
2. **Glue.** Run a thin zig-zag bead of PVA D3 on the long piece in the block zones only. Spread it with a stick to a thin even film up to the edges. No glue in the pockets. Work block by block; the open time is about 5 to 10 minutes.
3. **Assemble.** Put the blocks on, slide each one tight against its spacers, and align the edges flush with the long piece. Check with a square.
4. **Clamp.** Let the leg lie along the bench edge so its width overhangs by 30 mm; the clamps grip the overhang (see the end view). Two clamps per block, near the block ends, so 8 clamp positions per leg; with 4 clamps you move them along.
5. **Screw.** Drill 2.5 to 3 mm pilot holes from the outside of the long piece, countersink, and drive the 4x35 screws in a zig-zag, starting at the block ends, except where the marking sheet leaves one out for the back brace. The screws are a second clamp that stays in the wood.
6. **Wipe.** After about 10 minutes the squeeze-out turns into rubbery beads: scrape it off with a chisel or damp cloth. Dried glue in the pockets stops the rails from sliding in.
7. **Wait.** Keep the clamps on for at least 30 to 45 minutes. Pull the spacers while the glue is still soft or after the clamps come off. Leave the leg for 24 hours before it carries load.
8. **Check.** A rail offcut must slide into every pocket with light friction. If it is tight, take off 0.2 mm with a scraper or sandpaper; do not force it.

**Common mistakes**: glue in the pockets, blocks not tight to the spacers, screws too long (a 4x35 screw must not come out of a 40 mm stack), and blocks put on the wrong face of the long piece.

## 8. Mounting strategy

![Assembly sequence](shelf-diagonal-13_flow.svg)

**Stage 0. Prepare.** Cut everything in the order of section 3 so equal parts are identical, write the IDs on the parts, ease all edges (2 mm chamfer on slat tops and leg corners, small chamfer on the feet), and dry-fit a frame before gluing.

**Stage 1. Glue the legs.** See section 7. Build all legs the same way.

**Stage 2. Side frames.** Lay two legs flat facing each other, put glue on the top and bottom faces of the rail ends only, push the rails into the pockets and add one 4x50 screw into every rail end. Measure the two diagonals (1078.6 mm nominal) and equalise them to within 2 mm. You build 4 identical frames.

![Side frame](shelf-diagonal-10_stage_frame.svg)

**Stage 3. Stand up and tie.** Stand the frames upright with a spacer stick between them (433.3 mm). Screw the front and back slat of the lowest and the highest level first; they hold everything square. Then fill the other slats level by level with the gap gauge, two 4x35 screws per rail crossing. Measure the diagonals once more.

![Standing frames](shelf-diagonal-11_stage_stand.svg)

**These helpers are not in the cut list.** Use a leftover as the spacer stick, or mark the places of the legs on the first slats. Do not saw a gap gauge of 13.33 mm: a slice that thin cannot be clamped. Use something of that thickness, or mark the front edge of every slat on the rails, at 40, 103.3, 166.7, 230 mm from the front of the shelf.

![Slat gauges](shelf-diagonal-12_stage_gauge.svg)

**Stage 4. Finish.** Screw the back brace on while the shelf is square. Fit the wall anchors, oil or wax the wood, and put the rear weight low on the bottom level. Wait a full day before loading it.

## 9. Checklist

- [ ] All parts cut and labelled with their ID
- [ ] Spacers checked: thickness, square ends and test pocket
- [ ] Pencil marks on all legs from the story stick
- [ ] Legs glued, screwed and cured; spacer test passed in every pocket
- [ ] 4 side frames square (diagonals equal)
- [ ] Frames tied with the end slats, shelf square
- [ ] All slats screwed, gaps even
- [ ] Back brace on, wall anchors fitted
- [ ] Edges eased, finish applied
