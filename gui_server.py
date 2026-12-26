#!/usr/bin/env python3
"""Serve a local browser interface for the woodworking guide generators."""

import json
import math
import re
import subprocess
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

from brand import ICON_PNG, ICON_SVG, RESOURCES
from guide_document import Guide, to_html, to_markdown
from guide_settings import SUFFIX, load_settings
from fewer_settings import EXPLANATION


ROOT = Path(__file__).resolve().parent
ARTIFACTS = ROOT / ".artifacts"
PORT = 8765
PARAMETERS = {
    "birdhouse": {
        "width": ("-w", "float", 180.0),
        "length": ("-l", "float", 1200.0),
        "thickness": ("-t", "float", 20.0),
        "height": ("--height", "float", 240.0),
        "roof": ("--roof", "choice", "gable"),
        "entrance": ("--entrance", "float", 28.0),
        "kerf": ("--kerf", "float", 3.0),
        "trim": ("--trim", "float", 10.0),
        "limit": ("--limit", "float", 30.0),
        "name": ("--name", "name", "birdhouse"),
        "out": ("-o", "path", ".artifacts"),
    },
    "shoe_shelf": {
        "width": ("-w", "float", 1000.0),
        "depth": ("-d", "float", 320.0),
        "levels": ("-n", "int", 3),
        "clear": ("--clear", "float", 250.0),
        "height": ("--height", "optional_float", None),
        "robot": ("--robot", "float", 120.0),
        "robot_height": ("--robot-height", "float", 100.0),
        "thickness": ("-t", "float", 20.0),
        "stock_width": ("--stock-width", "float", 50.0),
        "slat_gap": ("--slat-gap", "float", 10.0),
        "max_span": ("--max-span", "float", 600.0),
        "stock": ("-l", "float", 2400.0),
        "kerf": ("--kerf", "float", 3.0),
        "trim": ("--trim", "float", 10.0),
        "fit": ("--fit", "float", 1.0),
        "load": ("--load", "float", 15.0),
        "limit": ("--limit", "float", 30.0),
        "diagonal": ("--diagonal", "bool", False),
        "no_brace": ("--no-brace", "bool", False),
        "name": ("--name", "name", "shoe-shelf"),
        "out": ("-o", "path", ".artifacts"),
        "inline": ("--inline", "bool", False),
    },
}
SCRIPTS = {
    "birdhouse": "birdhouse_guide.py",
    "shoe_shelf": "shoe_shelf.py",
}
FOLDERS = {
    "birdhouse": "birdhouse",
    "shoe_shelf": "shoe-shelf",
}
IMAGES = {"/icon.svg": (ICON_SVG, "image/svg+xml"), "/icon.png": (ICON_PNG, "image/png")}
IMAGES.update({f"/help/{path.name}": (path, "image/svg+xml") for path in (RESOURCES / "help").glob("*.svg")})
NAME = r"[A-Za-z0-9][A-Za-z0-9._-]*"
# A guide is drawings and text only: the browser runs no script and loads nothing for it.
GUIDE_POLICY = "default-src 'none'; img-src data:; style-src 'unsafe-inline'; form-action 'none'; base-uri 'none'"


class InvalidRequest(ValueError):
    """A browser request contains an unsupported or malformed parameter."""


def _coerce_value(name, value, kind):
    if kind == "bool":
        if not isinstance(value, bool):
            raise InvalidRequest(f"{name} must be a boolean")
        return value
    if kind == "name":
        if not isinstance(value, str) or not re.fullmatch(NAME, value):
            raise InvalidRequest(f"{name} must contain only letters, numbers, dots, underscores, or hyphens")
        return value
    if kind == "path":
        if not isinstance(value, str) or not value.strip() or any(ord(char) < 32 for char in value):
            raise InvalidRequest(f"{name} must be a non-empty folder path")
        return value
    if kind == "choice":
        if value not in ("gable", "flat"):
            raise InvalidRequest(f"{name} must be gable or flat")
        return value
    if kind == "optional_float" and (value is None or value == ""):
        return None
    if kind == "int":
        if isinstance(value, bool):
            raise InvalidRequest(f"{name} must be an integer")
        try:
            parsed = int(value)
        except (TypeError, ValueError):
            raise InvalidRequest(f"{name} must be an integer") from None
        if str(parsed) != str(value).strip():
            raise InvalidRequest(f"{name} must be an integer")
        return parsed
    if kind in ("float", "optional_float"):
        if isinstance(value, bool):
            raise InvalidRequest(f"{name} must be a number")
        try:
            parsed = float(value)
        except (TypeError, ValueError):
            raise InvalidRequest(f"{name} must be a number") from None
        if not math.isfinite(parsed):
            raise InvalidRequest(f"{name} must be a finite number")
        return parsed
    raise AssertionError(f"Unknown parameter type: {kind}")


