"""Guide content that does not depend on an output format.

A Guide is a list of blocks: headings, text, lists, tables, figures and so on.
to_markdown() and to_html() each write the same blocks in their own way, so a
generator describes its content once.

Text may contain two inline marks, **strong** and `code`. Everything else in it
is literal, and to_html() escapes it.
"""

import re
from html import escape

from common.brand import icon_link, icon_markup
from common.guide_common import markdown_table

STYLE = """
:root { color: #20271f; background: #f3f3ed; font: 16px/1.6 system-ui, -apple-system, "Segoe UI", sans-serif; }
body { max-width: 880px; margin: 0 auto; padding: 32px 24px 64px; background: #fff; }
.brand { display: flex; align-items: center; gap: 12px; color: #315d42; font-size: 20px; font-weight: 700; }
h1, h2, h3 { line-height: 1.25; text-wrap: balance; break-after: avoid; }
h1 { font-size: 30px; } h2 { margin-top: 40px; padding-top: 16px; border-top: 1px solid #e1e4dc; font-size: 22px; }
h3 { margin-top: 28px; font-size: 17px; }
.table { margin: 16px 0; overflow-x: auto; } table { border-collapse: collapse; font-size: 14px; }
th, td { padding: 7px 12px; border: 1px solid #d7dcd2; text-align: left; vertical-align: top; }
th { background: #f2f5ef; } tr { break-inside: avoid; }
figure { margin: 20px 0; overflow-x: auto; break-inside: avoid; } figure svg { max-width: 100%; height: auto; }
pre { overflow-x: auto; padding: 14px; border-radius: 8px; background: #f3f5f0; font-size: 13px; }
aside { margin: 20px 0; padding: 12px 18px; border-left: 4px solid #c9803a; background: #fdf6ec; }
aside p { margin: 0; } aside ul { margin: 6px 0 0; padding-left: 20px; }
.index { margin: 24px 0; padding: 14px 20px; border: 1px solid #e1e4dc; border-radius: 8px; background: #f7f8f5; break-inside: avoid; }
.index p { margin: 0 0 6px; } .index ul { margin: 0; padding-left: 0; list-style: none; } .index ul ul { padding-left: 22px; font-size: 14px; }
.index > ul { columns: 2 280px; column-gap: 32px; } .index > ul > li { break-inside: avoid; } .index a { color: #244633; }
.checklist { padding-left: 0; list-style: none; } .checklist input { margin-right: 10px; }
@media print { :root, body { background: none; } body { max-width: none; padding: 0; font-size: 12px; } }
"""


class Guide:
    def __init__(self):
        self.blocks = []

    def _item(self, kind, text):
        """Add to the list being written, or start a new one."""
        if self.blocks and self.blocks[-1][0] == kind:
            self.blocks[-1][1].append(text)
        else:
            self.blocks.append((kind, [text]))

    def heading(self, level, text):
        self.blocks.append(("heading", level, text))

    def index(self):
        """Put a list of links to all sections here, also those added later."""
        self.blocks.append(("index",))

    def text(self, text):
        self.blocks.append(("text", text))

    def bullet(self, text):
        self._item("bullets", text)

    def step(self, text):
        self._item("steps", text)

    def check(self, text):
        self._item("checks", text)

    def table(self, headers, rows):
        self.blocks.append(("table", headers, [list(map(str, row)) for row in rows]))

    def code(self, text):
        self.blocks.append(("code", text))

    def note(self, title, items):
        self.blocks.append(("note", title, list(items)))

    def link(self, text, href):
        self.blocks.append(("link", text, href))

    def figure(self, caption, filename, svg):
        self.blocks.append(("figure", caption, filename, svg))

    def figures(self):
        """{file name: SVG text} of the drawings."""
        return {block[2]: block[3] for block in self.blocks if block[0] == "figure"}

    def anchors(self):
        """The name each heading can be linked by, in order.

        These are the names GitHub and most Markdown viewers give headings: lower case, hyphens for
        spaces, no other punctuation, and a number when a name was used before.
        """
        names = []
        for block in self.blocks:
            if block[0] == "heading":
                name = base = re.sub(r"[^\w\- ]", "", block[2].lower()).replace(" ", "-")
                number = 0
                while name in names:
                    number += 1
                    name = f"{base}-{number}"
                names.append(name)
        return names

    def sections(self):
        """(level, text, anchor) of each heading below the title, for the index."""
        headings = [block for block in self.blocks if block[0] == "heading"]
        return [(level, text, anchor) for (_, level, text), anchor in zip(headings, self.anchors()) if level > 1]


