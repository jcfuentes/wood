<img src="resources/woodpecker.svg" alt="Wood logo: the head of a woodpecker" width="96">

# wood

Three Python generators that write woodworking build guides, as a web page and as
Markdown with SVG drawings:

| Project | Run | Details |
|---|---|---|
| Birdhouse for tits, gable or flat roof | `python3 src/birdhouse_guide.py` | [docs/birdhouse.md](docs/birdhouse.md) |
| Shoe shelf with laminated legs | `python3 src/shoe_shelf.py` | [docs/shoe-shelf.md](docs/shoe-shelf.md) |
| Open tray with a slatted bottom | `python3 src/tray.py` | [docs/tray.md](docs/tray.md) |

All sizes are in millimetres. Commands written for the earlier centimetre
version need their sizes multiplied by 10; sizes that look like centimetres are
rejected with a hint.

Each design gets its own folder, `.artifacts/<birdhouse|shoe-shelf|tray>/<name>/`,
which can be moved or shared as a whole. Every file in it names the version of
the model that made it. Git ignores `.artifacts/`. Use
`--name` to name a design, `--out` to replace `.artifacts`, and `--help` to list
every option.

## Where things are

| Folder | What is in it |
|---|---|
| `src/` | The commands you run, `models.py` with the list of designs, and `gui_form.py` for the browser page |
| `src/shelf/` | The parts of the shoe shelf design: sizes, drawings and guide text |
| `src/common/` | Routines that every design uses |
| `resources/` | The browser page, the woodpecker icon and the drawings behind the ? buttons |
| `docs/` | A page for each design, how to add one, and the list of issues |
| `tests/` | The tests, with approved copies of guides in `tests/golden/` |

Run the commands from the main folder, as shown here. Guides are saved in `.artifacts/`
in the folder you run them from.

## What they draw

A guide has drawings of the whole piece, its parts and the cuts. These are
from guides made with the default settings.

### Birdhouse

<img src="tests/golden/birdhouse-gable/birdhouse-gable-views.svg" alt="Front view and side section of the birdhouse with a gable roof, with sizes" width="700">

### Shoe shelf

<img src="tests/golden/shelf-default/shelf-default-05_exploded.svg" alt="Exploded view of the shoe shelf with the name of each part" width="700">

### Tray

<img src="tests/golden/tray-default/tray-default-exploded-view.svg" alt="Exploded view of the tray with the name of each part" width="650">

## Browser interface

To configure a guide in a browser, start the local interface from the
repository directory:

```sh
python3 src/gui_server.py
```

Open <http://127.0.0.1:8765> and choose Birdhouse, Shoe shelf or Tray. The forms
include all the generators' options. The server only listens on the local
computer; stop it with Ctrl+C.

After you change the code or run `git pull`, click "Restart server and load new code" at the top
of the page. It does not download anything. The new code is tried first: if it has an error,
the page shows it and the old server keeps running. The sizes you entered stay in the forms.

The ? buttons beside the size, material and construction settings explain each one with a
drawing. The texts are at the end of `resources/index.html` and the drawings in
`resources/help/`; they show the default sizes, so update them if a default changes.

Above each form is a drawing of the piece. It follows the sizes you enter, and so
does the estimated maximum load below the shoe shelf. To get the
same drawing without the page, run `python3 src/preview.py shoe_shelf > shelf.svg`.

A guide opens in a new browser tab as soon as it is generated; clear "Open it in a new tab" if
you do not want that. The first time, your browser may ask to allow it. This works for guides
saved in `.artifacts/`, the standard folder. Each tab of the page also starts with links to
all guides you made for that design, newest first. Delete removes a guide with its drawings
and settings, after a confirmation. It cannot be undone, but your own files in that folder stay.

The page also lists the settings of the designs saved in `.artifacts/`, opens
their guides, and offers the list as Markdown to copy or download.

## Boards you can buy

`lumber.py` recalculates your design with each board a shop sells and lists the
ones it can be built from, with the number to buy and the price. It takes the
same options as the generators:

```sh
python3 src/lumber.py birdhouse --roof flat
python3 src/lumber.py shoe_shelf --width 800
```

