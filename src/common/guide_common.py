"""Shared formatting and document helpers for woodworking guides."""

import math
import re
from pathlib import Path
from xml.sax.saxutils import escape


def fmt(value, nd=1):
    """Format a number without unnecessary trailing zeroes."""
    result = f"{value:.{nd}f}"
    if "." in result:
        result = result.rstrip("0").rstrip(".")
    return "0" if result in ("", "-0") else result


def exact(value):
    """Format an input value without rounding, so a design can be reproduced."""
    return f"{value:.10g}"


def require_millimetres(label, value, smallest):
    """Reject a size so small that it was probably meant in centimetres."""
    if 0 < value < smallest:
        raise ValueError(f"{label} {exact(value)} mm is too small. Sizes are in millimetres: "
                         f"did you mean {exact(value * 10)}?")


def check_sizes(sizes, allowances=()):
    """Raise ValueError when a value cannot be right.

    sizes: (label, value, smallest) of what must be more than 0. A value under smallest was probably
    meant in centimetres; use 0 for no such check. allowances: (label, value) of what may also be 0.
    """
    for label, value, *_ in (*sizes, *allowances):
        if not math.isfinite(value):
            raise ValueError(f"{label} must be a finite number")
    for label, value, _ in sizes:
        if value <= 0:
            raise ValueError(f"{label} must be positive")
    for label, value, smallest in sizes:
        require_millimetres(label, value, smallest)
    for label, value in allowances:
        if value < 0:
            raise ValueError(f"{label} must not be negative")


def markdown_table(headers, rows):
    def line(cells):
        return "| " + " | ".join(str(cell).replace("|", "\\|") for cell in cells) + " |"

    return "\n".join([line(headers), "|" + "|".join("---" for _ in headers) + "|", *map(line, rows)])


def warning_kinds(warnings):
    """Warnings without their numbers, because the same warning can quote another size."""
    return {re.sub(r"[\d.]+", "#", warning) for warning in warnings}


def design_name(text):
    """argparse type for --name: safe as a folder name, a file prefix and a link."""
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", text):
        raise ValueError(text)
    return text


design_name.__name__ = "name (use letters, numbers, dots, underscores and hyphens)"


def design_folder(out, generator, name):
    """Folder of one design: <out>/<generator>/<name>."""
    return Path(out) / generator / name


def write_files(folder, files):
    """Write {name: text} into a folder, creating it when needed."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    for name, content in files.items():
        path = folder / name
        path.write_text(content, encoding="utf-8")
        print("wrote", path)


def sharp_edges(content):
    """Draw level and upright lines on whole pixels, or they blur on a screen with normal resolution.

    Sloping lines and round corners keep their smooth edges.
    """
    def sharpen(match):
        shape = match[0]
        at = dict(re.findall(r'(?<![\w-])(x1|y1|x2|y2|rx)="([^"]*)"', shape))
        level = at.get("x1") == at.get("x2") or at.get("y1") == at.get("y2")
        if not level or float(at.get("rx", 0)):
            return shape
        return shape.replace(" ", ' shape-rendering="crispEdges" ', 1)
    return re.sub(r"<(?:line|rect)\s[^>]*>", sharpen, content)


def svg_document(width, height, content, *, title="", desc="", definitions="",
                 font_family="Arial, Helvetica, sans-serif", header=True, attrs=""):
    """Wrap SVG body markup in a consistent, accessible SVG document."""
    xml = '<?xml version="1.0" encoding="UTF-8"?>\n' if header else ""
    metadata = ""
    if title:
        metadata += f"<title>{escape(title)}</title>\n"
    if desc:
        metadata += f"<desc>{escape(desc)}</desc>\n"
    defs = f"<defs>{definitions}</defs>\n" if definitions else ""
    extra_attrs = f" {attrs}" if attrs else ""
    return (f'{xml}<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
            f'width="{width}" height="{height}" font-family="{font_family}"{extra_attrs}>\n'
            f'{metadata}{defs}{sharp_edges(content)}\n</svg>')
