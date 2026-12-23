# Shoe shelf with laminated 2x5 legs: build guide

Generated for a shelf of **150 cm wide, 32 cm deep and 103 cm high** with **4 levels**, built from one stock profile of **2 x 5 cm** (boards of 240 cm). You need **21 boards**. All dimensions in cm.

> Keep the `.md` file and the `.svg` files in the same folder so the images show up.

## 1. Parameters and derived dimensions

**Parameters given to the script**

| Parameter | Value (cm unless noted) |
|---|---|
| Width (left to right) | 150 |
| Depth (front to back) | 32 |
| Levels | 4 |
| Clear height between levels | 25 (the total height is derived) |
| Robot clearance (floor to rail underside) | 12 |
| Robot vacuum height | 10 |
| Stock profile (thickness x width) | 2 x 5 |
| Minimum gap between slats | 1 |
| Maximum span between rails | 60 |
| Stock board length | 240 |
| Saw kerf | 0.3 |
| Rail fit tolerance | 0.1 |
| Load for the sag check (kg per level) | 15 |
| Back brace | diagonal |
| File name prefix | shelf-diagonal |
| SVG output | separate files |

To generate this guide again, or to change a value:

```
python3 shoe_shelf.py -w 150 -d 32 -n 4 --clear 25 --robot 12 --thickness 2 --stock-width 5 --robot-height 10 --slat-gap 1 --max-span 60 --stock 240 --kerf 0.3 --fit 0.1 --load 15 --diagonal --name shelf-diagonal
```

**Derived dimensions**

| Item | Value |
|---|---|
| Outside size (width x depth x height) | 150 x 32 x 103 |
| Clear height between levels | 25 |
| Level surface heights | 16, 45, 74, 103 |
| Rail pockets (underside to top) | 12-14; 41-43; 70-72; 99-101 |
| Leg columns (front and back) | 4 (2 centre pair(s)), rail span 48.3 |
| Free gap between legs | 43.3 |
| Slats per level | 4, real gap 1.33 |
| Edge strips (no slats) | 4 each, front and back |
| Rail length | 27.9 (pocket 28 minus fit) |

## 2. Part names

| Name | What it is |
|---|---|
| Leg (L) | one long 2x5 piece, full height, plus glued blocks |
| Ledge block (BL) | block from the floor up to the lowest pocket; it carries the lowest rail |
| Block between rails (BM) | block between two pockets |
| Pocket | the 2 cm gap between two blocks, sized by a rail offcut |
| Rail (R) | flat piece in the pockets running front to back; it carries the slats |
| Slat (S) | flat piece on the rails running left to right; this is where shoes stand |
| Back brace (K) | piece on edge, screwed to the outside of the back legs |
| Edge strip | the 4 cm at front and back that stays free of slats |

## 3. Cut list

| Code | Part | Length (cm) | Qty | IDs |
|---|---|---|---|---|
| L | Leg, long piece | 103 | 8 | L1 ... L8 |
| BL | Ledge block (floor to lowest pocket) | 12 | 8 | L1.0 ... L8.0 |
| BM | Block between rails | 27 | 24 | L1.1 ... L8.3 |
| R | Rail | 27.9 | 16 | R1.1 ... R4.4 |
| S | Slat | 150 | 16 | S1.1 ... S4.4 |
| K | Diagonal back brace | 162.76 | 1 | K |

- Total length of all parts: **45.77 m**.
- Boards to buy (240 cm each): **21** (50.4 m), offcut and kerf about 4.63 m.
- Rails are cut 1 mm shorter than the pocket (28 cm) so they slide in.
- Diagonal brace: both ends cut parallel at **21.1 degrees** off square, distance between the cuts along the edge **160.8 cm**; buy for 162.8 cm.

![Cutting plan](shelf-diagonal-14_cutting_plan.svg)

## 4. Hardware and glue

| Item | Qty | Used for |
|---|---|---|
| Wood screw 4 x 35 mm, countersunk | 212 | 84 block-to-leg, 128 slat-to-rail (2 per crossing) |
| Wood screw 4 x 50 mm, countersunk | 40 | 32 rail ends, 8 back brace |
| Wall anchor (tip-over protection) | 2 | top of the outer back legs |
| PVA wood glue, D3 | about 98 g | legs and rail pockets (one small bottle) |
| Packing tape | 1 roll | wrap the spacers so they do not stick |
| Clamps (G or F, opening 6 cm or more) | 4 | move them along; two per block end |

Pilot holes 2.5 to 3 mm for every screw, countersink the heads. Slats are screwed, never glued, so the wood can move.

## 5. Checks

- **Slat sag**, 15 kg per level, span 48.3 cm: about 0.06 mm, after years of creep about 0.12 mm (limit L/300 = 1.6 mm).
  Without the centre legs the span would be 145 cm: 4.71 mm, 9.41 mm after creep.
