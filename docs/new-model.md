# Adding a furniture model

A model is one Python file in `src/` and one line in `src/models.py`. From that it gets a command line,
guides in Markdown and HTML, a tab with a form on the browser page, the search for boards
in the shop list, and the search for fewer saw settings.

## Start from the example

`examples/tray.py` is a small but complete model. Try it:

1. Copy it to `src/`: `cp examples/tray.py src/tray.py`.
2. Add it to `src/models.py`:

   ```python
   from tray import TRAY

   MODELS = {model.key: model for model in (
       BIRDHOUSE,
       SHOE_SHELF,
       TRAY,
   )}
   ```

3. Run `python3 src/tray.py`, or start `python3 src/gui_server.py` and open the new tab.

Then change the copy into your own furniture. Give it its own file name, `key`, `name`
and `script`, use the key with hyphens in `file_options("...")`, and start its version at 1.0.

## The four parts of a model

1. **The design** takes the entered values, works out the sizes and the parts, and raises
   `ValueError` with a sentence that says what to change when it cannot be built. It needs:
   - `board_pieces()`: the parts on each board, which `BoardPlan` gives you;
   - `outside`: width, depth and height in mm;
   - `warn`: a list of sentences about things that can be built but may not work well.
2. **The drawings** each return an `Svg`.
3. **The guide** puts headings, text, tables, steps and drawings into a `Guide`. Each
   drawing added with `figure` is also saved as a file.
4. **The description**, a `Model`, lists the options and connects the other three.

## Common routines

These are in `src/common/`, so import them with `from common.boards import BoardPlan`. Only
`fewer_settings.py` is in `src/` itself, because it is also a command.

| For | Use | From |
|---|---|---|
| Checking the entered sizes | `check_sizes` | `guide_common.py` |
| Parts, and laying them on boards | `Part`, `BoardPlan` | `boards.py` |
| Cut list | `cut_list` | `boards.py` |
| Screw lengths | `longest_screw`, `shortest_screw` | `strength.py` |
| Bending under a load | `sag` | `strength.py` |
| Rectangles, lines, text, dimensions | `Svg`, `legend` | `drawing.py` |
| Exploded view | `Isometric`, `label_column` | `drawing.py` |
| Drawing of the cutting plan | `cutting_plan` | `drawing.py` |
| Cutting order for the saw jig | `add_cutting_order` | `cutting_order.py` |
| Fewer saw settings in the guide | `add_suggestions` | `fewer_settings.py` |
| Options every model has | `kerf_option`, `trim_option`, `limit_option`, `file_options` | `furniture.py` |

Things to know:

- `BoardPlan` is for parts with square ends that keep the full board width.
- The exploded view draws boxes (x to the right, y to the back, z up). They must not run
  into each other, so move the parts apart first. It cannot draw slanted parts.
- `sag` is a rule of thumb for softwood boards resting on two supports. It does not check
  joints, tipping, or a load in one spot.
- `KIND` in `src/common/drawing.py` lists the colours for parts.

## Options

Each `Option` is a value to enter. Its kind decides how it is checked: `size` (more than
0), `optional_size`, `float`, `int`, `choice`, `bool`, `name` or `path`. Of the options
with the same `group`, only one can be switched on.

For a ? button with an explanation, set `balloon="my-topic"`, then add a block with
`id="help-my-topic"` at the end of `resources/index.html` and its drawing in `resources/help/`.

## Approve the result

Look at the drawings, then add the model to `CASES` in `tests/test_golden.py` and run
`python3 -m tests.test_golden --update`. From then on a test fails when a change alters
the guide. Raise the model's `VERSION` whenever the design itself changes.
