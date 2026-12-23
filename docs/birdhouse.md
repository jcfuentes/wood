# Birdhouse

`birdhouse_guide.py` generates a build guide for a tit nest box made only with
crosscuts, so every piece keeps the full board width.

```sh
python3 birdhouse_guide.py
python3 birdhouse_guide.py --width 190 --length 1500 --roof flat --name tit-box
```

All dimensions are in millimetres.

## Output

In `.artifacts/birdhouse/<name>/`:

- `<name>-guide.html`: the whole guide with its drawings in one file, to open or print
- `<name>-guide.md`: the same guide for Markdown readers: cut list, assembly, mounting, and maintenance
- `<name>-settings.json`: the settings, for the browser summary
- `<name>-cut-plan.svg`: where each piece sits on the boards
- `<name>-views.svg`: front view and side section

Keep the files together so the images show up.

## Roof styles

**Gable** (default): two boards at 45°. Roof B overlaps roof A and is the
removable lid.

**Flat**: one removable board. The back wall is 30 mm higher than the front, so
rain runs off the front.

- The side panels fit between the front and back, so the 30 mm rise happens over
  their width, which is the board width. The slope is `atan(30 / board width)`.
- The top edge of the front panel must be bevelled to that slope. Left square,
  its outside edge would stick up and the roof would not lie flat. The inside
  edge keeps the full wall height; the outside edge is lowered by
  `thickness × 30 / board width`.
- The back panel stays square. The roof rests on its inside edge.

The generated guide gives the exact values for the chosen boards. For 20 mm
thick boards:

| Board width | Roof slope | Lower the outside edge by |
|---|---|---|
| 160 mm | 10.6° | 3.8 mm |
| 180 mm | 9.5° | 3.3 mm |
| 190 mm | 9° | 3.2 mm |

The bevel does not change the cut list: the front is still cut to the full wall
height first.

## Code

The script contains the model, SVG drawing functions, Markdown assembly, and
CLI. `Design` builds and validates the pieces, holes, and board cut plan.
`svg_cut_plan` and `svg_views` draw it, and `markdown` writes the guide.

If the script grows further, a natural next step is to split it into
`birdhouse_model.py`, `birdhouse_views.py`, `birdhouse_markdown.py`, and
`birdhouse_cli.py`, as the shoe shelf already does.
