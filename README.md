<img src="resources/woodpecker.svg" alt="Wood logo: the head of a woodpecker" width="96">

# wood

Two Python generators that write woodworking build guides, as a web page and as
Markdown with SVG drawings:

| Project | Run | Details |
|---|---|---|
| Birdhouse for tits, gable or flat roof | `python3 birdhouse_guide.py` | [docs/birdhouse.md](docs/birdhouse.md) |
| Shoe shelf with laminated legs | `python3 shoe_shelf.py` | [docs/shoe-shelf.md](docs/shoe-shelf.md) |

All sizes are in millimetres. Commands written for the earlier centimetre
version need their sizes multiplied by 10; sizes that look like centimetres are
rejected with a hint.

Each design gets its own folder, `.artifacts/<birdhouse|shoe-shelf>/<name>/`,
which can be moved or shared as a whole. Every file in it names the version of
the birdhouse or shoe shelf model that made it. Git ignores `.artifacts/`. Use
`--name` to name a design, `--out` to replace `.artifacts`, and `--help` to list
every option.

## What they draw

A guide has drawings of the whole piece, its parts and the cuts. These two are
from guides made with the default settings.

### Birdhouse

<img src="tests/golden/birdhouse-gable/birdhouse-gable-views.svg" alt="Front view and side section of the birdhouse with a gable roof, with sizes" width="700">

### Shoe shelf

<img src="tests/golden/shelf-default/shelf-default-05_exploded.svg" alt="Exploded view of the shoe shelf with the name of each part" width="700">

## Browser interface

To configure either guide in a browser, start the local interface from the
repository directory:

```sh
python3 gui_server.py
```

Open <http://127.0.0.1:8765> and choose Birdhouse or Shoe shelf. The forms
include all the generators' options. The server only listens on the local
computer; stop it with Ctrl+C.

The ? buttons beside the material and construction settings explain each one with a
drawing. The texts are at the end of `index.html` and the drawings in
`resources/help/`; they show the default sizes, so update them if a default changes.

The page also lists the settings of the designs saved in `.artifacts/`, opens
their guides, and offers the list as Markdown to copy or download.

## Boards you can buy

`lumber.py` recalculates your design with each board a shop sells and lists the
ones it can be built from, with the number to buy and the price. It takes the
same options as the generators:

```sh
python3 lumber.py birdhouse --roof flat
python3 lumber.py shoe_shelf --width 800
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
python3 fewer_settings.py shoe_shelf
python3 fewer_settings.py shoe_shelf --limit 50 --width 800
```

A size moves by at most 30 mm unless you set `--limit`. For the shelf it can change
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

## Shared code

`guide_common.py` holds the routines both generators use:

- `fmt` formats dimensions consistently without unnecessary trailing zeroes.
- `exact` formats input values without rounding, so a design can be reproduced.
- `design_folder` and `write_files` decide where a design is saved.
- `markdown_table` renders Markdown tables.
- `svg_document` wraps each generator's drawing markup in an SVG document,
  including the shared root element, metadata, definitions, and optional XML
  header.

`guide_document.py` holds a guide's content as a list of headings, text, tables
and figures, and writes that list as Markdown or HTML. To change a guide's
wording, edit `guide_content` in `birdhouse_guide.py` or `build` in
`shoe_shelf_guide.py`; both formats follow.

`cutting_order.py` groups the pieces on all boards by length, longest first, and
writes that as the cutting order both guides show: one setting of the saw jig's
length stop per length.

`brand.py` adds the woodpecker icon from `resources/` to the guides and drawings.
If you change `woodpecker.svg`, export `woodpecker.png` again at 180 x 180 pixels.

`guide_settings.py` describes a design's settings. Each guide is saved with a
`<name>-settings.json` file; the guide's settings table and the browser summary
are both written from that data. Guides made without one are listed by name.

The drawing primitives and geometry stay specific to each design: the shelf's
`Svg` class and the birdhouse's `Canvas` transform are separate.

## Tests

```sh
python3 -m unittest discover -s tests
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

Open work is listed in [ISSUES.md](ISSUES.md).