def build_command(script, params):
    """Validate form values and return an argument vector for a generator."""
    if not isinstance(script, str) or script not in PARAMETERS:
        raise InvalidRequest("Choose a supported guide generator")
    if not isinstance(params, dict):
        raise InvalidRequest("Parameters must be an object")

    specs = PARAMETERS[script]
    unknown = set(params) - set(specs)
    if unknown:
        raise InvalidRequest(f"Unsupported parameter(s): {', '.join(sorted(unknown))}")

    command = [sys.executable, str(ROOT / SCRIPTS[script])]
    for name, (flag, kind, default) in specs.items():
        value = _coerce_value(name, params.get(name, default), kind)
        if kind == "bool":
            if value:
                command.append(flag)
        elif value is not None:
            command.extend((flag, str(value)))
    return command


def _run(command):
    try:
        return subprocess.run(
            command,
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=120,
            check=False,
        )
    except subprocess.TimeoutExpired:
        raise RuntimeError("The generator exceeded the 120-second time limit") from None
    except OSError as error:
        raise RuntimeError(f"Could not start the generator: {error}") from error


def run_generator(script, params):
    result = _run(build_command(script, params))
    ok = result.returncode == 0
    if not ok:
        print(f"[gui] generator failed:\n{result.stderr}", file=sys.stderr)
    answer = {"ok": ok, "message": result.stdout if ok else failure_message(result.stderr)}
    if ok and (ROOT / params.get("out", ".artifacts")).resolve() == ARTIFACTS.resolve():
        name = params.get("name", PARAMETERS[script]["name"][2])
        answer["guide"] = f"/guides/{FOLDERS[script]}/{name}/{name}-guide.html"
    return answer


def find_boards(script, params):
    """Boards from the shop list that suit the design on the form."""
    python, _, *options = build_command(script, params)
    result = _run([python, str(ROOT / "lumber.py"), script, "--json", *options])
    if result.returncode != 0:
        return {"ok": False, "message": failure_message(result.stderr)}
    return {"ok": True, **json.loads(result.stdout)}


def find_fewer_settings(script, params):
    """Nearby sizes for the design on the form that need fewer length settings on the saw jig."""
    python, _, *options = build_command(script, params)
    result = _run([python, str(ROOT / "fewer_settings.py"), script, "--json", *options])
    if result.returncode != 0:
        return {"ok": False, "message": failure_message(result.stderr)}
    return {"ok": True, **json.loads(result.stdout)}


def check_golden_ratio(script, params):
    """How the shape of the shelf on the form compares with the golden ratio, and sizes that come closer."""
    python, _, *options = build_command(script, params)
    if script != "shoe_shelf":
        raise InvalidRequest("The golden ratio is only checked for the shoe shelf")
    result = _run([python, str(ROOT / "golden_ratio.py"), "--json", *options])
    if result.returncode != 0:
        return {"ok": False, "message": failure_message(result.stderr)}
    return {"ok": True, **json.loads(result.stdout)}


def failure_message(stderr):
    """Turn a generator's stderr into something to show on the page."""
    text = stderr.strip()
    if "Traceback (most recent call last)" in text:
        return "The generator stopped unexpectedly. The details are in the terminal running the GUI."
    usage_error = re.search(r"^\S+\.py: error: (.*)", text, re.DOTALL | re.MULTILINE)
    if usage_error:                                  # drop the command-line usage block
        text = usage_error.group(1).removeprefix("--")
        text = text[:1].upper() + text[1:] + "."
    return text or "The generator failed without an explanation."


def _files(directory, pattern):
    return sorted(path for path in directory.rglob(pattern) if path.is_file() and not path.is_symlink())


def configuration_guide(directory=ARTIFACTS, for_page=False):
    """Describe the settings saved beside the guides. The page has its own title, and can open guides."""
    directory = Path(directory)
    saved = _files(directory, "*" + SUFFIX) if directory.is_dir() else []
    guides = _files(directory, "*-guide.md") if directory.is_dir() else []
    without = [path for path in guides if path.with_name(path.name.removesuffix("-guide.md") + SUFFIX) not in saved]
    summary = Guide()
    if not for_page:
        summary.heading(1, "Saved guide configurations")
    summary.text(f"Found {len(saved)} saved design(s) in `.artifacts/`.")
    if not saved and not without:
        summary.text("Generate a birdhouse or shoe shelf guide to see its configuration here.")

    for path in saved:
        source = path.relative_to(directory).as_posix()
        try:
            design = load_settings(path)
        except ValueError as error:
            summary.heading(2, path.name)
            summary.text(f"`{source}` was skipped: {error}.")
            continue
        summary.heading(2, design["name"])
        summary.text(design["title"])
        page = "/guides/" + source.removesuffix(SUFFIX) + "-guide.html"
        if for_page and guide_file(page, directory):
            summary.link("Open guide", page)
        summary.text(f"Source: `{source}`")
        summary.table(["Setting", "Value"], design["rows"])
    if without:
        summary.heading(2, "Older guides")
        summary.text("These were made before settings were saved. Generate them again to list their settings.")
        for path in without:
            summary.bullet(f"`{path.relative_to(directory).as_posix()}`")
    return summary


