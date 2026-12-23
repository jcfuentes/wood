# wood

## Build-guide generators

The two Python command-line scripts generate woodworking build guides as
Markdown and SVG:

```sh
python3 shoe_shelf.py
python3 birdhouse_guide.py
```

Both accept `--help` for the full list of parameters. For example, the shelf
supports changing its dimensions and embedding SVGs in the guide, while the
birdhouse supports gable or flat roofs:

```sh
python3 shoe_shelf.py --width 50 --levels 4 --out my-shelf
python3 shoe_shelf.py --inline
python3 birdhouse_guide.py --width 19 --length 150 --roof flat --name tit-box
```

### Browser interface

To configure either guide in a browser, start the local interface from the
repository directory:

```sh
python3 gui_server.py
```

Open <http://127.0.0.1:8765> and choose Birdhouse or Shoe shelf. The forms
include the generators' options, including output folder and file name. The
server only listens on the local computer; stop it with Ctrl+C. The page also
includes a wood-grain mark, a sourcing section scaffold for retailer links,
and a refreshable Markdown summary of saved guide configurations in
`.artifacts/`. The summary can be copied or downloaded as Markdown.

### Shoe shelf

`shoe_shelf.py` is the CLI and file writer. It parses and validates options,
creates `Params` and `Shelf`, then calls the guide builder. The shelf design
and output are separated by responsibility:

| File | Responsibility |
|---|---|
| `shoe_shelf.py` | CLI options, input validation, and writing generated files |
| `shoe_shelf_model.py` | Shelf geometry, parts and cut lists, board packing, hardware counts, and design checks |
| `shoe_shelf_views.py` | SVG primitives and the shelf views, assembly drawings, and cutting plan |
| `shoe_shelf_markdown.py` | Builds the Markdown guide and associates its illustrations with generated SVGs |

By default, the shelf writes `shoe-shelf-guide.md` and numbered SVGs into
`.artifacts/`. Use `--name` and `--out` to change the filename prefix and
directory. `--inline` embeds the SVG markup in the Markdown instead of writing
separate SVG files. `--robot-height` sets the robot vacuum height used by the
clearance warning.

### Birdhouse

`birdhouse_guide.py` currently contains the birdhouse model, SVG drawing
functions, Markdown assembly, and CLI. Its `Design` builds and validates the
pieces, holes, and board cut plan. The SVG functions render the cutting plan
and assembled views; `markdown` combines those filenames with the cut list,
assembly instructions, and maintenance guide. The CLI writes
`<name>-guide.md`, `<name>-cut-plan.svg`, and `<name>-views.svg` into
`.artifacts/` by default. Both generators accept `--out` to select another
directory. Generated artifacts are ignored by Git.

### Shared code

`guide_common.py` holds the routines both generators use:

- `fmt` formats dimensions consistently without unnecessary trailing zeroes.
- `markdown_table` renders Markdown tables.
- `svg_document` wraps each generator's drawing markup in an SVG document,
  including the shared root element, metadata, definitions, and optional XML
  header.

The drawing primitives and geometry stay specific to each design: for example,
the shelf's `Svg` class and the birdhouse's `Canvas` transform are separate.
This keeps common document formatting reusable without coupling the shelf and
birdhouse drawing logic.

Run the guide regression tests with:

```sh
python3 -m unittest discover -s tests
```

If the birdhouse generator grows further, a natural next step is to move its
design, SVG views, Markdown builder, and CLI into `birdhouse_model.py`,
`birdhouse_views.py`, `birdhouse_markdown.py`, and `birdhouse_cli.py`. Those
modules can continue using `guide_common.py` for shared formatting and SVG
document generation.