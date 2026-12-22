# wood

## Build-guide generators

`shoe_shelf.py` remains the shoe-shelf command-line entry point; its design
calculations, views, and Markdown assembly live in `shoe_shelf_model.py`,
`shoe_shelf_views.py`, and `shoe_shelf_markdown.py`. `birdhouse_guide.py`
remains the birdhouse entry point and uses `guide_common.py` for shared number
formatting, Markdown tables, and SVG document wrapping.

Run the guide regression tests with:

```sh
python -m unittest discover -s tests
```

If the birdhouse generator grows further, a natural next split is
`birdhouse_model.py`, `birdhouse_views.py`, `birdhouse_markdown.py`, and
`birdhouse_cli.py`; both generators can continue sharing common rendering and
formatting helpers from `guide_common.py`.