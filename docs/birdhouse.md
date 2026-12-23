# Birdhouse

`birdhouse_guide.py` generates a build guide for a tit nest box made only with
crosscuts, so every piece keeps the full board width.

```sh
python3 birdhouse_guide.py
python3 birdhouse_guide.py --width 19 --length 150 --roof flat --name tit-box
```

Dimensions are in centimetres, except the entrance diameter and saw kerf, which
are in millimetres.

## Output

- `<name>-guide.md`: cut list, assembly, mounting, and maintenance
- `<name>-cut-plan.svg`: where each piece sits on the boards
- `<name>-views.svg`: front view and side section

Keep the three files together so the images show up.

## Roof styles

**Gable** (default): two boards at 45°. Roof B overlaps roof A and is the
removable lid.

**Flat**: one removable board. The back wall is 3 cm higher than the front, so
rain runs off the front.

- The side panels fit between the front and back, so the 3 cm rise happens over
  their width, which is the board width. The slope is `atan(3 / board width)`.
- The top edge of the front panel must be bevelled to that slope. Left square,
  its outside edge would stick up and the roof would not lie flat. The inside
  edge keeps the full wall height; the outside edge is lowered by
  `thickness × 3 / board width`.
- The back panel stays square. The roof rests on its inside edge.

The generated guide gives the exact values for the chosen boards. For 2 cm
thick boards:

| Board width | Roof slope | Lower the outside edge by |
|---|---|---|
| 16 cm | 10.6° | 3.8 mm |
| 18 cm | 9.5° | 3.3 mm |
| 19 cm | 9° | 3.2 mm |

The bevel does not change the cut list: the front is still cut to the full wall
height first.

## Code

The script contains the model, SVG drawing functions, Markdown assembly, and
CLI. `Design` builds and validates the pieces, holes, and board cut plan.
`svg_cut_plan` and `svg_views` draw it, and `markdown` writes the guide.

If the script grows further, a natural next step is to split it into
`birdhouse_model.py`, `birdhouse_views.py`, `birdhouse_markdown.py`, and
`birdhouse_cli.py`, as the shoe shelf already does.