def configuration_summary(directory=ARTIFACTS):
    return to_markdown(configuration_guide(directory))


def guide_file(url_path, directory=ARTIFACTS):
    """The saved HTML guide a /guides/ address stands for, or None. Nothing else can be read this way.

    The page that explains the fewer-settings search is the same for every design, so it comes from docs/.
    """
    if re.fullmatch(rf"(/guides/({'|'.join(FOLDERS.values())})/{NAME})?/{re.escape(EXPLANATION.name)}", url_path):
        return EXPLANATION
    match = re.fullmatch(rf"/guides/({'|'.join(FOLDERS.values())})/({NAME})/\2-guide\.html", url_path)
    if not match:
        return None
    folder = Path(directory).resolve()
    path = folder / match[1] / match[2] / f"{match[2]}-guide.html"
    return path if path.is_file() and path.resolve() == path else None


class GuiHandler(BaseHTTPRequestHandler):
    server_version = "WoodGuideGUI/1.0"

    def _send(self, status, body, content_type, policy=None):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cache-Control", "no-store")
        if policy:
            self.send_header("Content-Security-Policy", policy)
        self.end_headers()
        self.wfile.write(body)

    def _is_local_request(self):
        """Refuse other host names, so a website cannot reach the GUI through its own DNS name."""
        host = self.headers.get("Host", "")
        try:
            host_parts = urlsplit("//" + host)
            request_host = host_parts.hostname
            request_port = host_parts.port
        except ValueError:
            request_host = request_port = None
        if request_host not in ("127.0.0.1", "localhost") or request_port != self.server.server_port:
            self._send(403, b'{"error":"Requests must use the local GUI address"}',
                       "application/json; charset=utf-8")
            return False
        return True

    def do_GET(self):
        if not self._is_local_request():
            return
        request_path = urlsplit(self.path).path
        if request_path in ("/configurations.md", "/configurations.html"):
            as_page = request_path.endswith(".html")
            try:
                text = to_html(configuration_guide(for_page=True)) if as_page else configuration_summary()
                body = text.encode("utf-8")
            except OSError as error:
                body = f"Could not read saved configurations: {error}".encode("utf-8")
                self._send(500, body, "text/plain; charset=utf-8")
                return
            self._send(200, body, f"text/{'html' if as_page else 'markdown'}; charset=utf-8",
                       GUIDE_POLICY if as_page else None)
            return
        if request_path in IMAGES:
            path, content_type = IMAGES[request_path]
            self._send(200, path.read_bytes(), content_type)
            return
        guide = guide_file(request_path)
        if guide:
            self._send(200, guide.read_bytes(), "text/html; charset=utf-8", GUIDE_POLICY)
            return
        if request_path != "/":
            self._send(404, b"Not found", "text/plain; charset=utf-8")
            return
        body = (ROOT / "index.html").read_bytes()
        self._send(200, body, "text/html; charset=utf-8")

    def do_POST(self):
        action = {"/generate": run_generator, "/boards": find_boards,
                  "/settings": find_fewer_settings, "/golden": check_golden_ratio}.get(urlsplit(self.path).path)
        if action is None:
            self._send(404, b"Not found", "text/plain; charset=utf-8")
            return
        if not self._is_local_request():
            return
        host = self.headers.get("Host", "")
        origin = self.headers.get("Origin")
        if origin and (urlsplit(origin).scheme != "http" or urlsplit(origin).netloc != host):
            self._send(403, b'{"error":"Cross-origin requests are not allowed"}',
                       "application/json; charset=utf-8")
            return
        try:
            if self.headers.get_content_type() != "application/json":
                raise InvalidRequest("Content-Type must be application/json")
            length = int(self.headers.get("Content-Length", "0"))
            if length <= 0 or length > 16_384:
                raise InvalidRequest("Request body must be between 1 and 16384 bytes")
            payload = json.loads(self.rfile.read(length))
            if not isinstance(payload, dict):
                raise InvalidRequest("Request body must be a JSON object")
            result = action(payload.get("script"), payload.get("params", {}))
            body = json.dumps(result).encode("utf-8")
            self._send(200 if result["ok"] else 422, body, "application/json; charset=utf-8")
        except json.JSONDecodeError:
            self._send(400, b'{"error": "Request body is not valid JSON"}', "application/json; charset=utf-8")
        except (ValueError, TypeError, AttributeError) as error:
            body = json.dumps({"error": str(error)}).encode("utf-8")
            self._send(400, body, "application/json; charset=utf-8")
        except RuntimeError as error:
            body = json.dumps({"error": str(error)}).encode("utf-8")
            self._send(500, body, "application/json; charset=utf-8")

    def log_message(self, format, *args):
        print(f"[gui] {self.address_string()} {format % args}")


def make_server(port=PORT):
    """Create the local server; port 0 picks a free one."""
    return ThreadingHTTPServer(("127.0.0.1", port), GuiHandler)


def main():
    server = make_server()
    print(f"Woodworking guide GUI: http://127.0.0.1:{PORT}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