The browser interface has the same list under "Where to buy wood", with a button
that puts a board's sizes into the form. The list holds one product so far,
[spruce boards from Meine Holzhandlung](https://meineholzhandlung.de/products/fichte-glattkantbretter-18mm).
Its prices and stock are a copy from the date shown, kept in `BOARDS`; update
them there.

## Fewer saw settings

Each different length means setting the saw jig again. `fewer_settings.py` looks
for small changes of size that make lengths equal, and lists what each one does to
the outside size and the number of boards. It takes the same options as the
generators:

```sh
python3 src/fewer_settings.py shoe_shelf
python3 src/fewer_settings.py shoe_shelf --limit 50 --width 800
```

A size moves by at most 30 mm unless you set `--limit`. The generators take that option too, so
each design can have its own limit; on the browser page it is "Largest size change". For the shelf it can change
the width, depth, robot clearance and level spacing (or the total height, if you set
that); for the birdhouse the wall height, because the other sizes follow from the
boards. The guides show the same suggestions beside the cutting order, and the
browser interface has them under "Fewer saw settings". Nothing changes until you
generate a guide with the new size. If nothing is found, the guides say so and name
the sizes that were checked. They also explain the search in short, with the design's
own lengths as the example.

[docs/fewer-settings.html](docs/fewer-settings.html) explains the calculation with
an example. Open it in a browser. Each design folder gets a copy, so the link in the
guide keeps working when the folder is moved. Its numbers are checked by the tests.

[docs/cutting-hints.html](docs/cutting-hints.html) has hints for sawing, with drawings: short
pieces, straight cuts and clean edges. The guides link to it in the same way.

## Golden ratio

`golden_ratio.py` compares the front, side and top of the shoe shelf with the golden ratio,
about 1.618. It takes the same options as `shoe_shelf.py`:

```sh
python3 src/golden_ratio.py --width 800
```

For the front it offers to change the width and keep the height, or the other way around;
for the side it does the same with the depth and the height. Each choice shows the number
of saw settings and boards, or the reason why it is not practical. A ratio within 1% counts
as golden, and within that margin the size that needs the fewest boards is chosen. The
browser interface has this under "Golden ratio" when the shoe shelf is open. The guides do
not mention it.

## Adding a furniture model

A model is one Python file in `src/` and one line in `src/models.py`. The
tray is the example to start from: [docs/new-model.md](docs/new-model.md) shows how to copy it
and how to grow it into a more complex design.

## Shared code

The files in this section are in `src/common/`, unless another folder is named.

`furniture.py` has `Model` and `Option`. Each design describes itself once with them, and
`src/models.py` lists the designs. The command lines, `src/lumber.py`,
`src/fewer_settings.py` and the browser page all read that description. `src/gui_form.py`
makes the tabs and forms from it and puts them into `resources/index.html`.

`boards.py` lays parts on boards and makes the cut list. `strength.py` chooses screw
lengths and estimates how far a board bends. `drawing.py` has the drawing canvas, the
exploded view and the cutting plan.

`guide_common.py` holds small routines:

- `fmt` formats dimensions consistently without unnecessary trailing zeroes.
- `exact` formats input values without rounding, so a design can be reproduced.
- `check_sizes` rejects sizes that cannot be right, or that look like centimetres.
- `design_folder` and `write_files` decide where a design is saved.
- `markdown_table` renders Markdown tables.
- `svg_document` wraps drawing markup in an SVG document, including the shared root
  element, metadata, definitions, and optional XML header.

`guide_document.py` holds a guide's content as a list of headings, text, tables
and figures, and writes that list as Markdown or HTML, with an index of the sections. To change a guide's
wording, edit `guide_content` in `src/birdhouse_guide.py` or `build` in
`src/shelf/shoe_shelf_guide.py`; both formats follow.

`cutting_order.py` groups the pieces on all boards by length, longest first, and
writes that as the cutting order both guides show: one setting of the saw jig's
length stop per length.

`brand.py` adds the woodpecker icon from `resources/` to the guides and drawings.
If you change `woodpecker.svg`, export `woodpecker.png` again at 180 x 180 pixels.

`guide_settings.py` describes a design's settings. Each guide is saved with a
`<name>-settings.json` file; the guide's settings table and the browser summary
are both written from that data. Guides made without one are listed by name.

The birdhouse draws with its own `Canvas`, because its drawings have another style. New
models should use `drawing.py`.

## Tests

```sh
python3 -m unittest
```

`tests/golden/` holds approved copies of complete guides. A test fails when the
output changes. If the change is intended, raise the model's version as described
in its page under `docs/`, look at the new drawings, then update the copies and
commit them with the code:

```sh
python3 -m tests.test_golden --update
```

The drawings at the top of this page are two of these copies, so they always show
the current designs.

Open work is listed in [docs/ISSUES.md](docs/ISSUES.md).
