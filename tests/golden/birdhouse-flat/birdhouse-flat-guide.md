# Birdhouse for tits: build and maintenance guide

> Keep this file and the `.svg` files in the same folder so the images show up.

**Birdhouse model 1.5**

Generated for boards **160 mm wide, 20 mm thick and 1500 mm long**. Only crosscuts are needed, so every piece keeps the full 160 mm width. You need **1 board**.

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
| Board width | 160 mm |
| Board length | 1500 mm |
| Board thickness | 20 mm |
| Wall height | 240 mm |
| Roof | flat |
| Entrance diameter | 28 mm |
| Saw kerf | 3 mm |
| End trim | 10 mm |
| Largest size change for fewer saw settings | 30 mm |
| Design name | birdhouse-flat |

|  |  |
|---|---|
| Outside size | 160 mm wide × 200 mm deep |
| Wall height | 240 mm (back wall 270 mm) |
| Inside floor | 120 × 160 mm |
| Entrance | Ø28 mm, 200 mm from the bottom of the front |
| Floor to bottom of entrance | 156 mm |
| Roof | flat, back 30 mm higher than the front, one removable board |

## Drawings

![Cutting plan](birdhouse-flat-cut-plan.svg)

![Assembled views](birdhouse-flat-views.svg)

## 1. What you need

- **Wood:** 1 board, 160 × 20 × 1500 mm, untreated. No preservative or paint inside.
- **Tools:** hand circular saw, drill, hole saw or Forstner bit (28 mm), 3 mm bit (pilot holes), 5 and 6 mm bits, tape measure, square, pencil, clamps, a straightedge to guide the saw.
- **Hardware:** about 28 exterior or stainless screws 4 × 40 mm (the build uses 24, the rest is spare) and 2 longer screws (5 × 60 mm) for hanging.

## 2. Cut list

| Piece | Qty | Length (mm) | Width (mm) | Board |
|---|---|---|---|---|
| Front | 1 | 240 | 160 | 1 |
| Back | 1 | 270 | 160 | 1 |
| Side | 2 | 270 | 160 | 1 |
| Floor | 1 | 120 | 160 | 1 |
| Roof (removable lid) | 1 | 240 | 160 | 1 |

Board 1 uses 1410 mm of 1500 mm; about 59 mm is left as scrap (after the saw kerf and the 10 mm trim).

## 3. How to cut

The saw blade turns about **3 mm** of wood into sawdust at every cut. This is already counted in the plan, so you only have to place the blade correctly.

### Cutting order for the circular saw

For a hand circular saw in a crosscut jig, such as the Kreg Crosscut Station KMA4100. Set the length once, cut every piece of that length from all the boards, and only then set the next length. This design needs **3 settings**, longest first.

| Setting | Length (mm) | Pieces | From boards |
|---|---|---|---|
| 1 | **270** | 3 | 1 |
| 2 | **240** | 2 | 1 |
| 3 | **120** | 1 | 1 |

> **Fewer settings are not possible within 30 mm**
>
> - The script tried other values for the wall height, up to 30 mm more or less. It found no design with fewer than 3 settings that can be built without a new warning.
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
2. Cut 10 mm off one end of every board to get a clean square end.
3. The Kreg manual shows no length stop, so clamp a straight block to the bench, or to a long board fixed in line with the jig, as the stop. Support long pieces along their whole length.

**At every setting**

1. Measure from the stop to the **near** side of the saw's 3 mm cut line, so the sawdust comes off the rest of the board and not off your piece.
2. Push the square end of the board against the stop, clamp the board on both sides of the cut, and saw. Let the blade stop before you lift the saw.
3. Measure the first piece. Correct the stop if needed before you cut the others.
4. Write the name on each piece straight away. Push the fresh end of the board against the stop for the next one.
5. Put the rest of the board aside for the later settings. Do not cut a shorter piece early.