# ----------------------------------------------------------------------------
# Markdown
# ----------------------------------------------------------------------------
def to_markdown(guide, embed=False):
    """Markdown text. Figures are links to files, or embedded SVG markup."""
    out = []
    for kind, *content in guide.blocks:
        if kind == "heading":
            level, text = content
            out.append("#" * level + " " + text)
        elif kind == "index":
            out.append("**Contents**")
            out.append("\n".join(f"{'  ' * (level - 2)}- [{text}](#{anchor})" for level, text, anchor in guide.sections()))
        elif kind == "text":
            out.append(content[0])
        elif kind in ("bullets", "steps", "checks"):
            marks = {"bullets": "- ", "checks": "- [ ] "}
            out.append("\n".join(marks.get(kind, f"{number}. ") + text
                                 for number, text in enumerate(content[0], 1)))
        elif kind == "table":
            out.append(markdown_table(*content))
        elif kind == "code":
            out.append(f"```\n{content[0]}\n```")
        elif kind == "note":
            title, items = content
            out.append("\n".join([f"> **{title}**", ">", *(f"> - {item}" for item in items)]))
        elif kind == "link":
            out.append("[{}]({})".format(*content))
        elif kind == "figure":
            caption, filename, svg = content
            out.append(_bare_svg(svg) if embed else f"![{caption}]({filename})")
    if not embed and any(block[0] == "figure" for block in guide.blocks):
        out.insert(1, "> Keep this file and the `.svg` files in the same folder so the images show up.")
    if embed:                                     # separate drawing files carry the icon themselves
        out.insert(0, icon_markup(48))
    return "\n\n".join(out) + "\n"


# ----------------------------------------------------------------------------
# HTML
# ----------------------------------------------------------------------------
def _bare_svg(svg):
    """SVG markup without the XML header, for use inside another document."""
    return re.sub(r"^<\?xml[^>]*\?>\s*", "", svg)


def _inline(text):
    text = escape(text)
    text = re.sub(r"`([^`]+)`", r"<code>\1</code>", text)
    return re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)


def _table_html(headers, rows):
    head = ""
    if any(headers):
        head = "<thead><tr>" + "".join(f"<th>{_inline(cell)}</th>" for cell in headers) + "</tr></thead>"
    body = "".join("<tr>" + "".join(f"<td>{_inline(cell)}</td>" for cell in row) + "</tr>\n" for row in rows)
    return f'<div class="table"><table>{head}<tbody>\n{body}</tbody></table></div>'


def _index_html(sections):
    """Links to the sections. The ones of a lower level go inside the item above them."""
    out, depth = [], 1
    for level, text, anchor in sections:
        if level > depth:
            out.append("<ul>\n" * (level - depth))
        else:
            out.append("</li>\n" + "</ul>\n</li>\n" * (depth - level))
        out.append(f'<li><a href="#{escape(anchor)}">{_inline(text)}</a>')
        depth = level
    return ('<nav class="index" aria-label="Contents">\n<p><strong>Contents</strong></p>\n' + "".join(out)
            + "</li>\n</ul>\n" * (depth - 1) + "</nav>")


def to_html(guide, link_base=""):
    """HTML for the blocks only, for use inside a page."""
    out = []
    indexed = ("index",) in guide.blocks          # without an index, no names that could clash with those of the page
    anchors = iter(guide.anchors())
    for kind, *content in guide.blocks:
        if kind == "heading":
            level, text = content
            anchor = f' id="{escape(next(anchors))}"' if indexed else ""
            out.append(f"<h{level}{anchor}>{_inline(text)}</h{level}>")
        elif kind == "index":
            out.append(_index_html(guide.sections()))
        elif kind == "text":
            out.append(f"<p>{_inline(content[0])}</p>")
        elif kind in ("bullets", "steps"):
            tag = "ul" if kind == "bullets" else "ol"
            out.append(f"<{tag}>\n" + "".join(f"<li>{_inline(text)}</li>\n" for text in content[0]) + f"</{tag}>")
        elif kind == "checks":
            out.append('<ul class="checklist">\n' + "".join(
                f'<li><label><input type="checkbox">{_inline(text)}</label></li>\n' for text in content[0]) + "</ul>")
        elif kind == "table":
            out.append(_table_html(*content))
        elif kind == "code":
            out.append(f"<pre>{escape(content[0])}</pre>")
        elif kind == "note":
            title, items = content
            out.append(f"<aside><p><strong>{escape(title)}</strong></p>\n<ul>"
                       + "".join(f"<li>{_inline(item)}</li>" for item in items) + "</ul></aside>")
        elif kind == "link":
            text, href = content
            out.append(f'<p><a href="{escape(link_base + href)}">{escape(text)}</a></p>')
        elif kind == "figure":
            out.append(f"<figure>\n{_bare_svg(content[2])}\n</figure>")
    return "\n".join(out)


def to_page(guide, title):
    """A complete HTML page with the drawings inside, so the one file can be shared or printed."""
    return (f'<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
            f'<meta name="viewport" content="width=device-width, initial-scale=1">\n'
            f"<title>{escape(title)}</title>\n{icon_link()}\n<style>{STYLE}</style>\n</head>\n<body>\n"
            f'<div class="brand">{icon_markup(48)}<span>Wood</span></div>\n'
            f"{to_html(guide)}\n</body>\n</html>\n")