- **Tipping**: with the load centred, the shelf tips at about 17 degrees. Fix it to the wall anyway.
- **Robot**: clearance 12 cm under the rails, free gap between legs 43.3 cm.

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
| ledge | 0 | 12 | 12 | 2.5, 9.5 |
| between 1-2 | 14 | 41 | 27 | 16.5, 27.5, 38.5 |
| between 2-3 | 43 | 70 | 27 | 45.5, 56.5, 67.5 |
| between 3-4 | 72 | 99 | 27 | 74.5, 85.5, 96.5 |

**Leave out where the back brace sits**: z 27.5 on L5; z 45.5 on L6; z 67.5 on L7; z 85.5 on L8. The brace covers these spots and its own screws go there. The hardware list already leaves them out.

**Story stick**: mark all these heights once on a spare piece of 2x5 and transfer them to every leg with a square.

## 7. Glue and clamping guide for the legs

![Glue-up steps](shelf-diagonal-08_glue_steps.svg)

![Clamping on the bench edge](shelf-diagonal-09_clamp_end_view.svg)

**Before you start**

1. Sight along each long piece and pick the straight edge; put the best face up. All legs are identical.
2. Mark the heights from the marking sheet on the long piece, one line at each block end.
3. Wrap every spacer (a rail offcut) in packing tape, so glue does not bond it.
4. Work at 10 degrees or warmer. Keep a damp cloth ready.

**Steps**

1. **Dry fit.** Lay the long piece flat, put the blocks and the spacers on it. Nothing may be loose or stand proud. Fix problems now.
2. **Glue.** Run a thin zig-zag bead of PVA D3 on the long piece in the block zones only. Spread it with a stick to a thin even film up to the edges. No glue in the pockets. Work block by block; the open time is about 5 to 10 minutes.
3. **Assemble.** Put the blocks on, slide each one tight against its spacers, and align the edges flush with the long piece. Check with a square.
4. **Clamp.** Let the leg lie along the bench edge so its width overhangs by 3 cm; the clamps grip the overhang (see the end view). Two clamps per block, near the block ends, so 8 clamp positions per leg; with 4 clamps you move them along.
5. **Screw.** Drill 2.5 to 3 mm pilot holes from the outside of the long piece, countersink, and drive the 4x35 screws in a zig-zag, starting at the block ends, except where the marking sheet leaves one out for the back brace. The screws are a second clamp that stays in the wood.
6. **Wipe.** After about 10 minutes the squeeze-out turns into rubbery beads: scrape it off with a chisel or damp cloth. Dried glue in the pockets stops the rails from sliding in.
7. **Wait.** Keep the clamps on for at least 30 to 45 minutes. Pull the spacers while the glue is still soft or after the clamps come off. Leave the leg for 24 hours before it carries load.
8. **Check.** A rail offcut must slide into every pocket with light friction. If it is tight, take off 0.2 mm with a scraper or sandpaper; do not force it.

**Common mistakes**: glue in the pockets, blocks not tight to the spacers, screws too long (a 4x35 screw must not come out of a 4 cm stack), and blocks put on the wrong face of the long piece.

## 8. Mounting strategy

![Assembly sequence](shelf-diagonal-13_flow.svg)

**Stage 0. Prepare.** Cut everything with a stop block so equal parts are identical, write the IDs on the parts, ease all edges (2 mm chamfer on slat tops and leg corners, small chamfer on the feet), and dry-fit a frame before gluing.

**Stage 1. Glue the legs.** See section 7. Build all legs the same way.

**Stage 2. Side frames.** Lay two legs flat facing each other, put glue on the top and bottom faces of the rail ends only, push the rails into the pockets and add one 4x50 screw into every rail end. Measure the two diagonals (107.9 cm nominal) and equalise them to within 2 mm. You build 4 identical frames.

![Side frame](shelf-diagonal-10_stage_frame.svg)

**Stage 3. Stand up and tie.** Stand the frames upright with a spacer stick between them (43.3 cm). Screw the front and back slat of the lowest and the highest level first; they hold everything square. Then fill the other slats level by level with the gap gauge, two 4x35 screws per rail crossing. Measure the diagonals once more.

![Standing frames](shelf-diagonal-11_stage_stand.svg)

![Slat gauges](shelf-diagonal-12_stage_gauge.svg)

**Stage 4. Finish.** Screw the back brace on while the shelf is square. Fit the wall anchors, oil or wax the wood, and put the rear weight low on the bottom level. Wait a full day before loading it.

## 9. Checklist

- [ ] All parts cut and labelled with their ID
- [ ] Pencil marks on all legs from the story stick
- [ ] Legs glued, screwed and cured; spacer test passed in every pocket
- [ ] 4 side frames square (diagonals equal)
- [ ] Frames tied with the end slats, shelf square
- [ ] All slats screwed, gaps even
- [ ] Back brace on, wall anchors fitted
- [ ] Edges eased, finish applied
