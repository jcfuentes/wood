"""What every furniture model has in common: its options, its files and its command line.

A model is one Model object. The command line, the board finder, the search for fewer saw
settings and the browser page all read it, so an option or a model is described only once.
docs/new-model.md shows how to add one.
"""

import argparse
import sys
from dataclasses import dataclass, field
from typing import Callable, Optional

from common.brand import sign_drawing
from common.cutting_order import HINTS
from common.guide_common import design_folder, design_name, write_files
from common.guide_document import to_markdown, to_page
from common.guide_settings import SUFFIX, setting, settings_file
from fewer_settings import EXPLANATION, LIMIT, check_limit, suggest

FILES = "Generated files"                        # form section with the name and the output folder
TYPES = {"size": float, "optional_size": float, "float": float, "int": int, "name": design_name, "path": str}


@dataclass(frozen=True)
class Option:
    """One value a person can set, on the command line and on the browser form."""
    name: str                                    # width gives args.width and --width
    kind: str                                    # size (more than 0), optional_size, float, int, choice, bool, name or path
    default: object
    help: str                                    # for --help; the default is added to it
    label: str                                   # on the form, and in the settings table unless saved_as is set
    hint: str = ""                               # small text under the field
    section: str = "Design"                      # heading on the form
    unit: str = ""
    short: str = ""                              # such as -w
    choices: dict = field(default_factory=dict)  # {value: text on the form}
    group: str = ""                              # of the options in one group, only one can be switched on
    balloon: str = ""                            # explanation in resources/index.html with id help-<balloon>
    placeholder: str = ""
    saved_as: str = ""

    @property
    def long(self):
        return "--" + self.name.replace("_", "-")

    @property
    def flags(self):
        return [self.short, self.long] if self.short else [self.long]

    def add_to(self, parser):
        if self.kind == "bool":
            parser.add_argument(*self.flags, action="store_true", help=self.help)
            return
        shown = f"{self.default:g}" if isinstance(self.default, (int, float)) else self.default
        kind = {"choices": list(self.choices)} if self.kind == "choice" else {"type": TYPES[self.kind]}
        parser.add_argument(*self.flags, default=self.default, **kind,
                            help=self.help if self.default is None else f"{self.help} (default {shown})")


# ----------------------------------------------------------------------------
# options every model needs, or can use
# ----------------------------------------------------------------------------
def kerf_option(section):
    return Option("kerf", "float", 3.0, "saw kerf in mm", "Saw kerf", "Width removed by the saw blade.",
                  section, "mm", balloon="kerf")


def trim_option(section):
    return Option("trim", "float", 10.0, "mm cut off one end of each board first, 0 for none", "End trim",
                  "Cut off one end of each board first; 0 for none.", section, "mm", balloon="end-trim")


def limit_option(section):
    return Option("limit", "float", LIMIT, "how far one size may change in the search for fewer saw settings, in mm",
                  "Largest size change", "How far a size may move to save saw settings.", section, "mm",
                  balloon="size-limit", saved_as="Largest size change for fewer saw settings")


def file_options(name):
    """The design's name and the output folder. name: the default design name, the model's key with hyphens."""
    return (
        Option("name", "name", name, "design name, used for its folder and files", "Design name",
               "Letters, numbers, dots, underscores, hyphens.", FILES),
        Option("out", "path", ".artifacts", f"output folder; files go to <folder>/{name}/<name>/", "Output folder",
               "Each design gets its own folder inside it.", FILES, short="-o"),
    )


