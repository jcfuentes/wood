"""Saved settings of a design: one JSON file beside each guide.

The guide's own settings table and the GUI's summary are both written from this
data, so neither depends on how the other is worded.
"""

import json
from pathlib import Path

from common.guide_common import exact

FORMAT = 1
SUFFIX = "-settings.json"


def setting(label, value, unit=""):
    """One line of a settings table. Numbers are kept exactly as entered."""
    return {"label": label, "value": value, "unit": unit}


def settings_rows(settings):
    """[(label, text)] ready for a table."""
    rows = []
    for item in settings:
        value = item["value"]
        text = exact(value) if isinstance(value, (int, float)) and not isinstance(value, bool) else str(value)
        rows.append((item["label"], f"{text} {item['unit']}".strip()))
    return rows


def settings_file(generator, version, title, args, settings):
    """JSON text describing a design. The output folder is left out: it can hold private paths."""
    parameters = {key: value for key, value in vars(args).items() if key != "out"}
    return json.dumps({"format": FORMAT, "generator": generator, "model_version": version,
                       "title": title, "name": args.name, "settings": settings,
                       "parameters": parameters},
                      indent=2, ensure_ascii=False) + "\n"


def load_settings(path):
    """Read a settings file; raise ValueError when it is not one."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        if data["format"] != FORMAT:
            raise ValueError("made by another version")
        version = str(data.get("model_version", "not recorded"))      # files from before models had versions
        return {"title": str(data["title"]), "name": str(data["name"]), "generator": str(data["generator"]),
                "rows": [("Model version", version), *settings_rows(data["settings"])]}
    except (KeyError, TypeError, ValueError) as error:       # includes invalid JSON and encoding
        raise ValueError(f"not a readable settings file: {error}") from None
