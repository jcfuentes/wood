# Tray

`src/tray.py` generates a build guide for an open tray with a slatted bottom, built from
boards of one size (18 x 93 mm by default).

```sh
python3 src/tray.py
python3 src/tray.py --width 600 --depth 400 --load 15 --name breakfast
```

All dimensions are in millimetres. With the default sizes, one board of 3000 mm is enough.

It is also the smallest complete design here. [new-model.md](new-model.md) uses it as the
example for making your own.

## How it is built

- The front and the back run over the full width. The two ends fit between them.
- The bottom slats lie under this frame, over the full width, and are screwed to the ends.
- Every part keeps the full board width and has square ends, so all cuts are crosscuts.

## Output

In `.artifacts/tray/<name>/`:

- `<name>-guide.html`: the whole guide with its drawings in one file, to open or print
- `<name>-guide.md`: the same guide for Markdown readers: cut list, what you need, assembly, and checklist
- `<name>-settings.json`: the settings and model version, for the browser summary
- `fewer-settings.html`: how the suggestions for fewer saw settings are calculated, the same page for every design
- `cutting-hints.html`: how to cut short pieces, straight lines and clean edges, the same page for every design
- `<name>-exploded-view.svg`, `<name>-top-view.svg`, `<name>-side-view.svg` and `<name>-cutting-plan.svg`: the drawings

## What it checks

- **Corner screws.** The screws of the bottom come up into the ends, and those of the front
  and back go in from the side. They are kept at least 10 mm apart in height. That needs a
  board width of 74 mm for boards 18 mm thick; narrower boards are refused with a reason.
- **Thickness.** Boards thinner than 12 mm are refused, because the screws would split them.
- **Bottom.** At least two slats must fit in the depth. The guide warns when `--load` (10 kg
  by default) would bend the bottom too much.

These are rules of thumb. The tray has no handles, so lift it from below.

## Model version

`VERSION` in `src/tray.py` is the version of this design. It is shown in the guides, below
every separate drawing and in the settings file. Raise it in the same commit as a change to
the design:

- First number (1.0 to 2.0): the same settings now give different parts, sizes,
  holes or screws, so do not mix pieces from the old and new cut lists.
- Second number (1.0 to 1.1): the parts are the same, but the instructions or
  drawings changed, or there is a new option.

| Version | Change |
|---|---|
| 1.0 | First version |
| 1.1 | How to cut short pieces safely |
