# Tray of 600 x 420 x 138 mm: build guide

> Keep this file and the `.svg` files in the same folder so the images show up.

**Tray model 1.1**

**Contents**

- [1. Cut list](#1-cut-list)
- [2. What you need](#2-what-you-need)
- [3. Assembly](#3-assembly)
- [4. Checklist](#4-checklist)

| Setting | Value |
|---|---|
| Outer width | 600 mm |
| Outer depth | 420 mm |
| Load | 10 kg |
| Board thickness | 18 mm |
| Board width | 120 mm |
| Board length | 3000 mm |
| Minimum slat gap | 5 mm |
| Saw kerf | 3 mm |
| End trim | 10 mm |
| Largest size change for fewer saw settings | 30 mm |
| Design name | tray-wide-boards |

![Exploded view](tray-wide-boards-exploded-view.svg)

![Top view](tray-wide-boards-top-view.svg)

## 1. Cut list

| Code | Part | Length (mm) | Qty | IDs |
|---|---|---|---|---|
| F | Front and back | 600 | 2 | F1 ... F2 |
| E | End | 384 | 2 | E1 ... E2 |
| B | Bottom slat | 600 | 3 | B1 ... B3 |

![Cutting plan](tray-wide-boards-cutting-plan.svg)

For a hand circular saw in a crosscut jig, such as the Kreg Crosscut Station KMA4100. Set the length once, cut every piece of that length from all the boards, and only then set the next length. This design needs **2 settings**, longest first.

| Setting | Length (mm) | Pieces | From boards |
|---|---|---|---|
| 1 | **600** | 5 | 1, 2 |
| 2 | **384** | 2 | 1, 2 |

> **Fewer settings are not possible within 30 mm**
>
> - The script tried other values for the outer width and outer depth, up to 30 mm more or less for each. It found no design with fewer than 2 settings that can be built without a new warning.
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
2. Cut 10 mm off one end of every board.
3. The Kreg manual shows no length stop, so clamp a straight block to the bench, or to a long board fixed in line with the jig, as the stop. Support long pieces along their whole length.

**At every setting**

1. Measure from the stop to the **near** side of the saw's 3 mm cut line, so the sawdust comes off the rest of the board and not off your piece.
2. Push the square end of the board against the stop, clamp the board on both sides of the cut, and saw. Let the blade stop before you lift the saw.
3. Measure the first piece. Correct the stop if needed before you cut the others.
4. Write the name on each piece straight away. Push the fresh end of the board against the stop for the next one.
5. Put the rest of the board aside for the later settings. Do not cut a shorter piece early.

[Cutting hints: short pieces, straight cuts and clean edges, with drawings](cutting-hints.html)

**Setting 1: 600 mm** (5 pieces)

- [ ] Board 1: F1, F2, B1, B2
- [ ] Board 2: B3

**Setting 2: 384 mm** (2 pieces)

- [ ] Board 1: E1
- [ ] Board 2: E2

## 2. What you need

- 20 countersunk wood screws, 4 x 50 mm
- Drill bits of 3 mm and 4 mm, and a countersink
- A carpenter's square, a pencil and two clamps
- Sandpaper (grit 120 and 180), and oil or wax; choose one that is safe for food if you will serve on the tray

## 3. Assembly

![Side view](tray-wide-boards-side-view.svg)

All screws are only 9 mm from the end of a board, where wood splits easily. For each one, drill a 4 mm hole through the first board, countersink it, and drill 3 mm into the board behind it.

1. **Sand** all parts and round their edges a little. It is easier now than when the tray is together.
2. **Mark the corners.** On the outside of the front and the back, at both ends, mark two holes at 42 and 108 mm from the bottom edge and 9 mm from the end. Any lower, the screws would hit those of the bottom.
3. **Make the frame.** Stand the ends between the front and the back on a flat table, with the outsides flush. Clamp, drill, and drive two screws into each corner.
4. **Check that it is square.** Both diagonals must be equal, about 732 mm. If not, push the longer one together.
5. **Add the bottom.** Turn the frame upside down. Lay the first and the last slat flush with the front and the back, and the others between them, 30 mm apart. Drive two screws through each slat into each end, at the places in the table below. Do not glue the slats, because wood gets wider and narrower with the seasons.
6. **Finish** with oil or wax, and let it dry.

**Screws in the bottom**

| Slat | Screws, measured from the front (mm) |
|---|---|
| B1 | 44 and 94 |
| B2 | 180 and 240 |
| B3 | 326 and 376 |

With 10 kg in it, the bottom bends about 0.35 mm after some years. The usual limit for this width is 2 mm.

## 4. Checklist

- [ ] All parts cut, labelled and sanded
- [ ] Corners screwed, both diagonals equal
- [ ] Gaps between the slats equal
- [ ] No screw tip or head sticks out
- [ ] Finish dry
