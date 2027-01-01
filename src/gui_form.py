"""The browser page, with a tab and a form for every model.

resources/index.html holds the page itself and the texts of the ? balloons. The tabs and forms are
made here from the options of each model, so they always match its command line.
"""

import json
from html import escape

from common.brand import RESOURCES
from common.furniture import FILES
from models import MODELS

PAGE = RESOURCES / "index.html"
TABS = "      <!-- tabs: gui_form.py makes one for each model in models.py -->\n"
FORMS = "    <!-- forms: gui_form.py makes one for each model in models.py -->\n"


def _balloon_button(option):
    if not option.balloon:
        return ""
    about = (option.group or option.label).lower()
    return (f'<button class="help" type="button" popovertarget="help-{escape(option.balloon)}" '
            f'aria-label="Explain {escape(about)}">?</button>')


def _input(option, identifier):
    names = f'id="{identifier}" name="{option.name}"'
    if option.kind == "choice":
        choices = "".join(f'<option value="{escape(value)}"{" selected" if value == option.default else ""}>{escape(text)}</option>'
                          for value, text in option.choices.items())
        return f"<select {names}>{choices}</select>"
    if option.kind in ("name", "path"):
        return f'<input {names} value="{escape(option.default)}" required>'
    step = "1" if option.kind == "int" else "any"
    value = (f'placeholder="{escape(option.placeholder)}"' if option.default is None
             else f'value="{option.default:.10g}" required')
    return f'<input {names} type="number" step="{step}" {value}>'


def _field(model, option):
    identifier = f"{model.folder}-{option.name.replace('_', '-')}"
    unit = f" ({option.unit})" if option.unit else ""
    label = f'<label for="{identifier}">{escape(option.label + unit)}</label>'
    if option.balloon:
        label = f'<div class="label-row">{label}{_balloon_button(option)}</div>'
    return f'<div class="field">{label}{_input(option, identifier)}<small>{escape(option.hint)}</small></div>'


def _check(option):
    group = f' data-group="{escape(option.group)}"' if option.group else ""
    checked = " checked" if option.default else ""
    return (f'<label class="check"><input name="{option.name}" type="checkbox"{group}{checked}>{escape(option.label)}</label>'
            + _balloon_button(option))


def _section(model, title, options):
    fields = "".join(f"          {_field(model, option)}\n" for option in options if option.kind != "bool")
    checks = "".join(f"          {_check(option)}\n" for option in options if option.kind == "bool")
    text = f'        <h3 class="section-title">{escape(title)}</h3>\n'
    if fields:
        text += f'        <div class="grid">\n{fields}        </div>\n'
    if checks:
        text += f'        <div class="toggle-grid">\n{checks}        </div>\n'
    return text


def tab(model, selected):
    return (f'      <button class="tab" id="{model.folder}-tab" role="tab" aria-selected="{str(selected).lower()}" '
            f'aria-controls="{model.folder}-panel" type="button">{escape(model.name)}</button>\n')


def panel(model, visible):
    sections = {}
    for option in model.options:
        sections.setdefault(option.section, []).append(option)
    sections[FILES] = sections.pop(FILES)                    # always last
    divider = '        <div class="divider"></div>\n'
    name = escape(model.name.lower())
    note = model.preview_note(model.parse_arguments([]))
    return f'''    <section class="panel" id="{model.folder}-panel" role="tabpanel" aria-labelledby="{model.folder}-tab"{"" if visible else " hidden"}>
      <div class="panel-head">
        <h2>{escape(model.name)}</h2>
        <p>{escape(model.intro)}</p>
      </div>
      <nav class="saved-guides" data-script="{model.key}" aria-label="Your {name} guides" hidden>
        <h3 class="section-title">Your {name} guides</h3>
        <ul></ul>
      </nav>
      <p class="delete-status hint" role="status" hidden></p>
      <figure class="preview">
        <img src="/preview/{model.folder}.svg" alt="Drawing of the {name} with the sizes on the form">
        <figcaption class="hint" role="status">Drawn with the sizes below. It changes when you change them.</figcaption>
        <p class="preview-note" role="status"{"" if note else " hidden"}>{escape(note)}</p>
      </figure>
      <form data-script="{model.key}" data-name="{name}" data-board="{escape(json.dumps(model.board))}">
{divider.join(_section(model, title, options) for title, options in sections.items())}        <div class="actions"><button type="submit">Generate {name} guide</button><label class="check"><input class="open-guide" type="checkbox" checked>Open it in a new tab</label><span class="hint">Runs locally with {escape(model.script)}</span></div>
      </form>
      <div class="result" aria-live="polite"><p class="result-title"></p><a class="result-link new-tab" target="_blank" rel="noopener" hidden>Open the guide in a new tab</a><pre></pre></div>
    </section>
'''


def page():
    """The complete page. The first model is open."""
    html = PAGE.read_text(encoding="utf-8")
    models = list(MODELS.values())
    for place, parts in ((TABS, [tab(model, model is models[0]) for model in models]),
                         (FORMS, [panel(model, model is models[0]) for model in models])):
        if html.count(place) != 1:
            raise ValueError(f"index.html must contain this line once: {place.strip()}")
        html = html.replace(place, "\n".join(parts) if place == FORMS else "".join(parts))
    return html