> **Short pieces: setting 3 (120 mm)**
>
> - **Test the clamp first.** With the saw unplugged or its battery out, clamp a piece of this length in the jig and push it hard with your hand. Use the jig only if it does not move. Kreg says not to cut pieces that are too small to be securely held or clamped, and gives no smallest length.
> - **If it moves, or the clamp cannot reach it, leave the jig.** The easiest way is a hand saw, in a mitre box if the board fits. With the circular saw: clamp only the long part of the board, let the short piece stick out over the edge of the bench, run the saw along a square clamped to the long part, and let the piece drop.
> - **Never hold a short piece with your hand**, and use no stop when the piece must drop: it would be pinched between the stop and the blade.

[Cutting hints: short pieces, straight cuts and clean edges, with drawings](cutting-hints.html)

**Setting 1: 270 mm** (3 pieces)

- [ ] Board 1: Back, 2 × Side

**Setting 2: 240 mm** (2 pieces)

- [ ] Board 1: Front, Roof

**Setting 3: 120 mm** (1 piece)

- [ ] Board 1: Floor

Make the angled cuts last, when every piece has its length.

### Without a jig

Keep the same order, and mark each piece by hand:

1. Draw each cut line with the square.
2. Clamp the straightedge so the blade runs just **outside** the line, on the side of the waste or of the next piece. The pencil line must stay on the piece you are keeping.
3. After each cut the board has a fresh, square end. Measure the next piece from that new end, never from an old line, so the kerf does not add up.

### Angles and holes

**Slanted tops (side panels):**

1. Mark 240 mm from the bottom end on one long edge and 270 mm on the other long edge.
2. Join the two marks and cut off the corner, with the blade upright (0° tilt). Flip the board over for the second side so you get a mirror image. The cut is 10.6° off square.

**Bevelled top edge (front panel):**

The roof slopes, so a square top edge would hold it up at the outside by about 3.8 mm.

1. Choose the outside face. On it, draw a line across the full width, **3.8 mm** below the top edge.
2. Plane or sand the top edge down to that line, or saw it with the blade tilted to **10.6°**. The inside edge must stay at 240 mm; only the outside edge gets lower.
3. Leave the top of the back panel square. The roof rests on its inside edge, and the thin gap that opens towards the outside is normal.

**Tip for repeatable angles:** a crosscut jig holds the board and guides the saw, so matching pieces come out the same. One example for hand circular saws is the Kreg Crosscut Station KMA4100. Its maker lists crosscuts up to 305 mm wide, angles from 0° to 45° and boards up to 38 mm thick. Your boards are 160 × 20 mm, within its square-cut limits. Set it to **10.6°** and make a test cut in scrap first, because an angled cut needs more travel than a square one.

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
3. Fit the front panel the same way: 3 screws into each side edge and 2 into the floor. The low side of the bevel faces out, in line with the slanted tops of the sides.
4. **Roof (lid):** lay the board on top, flush at the sides and overhanging the front and back by 20 mm. Screw it down into the top edges of the front and back panels (2 screws at each end). These are the 4 screws you remove to open the house. The back is higher than the front, so the roof tilts and the water runs off the front.

## 5. Mounting

- Height of 2–4 m, on a tree trunk, wall or post.
- Entrance facing north-east to south-east, away from the prevailing wind and the strong afternoon sun.
- Tilt it slightly forward so the rain runs off the front.
- Fix it with screws through the hanging holes in the back. Avoid wire around a growing tree.
- Keep it out of reach of cats and away from feeders.

## 6. Maintenance

**When to clean:** once a year, after the breeding season (late autumn to the end of winter). Do not open the house from spring to summer while birds may be nesting.

**How to clean:**

1. Unscrew the 4 screws of the roof board and lift it off.
2. Remove the old nest and droppings, with gloves (and a mask if it is dusty).
3. Scrape the corners with a small brush or scraper. For more hygiene, wipe with hot water. Do not use chemicals or insecticide.
4. Let it dry completely, then screw the roof board back on.
5. Leave it empty, since tits sometimes use it as a winter shelter.

**Check each year:** loose or rusty screws, cracks or rot, blocked drain or vent holes, and the hanging screws.
