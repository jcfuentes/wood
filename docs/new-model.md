# Adding a furniture model

A model is one Python file in `src/` and one line in `src/models.py`. From that it gets a command line,
guides in Markdown and HTML, a tab with a form on the browser page, the search for boards
in the shop list, and the search for fewer saw settings.

## Start from the tray

The [tray](tray.md) is the smallest complete design, all in one file. Copy it and change the
copy. These steps make a crate:

1. Copy the file: `cp src/tray.py src/crate.py`.
2. In `src/crate.py`, replace `TRAY` with `CRATE` everywhere, set `VERSION = "1.0"`
   near the top, and change these four in the
   description at the end:

   ```python
   key="crate",
   name="Crate",
   script="crate.py",
   *file_options("crate"),
   ```

   A key of two words has an underscore, such as `shoe_shelf`; `file_options` then takes it
   with a hyphen, `shoe-shelf`.
3. Add it to `src/models.py`:

   ```python
   from crate import CRATE

   MODELS = {model.key: model for model in (
       BIRDHOUSE,
       SHOE_SHELF,
       TRAY,
       CRATE,
   )}
   ```

4. Run `python3 src/crate.py`, or start `python3 src/gui_server.py` and open the new tab.

It still draws a tray. Now change the sizes, parts, drawings and text, one at a time, and look
at the guide after each change.

## The four parts of a model

1. **The design** takes the entered values, works out the sizes and the parts, and raises
   `ValueError` with a sentence that says what to change when it cannot be built. It needs:
   - `board_pieces()`: the parts on each board, which `BoardPlan` gives you;
   - `outside`: width, depth and height in mm;
   - `warn`: a list of sentences about things that can be built but may not work well.
2. **The drawings** each return an `Svg`.
3. **The guide** puts headings, text, tables, steps and drawings into a `Guide`. Each
   drawing added with `figure` is also saved as a file. `index` puts a list of links to all
   sections where you call it, near the top.
4. **The description**, a `Model`, lists the options and connects the other three. Its
   `picture` names the drawing that the browser page shows above the form, and
   `note` can add a line below it.

In the tray these are the class `Tray`, the functions from `top_view` to `exploded_view`, the
function `guide`, and `TRAY`.

## From the tray to a more complex design

Add one thing at a time. For each, there is code to look at:

| You want | How | Look at |
|---|---|---|
| Another kind of part | Give it a letter in `NAMES` and `KINDS`, and add it to `self.parts` | `Tray.__init__` in `src/tray.py` |
| A number of parts that follows from the sizes | Calculate it in the design, and loop over it in the drawings and the guide | `self.slats` in `src/tray.py` |
| Screws that stay clear of each other | Calculate their places in the design, so that the drawing, the text and the tests use the same numbers | `corner_screws` and `slat_screws` in `src/tray.py` |
| A size you can leave empty | An `optional_size` option, worked out in `make_design` | `height` in `src/shoe_shelf.py` |
| Two styles of one design | A `choice` option, and a branch where the parts differ | `roof` in `src/birdhouse_guide.py` |
| Parts you can leave out | `bool` options; put those that exclude each other in one `group` | `diagonal` and `no_brace` in `src/shoe_shelf.py` |
| Slanted cuts or holes | Your own shapes for the pieces and your own cutting plan | `Piece` and `svg_cut_plan` in `src/birdhouse_guide.py` |
| Drawings of each step | One function for each drawing, placed beside its step with `figure` | `src/shelf/shoe_shelf_views.py` |

Split the file when it gets hard to find your way, at around 500 lines. The shoe shelf shows
how: `src/shoe_shelf.py` keeps the description and the command, and `src/shelf/` has a file
for the design, one for the drawings and one for the guide. Give your design a folder of its
own beside it.

Test the calculations that could go wrong in the workshop. `tests/test_tray.py` checks that
the parts add up to the outside size and that no two screws meet.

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
| What a board or a post can carry | `most_force`, `most_post_force` | `strength.py` |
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

Look at the drawings, and write a page for it in `docs/`, like [tray.md](tray.md). Then add the
model to `CASES` in `tests/test_golden.py` and run
`python3 -m tests.test_golden --update`. From then on a test fails when a change alters
the guide. Raise the model's `VERSION` whenever the design itself changes.
