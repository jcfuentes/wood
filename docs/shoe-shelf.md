# Shoe shelf

`src/shoe_shelf.py` generates a build guide for a slatted shoe shelf with laminated
legs, built from a single stock profile (20 x 50 mm by default).

```sh
python3 src/shoe_shelf.py
python3 src/shoe_shelf.py --width 500 --levels 4 --out my-shelf
python3 src/shoe_shelf.py --inline
```

All dimensions are in millimetres.

## Output

In `.artifacts/shoe-shelf/<name>/`:

- `<name>-guide.html`: the whole guide with its drawings in one file, to open or print
- `<name>-guide.md`: the same guide for Markdown readers: parameters, cut list, hardware, checks, and assembly
- `<name>-settings.json`: the settings and model version, for the browser summary
- `fewer-settings.html`: how the suggestions for fewer saw settings are calculated, the same page for every design
- `cutting-hints.html`: how to cut short pieces, straight lines and clean edges, the same page for every design
- `<name>-01_front.svg` to `<name>-15_spacer_check.svg`: the drawings

`--inline` embeds the drawings in the Markdown instead of writing separate SVG
files.

## Useful options

- `--height` sets the total height and overrides `--clear`, the space between
  levels.
- `--diagonal` uses a diagonal back brace (3 levels or more) and `--no-brace`
  leaves the brace out. They cannot be combined.
- `--limit` sets how far a size may move in the search for fewer saw settings (30 mm
  by default).
- `--trim` sets how much is cut off one end of every board before the first piece, to
  start from a clean square end (10 mm by default). The cutting plan leaves room for it.
  Use 0 if the ends are already square.
- `--spacer-sets` sets how many spacers are cut: one set for each leg you glue at the same
  time (1 by default), with one spacer for each level. Use 0 if you already have them.
- `--robot-height` sets the robot vacuum height used by the clearance warning.

The guide warns about designs that can be built but may cause trouble, such as
too much slat sag.

## Estimated maximum load

The guide and the browser page give the most weight for each level, spread evenly, and for
the whole shelf. `load_limits` in `src/shelf/shoe_shelf_model.py` calculates what the slats,
the rails and the legs can carry, and the weakest of them decides. For the standard shelf
that is about 75 kg per level.

- The wood counts as ordinary softwood (class C18 in EN 338), with the reductions of
  [Eurocode 5](https://www.universityofgalway.ie/media/timberengineeringresearchgroup/Design-of-timber-structures_Volume2_Rules-and-formulas-according-to-Eurocode-5.pdf)
  for a load that stays for years, differences between boards, and a heavier load than
  planned. Together they leave less than a third of the wood's strength.
- A board may not bend more than 1/300 of its length, also after years.
- It counts on glued legs and wall anchors. It does not check the glue, the screws or the
  anchors, and it is not for people who sit or stand on the shelf.
- One heavy object on a single slat is a different case, with a much lower limit. The guide
  gives that one too.

Screw lengths follow the stock thickness: block and slat screws keep at least
4 mm of wood over the tip, and rail screws reach 30 mm into the end grain.

## Spacers

Spacers keep the pockets for the rails open while a leg is glued. They come first in the
cutting order, and the guide shows how to check them before the rest is cut.

- They are not thin slices. The board's own thickness is the size that matters, and the
  spacer stands on its end, so only the length is cut.
- The length is free. It is the shortest block or rail length between 100 and 200 mm, so the
  saw needs no extra setting; parts of that length are then cut first too. Without such a
  part it is 120 mm, with its own setting.
- They are laid out on the boards like the other parts. The guide says so when they need
  one more board.

## Model version

`VERSION` in `src/shelf/shoe_shelf_model.py` is the version of this design. It is shown in
the guides, below every separate drawing and in the settings file. Raise it in
the same commit as a change to the design:

- First number (1.0 to 2.0): the same settings now give different parts, sizes,
  holes or screws, so do not mix pieces from the old and new cut lists.
- Second number (1.0 to 1.1): the parts are the same, but the instructions or
  drawings changed, or there is a new option.

| Version | Change |
|---|---|
| 1.0 | First numbered version |
| 1.1 | Cutting order by length, for a saw jig with a length stop |
| 1.2 | Suggests sizes that need fewer length settings |
| 1.3 | Says when fewer length settings are not possible, and explains how that is calculated |
| 1.4 | The largest size change in the search for fewer length settings can be chosen |
| 1.5 | End trim: a strip is cut off one end of every board first. The parts are the same, but some can come from another board |
| 1.6 | Estimated maximum load. The parts are the same |
| 1.7 | Spacers in the cut list, cut first, a way to check them, and how to cut short pieces safely. The parts of the shelf are the same, but some can come from another board |

## Code

| File | Responsibility |
|---|---|
| `src/shoe_shelf.py` | CLI options, input validation, and writing generated files |
| `src/shelf/shoe_shelf_model.py` | Shelf geometry, parts and cut lists, board packing, hardware counts, and design checks |
| `src/shelf/shoe_shelf_views.py` | SVG primitives and the shelf views, assembly drawings, and cutting plan |
| `src/shelf/shoe_shelf_guide.py` | Describes the guide: its text, tables and which drawing goes where |

In the exploded view, `exploded_boxes` sets how far the parts are pulled apart
and `paint_order` decides which part is drawn in front.
