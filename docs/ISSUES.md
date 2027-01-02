# Issue backlog

Open items captured from project feedback.

## ISSUE-001: Standardize dimensions on millimeters

**Status: fixed.**

Measurements currently mix centimeters and millimeters across the birdhouse
and shoe shelf interfaces, scripts, and generated guides. Use millimeters
consistently throughout both projects, including inputs, labels, validation,
calculations, derived dimensions, and generated documentation.

## ISSUE-002: Make guide content work in HTML and Markdown

**Status: fixed.** Guides are described once and written as both formats.

The Markdown guide text does not render well when shown in the HTML interface.
Find a representation and rendering approach that supports both HTML and
Markdown cleanly, without making the guide content dependent on either format.

## ISSUE-003: Match configured designs to purchasable lumber

**Status: fixed** for this product, with prices and stock of 2026-12-23. More
shops can be added to `lumber.py`.

Add the lumberyard product found by the user to the local wood-sourcing
section:

- [Fichte Glattkantbretter, 18 mm](https://meineholzhandlung.de/products/fichte-glattkantbretter-18mm)

Investigate the product's selectable dimensions and provide a way to match
available stock to the configured shoe shelf and birdhouse designs. Confirm
which options satisfy each design before presenting them as a match.

## ISSUE-004: Define Wood branding and a woodpecker icon

**Status: fixed.** The icon is in `resources/`.

Define the app's visual identity around the name **Wood**, including a
woodpecker logo/icon. Use it as the browser app icon (favicon) and in the GUI
and generated guide artifacts. Store the icon and any supporting assets in a
top-level `resources/` folder so the project has a clear place for shared
visual resources.

## ISSUE-032: Show the logo and drawings in the README

**Status: fixed.** The drawings are the approved copies in `tests/golden/`.

The README has no pictures, not even the woodpecker logo, so it does not show
what the project makes. Add the logo and a drawing of the shoe shelf and the
birdhouse. Use drawings the scripts generate, so that they do not go out of date.

## ISSUE-033: Put the files in folders

**Status: fixed.** The README has a table of the folders.

Almost every file was in the main folder. Put the code in `src/`, with the routines every
design uses in `src/common/` and the parts of the shoe shelf in `src/shelf/`, the browser
page in `resources/` and this list in `docs/`. The guides, the browser page and the options
stay the same. Only the commands change: `python3 shoe_shelf.py` is now
`python3 src/shoe_shelf.py`, and the shoe shelf guide quotes it that way. Issues before
this one name files without their folder.

## ISSUE-034: Make the tray a real design

**Status: fixed.** `src/tray.py`, with its page in `docs/tray.md`.

The tray was only a sample in `examples/`, so it was not on the browser page or in the README,
and nothing showed what it looks like. Make it a design like the birdhouse and the shoe shelf,
with full assembly instructions, and use it as the example for more complex designs.

Its first version drilled the screws of the corners and of the bottom without a fixed place,
and they could meet inside the ends. Their places are now calculated, drawn and tested.

## ISSUE-035: Show what you can build on the browser page

**Status: fixed.** Each tab opens with a drawing, made by `src/preview.py`.

The page had only forms, so you could not see what a design looks like before generating a
guide. Show a drawing of each design above its form, and draw it again when a size changes.
When the sizes cannot be built, say why.

## ISSUE-043: Open a new guide straight away

**Status: fixed.** A new guide opens in a new tab, unless you switch that off beside the
button that generates it. Links that open a new tab have an arrow.

Opening a guide after generating it took another click, and the links to earlier guides did
not look like something to press. If the browser blocks the new tab, the page says so and
the button of ISSUE-039 is still there.

## ISSUE-044: Delete a saved design from the browser page

**Status: fixed.** Each guide in the list has a Delete button, which asks for confirmation.

Trying out sizes leaves many designs behind, and they could only be removed by finding their
folders in `.artifacts/`. Delete only the files that Wood made there: when you have put
something else in the folder, keep that and say so.

## ISSUE-037: Estimate the maximum load of the shoe shelf

**Status: fixed.** Shown below the drawing on the browser page, and at the top and in the checks of the guide.
`docs/shoe-shelf.md` explains the calculation.

The load per level was only an entered value for the bending check, so nothing said how much
the shelf can carry. Estimate it from the sizes: what the slats, rails and legs can take, with
a safety margin, for each level and for the whole shelf.

## ISSUE-038: Add an index to the guides

**Status: fixed.** Every guide starts with links to its sections, in the web page and in the
Markdown file.

The guides are long, above all the one for the shoe shelf, and there was no way to go
straight to a section. List all sections at the top as links. The parts, drawings and
instructions stay the same, so the model versions do too.

## ISSUE-039: Make it easy to open a new guide in the browser

**Status: fixed.** A button below the form opens the guide in a new tab.

After generating a guide, the browser page only showed a small text link above the list of
files, which was easy to miss. Show it as a button that says what it does. As before, it is
only there for guides in `.artifacts/`, because the server opens no files elsewhere.

## ISSUE-040: List the guides you already have on the browser page

**Status: fixed.** Each tab starts with links to the guides made for that design, newest first.

The button of ISSUE-039 is gone after a reload, and the links to earlier guides were far down
the page, between long tables of settings. List them at the top of the tab, each opening in
a new browser tab.

## ISSUE-041: Cut and check the spacers of the shoe shelf first

**Status: fixed.** The spacers are in the cut list and come first in the cutting order, with a
check before the rest is cut. `--spacer-sets` sets how many.

The guide used spacers to glue the legs but never said to cut them. They are small, so they
should be cut first, while the boards are long and easy to clamp. Show how to check that they
are right, and allow more than one set to glue several legs at the same time.

## ISSUE-042: Cut short pieces safely, and give cutting hints

**Status: fixed.** The cutting order of every guide says how to test the clamps for short pieces
and what to do without the jig. `docs/cutting-hints.html` has more hints, with drawings.

The clamps of the Kreg station may not hold pieces of 120 mm, and its manual gives no smallest
length. Say how to find out, and describe a safe way to cut them with a hand circular saw and
without the jig. Put other hints for cutting on a separate page that the guides link to.

## ISSUE-045: Show the cutting setups in 3D, and how to use the Kreg station

**Status: fixed.** `docs/cutting-hints.html` has a 3D drawing of the straight guide, and a section
on the Kreg Crosscut Station with a 3D drawing and its steps.

The view from above did not make clear how the straight guide lies on the board. The page also
gave one blade depth for everything, while Kreg's manual asks for 2 inches in its station.

## ISSUE-046: Restart the server from the browser page

**Status: fixed.** "Restart server and load new code" is at the top of the page.

The server keeps the code it started with, so after a change or a `git pull` it had to be
stopped and started in its terminal. Restart it from the page, on Windows and on the Mac, and
keep the sizes in the forms. If the new code has an error, say which and keep the old server.

## ISSUE-036: Keep the drawings sharp on a normal screen

**Status: fixed.** Drawings show at full size, with level and upright lines on whole pixels.

The browser page shrank the drawings, so on a screen without the high resolution of a Mac
their thin lines and small texts became pale and uneven. Show them at full size there and in
the guides, and let level and upright lines start on a whole pixel.

## ISSUE-005: Show roof cut angles and suggest a cutting jig

**Status: fixed.** Both roof styles show their cut angles on the drawings and in
the guide, with a jig as a tip.

The birdhouse drawings do not make the roof cuts and their angles clear. Show
the relevant cut angle and orientation for both roof styles: the 45° gable
and the sloped flat roof. Add a practical hint in the guide to use a suitable
jig for accurate, repeatable cuts, with the [Kreg Mobile Project Center
Crosscut Station](https://www.kregtool.com/de/produkte/saegesysteme/fuer-handkreissaegen/mobile-kappstation/KMA4100.html)
as an example reference.

## ISSUE-006: Organize generated artifacts into per-design folders

**Status: fixed.** Guides made earlier stay where they are and still show in the
summary.

All generated guides and drawings currently share the `.artifacts/` folder.
Use a structure such as `.artifacts/<generator>/<design-name>/` to keep each
design's files together, for example:

```text
.artifacts/
  birdhouse/
    tit-box/
      tit-box-guide.md
      tit-box-cut-plan.svg
      tit-box-views.svg
  shoe-shelf/
    entryway/
      entryway-guide.md
      entryway-01_front.svg
      ...
```

Keep each Markdown guide beside its referenced figures and retain relative
figure links (for example, `tit-box-cut-plan.svg`) so links continue to work
when the whole design folder is moved or shared. Update the GUI's artifact
summary to discover Markdown files recursively and show their paths relative
to `.artifacts/`.

## ISSUE-007: Refresh saved configurations after generating a guide

**Status: fixed.**

The saved-configuration summary is loaded at page startup and only refreshed
when its refresh button is clicked. Refresh it automatically after successful
guide generation so the displayed summary does not remain stale.

## ISSUE-008: Avoid recording absolute output paths in shared guides

**Status: fixed.**

The generated configuration tables include the output folder selected in the
GUI or CLI. An absolute path can disclose a local username and filesystem
layout when a guide is shared. Omit this value or store a safe, normalized
path that does not reveal machine-specific directories.

## ISSUE-009: Make shoe-shelf brace controls mutually exclusive

**Status: fixed.**

The GUI allows both "Diagonal back brace" and "Omit the back brace" to be
selected at once. The model silently omits the brace, ignoring the diagonal
selection. Present these as mutually exclusive choices or reject conflicting
input with a clear validation message.

## ISSUE-010: Make saved-configuration parsing robust

**Status: fixed.** Guides without a settings file are listed by name only.

The GUI summary currently extracts configuration from human-readable Markdown
using exact English headings, regular expressions, and simple pipe splitting.
This is brittle when guide wording or formatting changes, and values
containing `|` can break the generated summary table. Prefer structured
configuration metadata as the source of truth and generate Markdown from that
data. Coordinate with ISSUE-006 for recursive discovery of nested guides.

## ISSUE-011: Add HTTP integration tests for the GUI server

**Status: fixed.**

Most GUI tests call helper functions directly or inspect HTML strings. Add
request-level tests for the summary and generation endpoints, including
successful responses and representative invalid-request/error cases, so
handler behavior is covered independently of the helpers.

## ISSUE-012: Catch unintended changes to guides and drawings

**Status: fixed.**

The tests checked that files exist and parse, not what they show, so a drawing
could be badly wrong and still pass. Compare complete generated guides with
approved copies. Drawings must be identical on every run for this to work.

## ISSUE-013: Run the tests on GitHub

**Status: fixed.**

Nothing runs the tests automatically. Run them on every push and pull request.

## ISSUE-014: Match the shelf's screw count to its marking sheet

**Status: fixed.**

The marking sheet showed every block screw, but the hardware list left out the
ones under the back brace, and the guide never said to skip them. Mark those
holes on the sheet and name the legs they apply to.

## ISSUE-015: Describe the shelf that was actually configured

**Status: fixed.**

The shelf guide said "2x5" and used 4x35 screws for every stock size. In 18 mm
boards that left 1 mm of wood over the screw tip. A one-level shelf with a set
total height also gave two different robot clearances. Use the real profile and
clearance, and choose screw lengths from the stock thickness.

## ISSUE-016: Check the host name on every GUI request

**Status: fixed.**

Generating a guide refused requests for another host name, but reading the
saved-configuration summary did not. A website could have used that to read
saved settings while the GUI was running.

## ISSUE-017: Show readable errors in the browser

**Status: fixed.**

Invalid values showed the command-line usage text on the page, and an unusable
output folder showed a Python traceback. Show one plain message, and keep the
technical details in the terminal.

## ISSUE-018: Version the birdhouse and shoe shelf models

**Status: fixed.** Both start at 1.0. The pages in `docs/` say when to raise it.

A saved guide or drawing does not say which version of the model made it, so
after a change to a design it is unclear whether an older cut list still
matches. Give the birdhouse and the shoe shelf their own version numbers and
include them in everything generated: the guides, each separate drawing, the
settings file, and the summary in the browser.

## ISSUE-019: Give a cutting order with one jig setting per length

**Status: fixed.** Both guides have a cutting order, and the cutting plans show
the setting number of every piece.

The guides list the pieces board by board, so with the circular saw in the
[Kreg Crosscut Station](https://www.kregtool.com/de/produkte/saegesysteme/fuer-handkreissaegen/mobile-kappstation/KMA4100.html)
the length has to be set again for almost every piece. Order the cuts by length
instead: set the longest length, cut every piece of that length from all the
boards, then set the next length, and so on. Name the board each piece comes
from, so that enough is left on every board for the shorter pieces, and use no
more boards than before.

## ISSUE-020: Suggest sizes that need fewer jig settings

**Status: fixed.** `fewer_settings.py`, the guides and the browser page suggest
them.

Two parts can have almost the same length, such as the 279 mm rails and 270 mm
blocks of the default shoe shelf, and still need separate settings. Recognize
this and recommend a change to the parameters that brings the number of settings
down, even if it gives up some of the original dimensions. Calculate it in the
scripts. Show how far each suggestion moves from the chosen sizes, and never
suggest a design that cannot be built or that gives a new warning.

## ISSUE-022: Explain the stock and construction settings with drawings

**Status: fixed.** A ? button beside each of these settings opens a balloon with
a drawing. The drawings are in `resources/help/`.

The stock and construction settings on the browser page are not always easy to
understand. "Rail fit tolerance: amount rails are cut shorter than pockets", for
example, does not say what a pocket is or why the rail must be shorter. Explain
each setting in a balloon with an SVG drawing and plain words, for the shoe shelf
and for the materials of the birdhouse.

## ISSUE-023: Explain the search for fewer settings, and say when there are none

**Status: fixed.** `docs/fewer-settings.html` explains it. The guides explain it in
short, and they and the browser page link to it.

The guides suggest sizes that need fewer jig settings, but not how they are found.
Explain the calculation in a static HTML page and refer to it. When no suggestion is
found, the guides say nothing, which looks the same as not having checked. State
explicitly that fewer settings are not possible, and within which limits.

## ISSUE-024: Explain the shelf dimensions with drawings

**Status: fixed.** Each shelf dimension has a ? button with a drawing, like the other
settings.

ISSUE-022 explained the stock and construction settings, but not the dimensions of
the shoe shelf. "Clear height" and "Floor to lowest rail", for example, do not say
where to measure, and it is not clear that the back brace comes on top of the outer
depth. Explain each entry in the same kind of balloon.

## ISSUE-025: Choose how far a size may move for fewer saw settings

**Status: fixed.** `--limit` works with both generators, and the browser page has
"Largest size change" for each project.

The search for fewer saw settings moves each size by at most 30 mm. Some projects have
room for more, and others must fit an exact space. Only the command line of
`fewer_settings.py` could change this, and the guides always used 30 mm. Make it a
setting of each design, save it with the other settings, and name the chosen value in
the guide.

## ISSUE-026: Trim one end of the boards for the shoe shelf too

**Status: fixed.** The shelf has the same end trim setting as the birdhouse, 10 mm by
default.

The birdhouse plan cuts a strip off one end of every board, but the shoe shelf plan
started at the end as delivered and only said to check that it is square. That has
nothing to do with the width of the pieces: the end of a board goes against the stop of
the saw jig, so an end that is not square makes the first piece wrong in both designs.
Give the shelf the same setting, leave room for the strip and its saw cut in the cutting
plan, and let 0 turn it off.

## ISSUE-027: Describe each furniture model in one place

**Status: fixed.** `furniture.py` has `Model` and `Option`, and `models.py` lists the models.

Adding a piece of furniture meant repeating it in seven places: the command line, the
file writing, the settings table, the board finder, the search for fewer saw settings,
the browser server's list of parameters, and the page. The birdhouse and the shoe shelf
had their own copies of the first three. Describe a model once and let everything read
that description. The guides must not change.

## ISSUE-028: Make the browser forms from the model descriptions

**Status: fixed.** `gui_form.py` makes the tabs and forms.

Every option of every model was written a second time as HTML in `index.html`, with its
own default, and the page's script knew the birdhouse and the shoe shelf by name. Make
the tab and form of each model from its description (ISSUE-027), so a new model appears
on the page without any HTML. The page must look and work as before.

## ISSUE-029: Move the routines any furniture needs out of the shoe shelf

**Status: fixed.** `boards.py`, `strength.py` and `drawing.py` hold them, and
`guide_common.py` has the check of the entered sizes.

Laying parts on boards, the cut list, choosing screws, the bending check, the drawing
canvas, the exploded view and the cutting plan drawing were written for the shoe shelf
only, and the birdhouse had its own copy of the first. Move them into modules that a new
model can use. The birdhouse keeps its own drawings, because their style is different and
the guides must not change.

## ISSUE-030: Show how to add a furniture model

**Status: fixed.** `docs/new-model.md` explains it. The tray it uses as the example became a
real design in ISSUE-034.

The common routines only help if it is clear how to use them. Give a working example and
short instructions, and test that following them gives a working command, guide, board
list, saw settings search and browser form. The example is not on the browser page.

## ISSUE-031: Compare the shoe shelf with the golden ratio

**Status: fixed.** `golden_ratio.py` and the browser page compare the shelf and list the
sizes that reach the golden ratio.

Show how far the width, depth and height of the shoe shelf are from the golden ratio, in
the same way as the search for fewer saw settings. For the front, offer to change the
width and keep the height, or the other way around, and do the same with the depth and
the height for the side. Where that is not practical, say why. Show what each change does
to the saw settings and the boards. Explain in a balloon what the golden ratio is and why
it is said to please the eye, including that the evidence for it is mixed. The birdhouse
does not need this.