# ----------------------------------------------------------------------------
# model
# ----------------------------------------------------------------------------
@dataclass(frozen=True)
class Model:
    """A piece of furniture that guides can be made for.

    make_design(args) returns the design, or raises ValueError with a readable reason when it cannot
    be built. A design needs three things: board_pieces(), the (name, length) pairs on each board, longest
    first; outside, its width, depth and height in mm; and warn, a list of warnings. It can also have
    cut_first, a length that lies before the longest one on the boards.
    """
    key: str                                     # such as shoe_shelf, on the command line and in requests
    name: str                                    # such as Shoe shelf
    version: str                                 # of the design, not of the program
    script: str                                  # file in src/ that runs this model
    description: str                             # for --help
    options: tuple                               # in the order of the form; limit_option and file_options are required
    board: dict                                  # options that hold a board's {"thickness", "width", "length"}
    make_design: Callable                        # (args) -> design
    title: Callable                              # (design) -> title of the guide
    guide: Callable                              # (design, args, suggestions) -> Guide
    adjustable: Callable                         # (args) -> {option name: label} of sizes that may change for fewer settings
    report: Callable                             # (design, args) -> one line for the terminal
    picture: str                                 # drawing of the whole piece for the browser page: its file name without <name>- and .svg
    settings: Optional[Callable] = None          # (design, args) -> settings to save; without it, all options
    note: Optional[Callable] = None              # (design) -> one line below that drawing, such as what the piece can carry
    intro: str = "All dimensions are in millimetres."      # on the form

    def __post_init__(self):
        names = [option.name for option in self.options]
        for problem, wrong in (
            ("options used twice", {name for name in names if names.count(name) > 1}),
            ("missing options", ({"limit", "name", "out"} | set(self.board.values())) - set(names)),
            ("unknown kinds of option", {option.kind for option in self.options} - {*TYPES, "choice", "bool"}),
            ("missing board sizes", {"thickness", "width", "length"} - set(self.board)),
        ):
            if wrong:
                raise ValueError(f"model {self.key}: {problem}: {', '.join(sorted(wrong))}")

    @property
    def folder(self):
        """Folder for this model's designs."""
        return self.key.replace("_", "-")

    @property
    def label(self):
        """Name and version, as shown in every file."""
        return f"{self.name} model {self.version}"

    def parse_arguments(self, argv=None):
        parser = argparse.ArgumentParser(description=self.description)
        groups = {}
        for option in self.options:
            if option.group and option.group not in groups:
                groups[option.group] = parser.add_mutually_exclusive_group()
            option.add_to(groups.get(option.group, parser))
        args = parser.parse_args(argv)
        for option in self.options:
            value = getattr(args, option.name)
            if option.kind in ("size", "optional_size") and value is not None and value <= 0:
                parser.error(f"{option.long} must be positive")
        check_limit(parser, args.limit)
        return args

    def suggest_sizes(self, args):
        """Nearby sizes that need fewer length settings on the saw jig."""
        return suggest(self.make_design, args, self.adjustable(args), args.limit)

    def design_settings(self, design, args):
        """Lines for the settings table and the settings file."""
        if self.settings:
            return self.settings(design, args)
        return [option_setting(option, getattr(args, option.name)) for option in self.options if option.name != "out"]

    def preview(self, args):
        """SVG text of the drawing that shows the whole piece."""
        figures = self.guide(self.make_design(args), args, None).figures()
        return figures[f"{args.name}-{self.picture}.svg"]

    def preview_note(self, args):
        """The line below that drawing, or nothing."""
        return self.note(self.make_design(args)) if self.note else ""

    def files(self, args):
        """(design, {file name: text}) of everything a design consists of."""
        design = self.make_design(args)
        guide = self.guide(design, args, self.suggest_sizes(args))
        title = self.title(design)
        inline = getattr(args, "inline", False)
        files = {
            f"{args.name}-guide.md": to_markdown(guide, embed=inline),
            f"{args.name}-guide.html": to_page(guide, title),
            EXPLANATION.name: EXPLANATION.read_text(encoding="utf-8"),      # the guide links to both
            HINTS.name: HINTS.read_text(encoding="utf-8"),
            args.name + SUFFIX: settings_file(self.folder, self.version, title, args, self.design_settings(design, args)),
        }
        if not inline:
            files.update({name: sign_drawing(svg, self.label) for name, svg in guide.figures().items()})
        return design, files

    def main(self, argv=None):
        args = self.parse_arguments(argv)
        try:
            design, files = self.files(args)
        except ValueError as error:
            print(f"Cannot build this design:\n{error}", file=sys.stderr)
            return 1
        try:
            write_files(design_folder(args.out, self.folder, args.name), files)
        except OSError as error:
            print(f"Cannot write to the output folder: {error.strerror or error}: {error.filename or args.out}",
                  file=sys.stderr)
            return 1
        print(self.report(design, args))
        for warning in design.warn:
            print("WARNING:", warning)
        return 0


def option_setting(option, value):
    """An option as a line of the settings table."""
    if option.kind == "bool":
        value = "yes" if value else "no"
    if value is None:
        return setting(option.saved_as or option.label, "not set")
    return setting(option.saved_as or option.label, value, option.unit)
