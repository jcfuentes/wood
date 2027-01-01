# Birdhouse for tits: build and maintenance guide

> Keep this file and the `.svg` files in the same folder so the images show up.

**Birdhouse model 1.5**

Generated for boards **180 mm wide, 20 mm thick and 1200 mm long**. Only crosscuts are needed, so every piece keeps the full 180 mm width. You need **2 boards**.

**Contents**

- [Drawings](#drawings)
- [1. What you need](#1-what-you-need)
- [2. Cut list](#2-cut-list)
- [3. How to cut](#3-how-to-cut)
  - [Cutting order for the circular saw](#cutting-order-for-the-circular-saw)
  - [Without a jig](#without-a-jig)
  - [Angles and holes](#angles-and-holes)
- [4. Assembly](#4-assembly)
- [5. Mounting](#5-mounting)
- [6. Maintenance](#6-maintenance)

**Parameters given to the script**

| Parameter | Value |
|---|---|
| Board width | 180 mm |
| Board length | 1200 mm |
| Board thickness | 20 mm |
| Wall height | 240 mm |
| Roof | gable |
| Entrance diameter | 28 mm |
| Saw kerf | 3 mm |
| End trim | 10 mm |
| Largest size change for fewer saw settings | 30 mm |
| Design name | birdhouse-gable |

|  |  |
|---|---|
| Outside size | 180 mm wide × 220 mm deep |
| Wall height | 240 mm (330 mm to the peak) |
| Inside floor | 140 × 180 mm |
| Entrance | Ø28 mm, 200 mm from the bottom of the front |
| Floor to bottom of entrance | 156 mm |
| Roof | 45° gable, two boards, one removable |

## Drawings

![Cutting plan](birdhouse-gable-cut-plan.svg)

![Assembled views](birdhouse-gable-views.svg)

## 1. What you need

- **Wood:** 2 boards, 180 × 20 × 1200 mm, untreated. No preservative or paint inside.
- **Tools:** hand circular saw, drill, hole saw or Forstner bit (28 mm), 3 mm bit (pilot holes), 5 and 6 mm bits, tape measure, square, pencil, clamps, a straightedge to guide the saw.
- **Hardware:** about 32 exterior or stainless screws 4 × 40 mm (the build uses 28, the rest is spare) and 2 longer screws (5 × 60 mm) for hanging.

## 2. Cut list

| Piece | Qty | Length (mm) | Width (mm) | Board |
|---|---|---|---|---|
| Front | 1 | 330 | 180 | 1 |
| Back | 1 | 330 | 180 | 1 |
| Side | 2 | 240 | 180 | 1, 2 |
| Floor | 1 | 140 | 180 | 2 |
| Roof A (fixed) | 1 | 260 | 180 | 1 |
| Roof B (removable lid) | 1 | 260 | 180 | 2 |

Board 1 uses 1160 mm of 1200 mm; about 15 mm is left as scrap (after the saw kerf and the 10 mm trim).

Board 2 uses 640 mm of 1200 mm; about 538 mm is left as scrap (after the saw kerf and the 10 mm trim).

## 3. How to cut

The saw blade turns about **3 mm** of wood into sawdust at every cut. This is already counted in the plan, so you only have to place the blade correctly.

### Cutting order for the circular saw

For a hand circular saw in a crosscut jig, such as the Kreg Crosscut Station KMA4100. Set the length once, cut every piece of that length from all the boards, and only then set the next length. This design needs **4 settings**, longest first.

| Setting | Length (mm) | Pieces | From boards |
|---|---|---|---|
| 1 | **330** | 2 | 1 |
| 2 | **260** | 2 | 1, 2 |
| 3 | **240** | 2 | 1, 2 |
| 4 | **140** | 1 | 2 |

> **Fewer settings are possible**
>
> - **3 instead of 4 settings** (350, 260, 140 mm): wall height 260 instead of 240 mm (`--height 260`). Outside size 180 × 220 × 350 mm, 2 boards.

To use one of these, generate the guide again with that size. Everything else is recalculated.

**How this is calculated**

Your computer works this out with ordinary arithmetic when it makes the guide:

1. **Measure.** Make one size 1 mm larger, calculate the design again, and see which lengths move and by how much.
2. **Find matches.** From that, calculate which change makes two different lengths equal: the difference between the lengths, divided by the difference in how fast they grow.
3. **Rebuild and check.** Calculate the complete design with that change. Drop it if a size moves by more than 30 mm, if it cannot be built, if it gives a new warning, or if it needs more settings.
4. **Repeat.** Start again from the designs that are left, up to 4 rounds, to find combinations. Then show those that need the fewest settings.

In this design: change the wall height from 240 to 260 mm, and the parts of 260 and 240 mm all become 260 mm. They then share one setting.

[The full explanation, with a drawing and the limits](fewer-settings.html)

[Kreg Crosscut Station KMA4100](https://www.kregtool.com/de/produkte/saegesysteme/fuer-handkreissaegen/mobile-kappstation/KMA4100.html)

**Before the first cut**

1. Number the boards as in the cutting plan. The numbers under the pieces there are the settings below.
2. Cut 10 mm off one end of every board to get a clean square end.
3. The Kreg manual shows no length stop, so clamp a straight block to the bench, or to a long board fixed in line with the jig, as the stop. Support long pieces along their whole length.

**At every setting**

1. Measure from the stop to the **near** side of the saw's 3 mm cut line, so the sawdust comes off the rest of the board and not off your piece.
2. Push the square end of the board against the stop, clamp the board on both sides of the cut, and saw. Let the blade stop before you lift the saw.
3. Measure the first piece. Correct the stop if needed before you cut the others.
4. Write the name on each piece straight away. Push the fresh end of the board against the stop for the next one.
5. Put the rest of the board aside for the later settings. Do not cut a shorter piece early.

> **Short pieces: setting 4 (140 mm)**
>
> - **Test the clamp first.** With the saw unplugged or its battery out, clamp a piece of this length in the jig and push it hard with your hand. Use the jig only if it does not move. Kreg says not to cut pieces that are too small to be securely held or clamped, and gives no smallest length.
> - **If it moves, or the clamp cannot reach it, leave the jig.** The easiest way is a hand saw, in a mitre box if the board fits. With the circular saw: clamp only the long part of the board, let the short piece stick out over the edge of the bench, run the saw along a square clamped to the long part, and let the piece drop.
> - **Never hold a short piece with your hand**, and use no stop when the piece must drop: it would be pinched between the stop and the blade.

[Cutting hints: short pieces, straight cuts and clean edges, with drawings](cutting-hints.html)

**Setting 1: 330 mm** (2 pieces)

- [ ] Board 1: Front, Back

**Setting 2: 260 mm** (2 pieces)

- [ ] Board 1: Roof A
- [ ] Board 2: Roof B

**Setting 3: 240 mm** (2 pieces)

- [ ] Board 1: Side
- [ ] Board 2: Side

**Setting 4: 140 mm** (1 piece)

- [ ] Board 2: Floor

Make the angled cuts last, when every piece has its length.

### Without a jig

Keep the same order, and mark each piece by hand:

1. Draw each cut line with the square.
2. Clamp the straightedge so the blade runs just **outside** the line, on the side of the waste or of the next piece. The pencil line must stay on the piece you are keeping.
3. After each cut the board has a fresh, square end. Measure the next piece from that new end, never from an old line, so the kerf does not add up.

### Angles and holes

**Gable peaks (front and back panels):**

1. On each of these two pieces, mark 240 mm from the bottom end on both long edges.
2. Mark the center of the top end (90 mm from each edge).
3. Join the two 240 mm marks to the center point. Both lines run at **45°** to the long edges.
4. With the panel already cut free from the board, saw along each line and out through the top end. Keep the blade upright (0° tilt): the angle is across the face, not through the thickness.

The two roof boards need no angled cuts. Their square ends meet at the peak, where roof B covers the end of roof A.

**Tip for repeatable angles:** a crosscut jig holds the board and guides the saw, so matching pieces come out the same. One example for hand circular saws is the Kreg Crosscut Station KMA4100. Its maker lists crosscuts up to 305 mm wide, angles from 0° to 45° and boards up to 38 mm thick. Your boards are 180 × 20 mm, within its square-cut limits. Set it to **45°** and make a test cut in scrap first, because an angled cut needs more travel than a square one.

**Holes:**

- Front: entrance hole Ø28 mm, centered across the width, 200 mm from the bottom end. 28 mm suits blue and coal tits; 32 mm suits great tits but also lets in sparrows.
- Floor: four 5 mm drainage holes.
- Sides: two 6 mm ventilation holes near the top of each side.
- Back: two 5 mm holes near the top for the hanging screws.
- No perch. Optional: scratch a few horizontal grooves below the entrance on the inside of the front, so fledglings can climb out.

## 4. Assembly

Always drill 3 mm pilot holes first so the wood does not split. Use 40 mm screws.

1. Lay the back panel flat (hanging holes at the top). Stand the two side panels on their long edges against it, flush with the outer edges of the back. Screw through the back into each side edge, 3 screws per side.
2. Slide the floor between the sides, 10 mm up from the bottom edges, so the walls overhang and water cannot wick in. Screw through the back (2 screws) and through each side (1 screw).
3. Fit the front panel the same way: 3 screws into each side edge and 2 into the floor.
4. **Roof A (fixed):** lay it on one slope with its top edge exactly at the peak. It overhangs the eave by about 37.3 mm and the front and back by 20 mm. Screw it down into the sloped edges of the front and back panels (2 screws at each end).
5. **Roof B (lid):** lay it on the other slope so its inner end rests on the top end of roof A and covers the seam. Screw it into the sloped edges of the front and back (2 screws at each end). These are the 4 screws you remove to open the house.

## 5. Mounting

- Height of 2–4 m, on a tree trunk, wall or post.
- Entrance facing north-east to south-east, away from the prevailing wind and the strong afternoon sun.
- Tilt it slightly forward so the rain runs off the front.
- Fix it with screws through the hanging holes in the back. Avoid wire around a growing tree.
- Keep it out of reach of cats and away from feeders.

## 6. Maintenance

**When to clean:** once a year, after the breeding season (late autumn to the end of winter). Do not open the house from spring to summer while birds may be nesting.

**How to clean:**

1. Unscrew the 4 screws of roof board B and lift it off.
2. Remove the old nest and droppings, with gloves (and a mask if it is dusty).
3. Scrape the corners with a small brush or scraper. For more hygiene, wipe with hot water. Do not use chemicals or insecticide.
4. Let it dry completely, then screw roof board B back on.
5. Leave it empty, since tits sometimes use it as a winter shelter.

**Check each year:** loose or rusty screws, cracks or rot, blocked drain or vent holes, and the hanging screws.
