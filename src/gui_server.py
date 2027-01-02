#!/usr/bin/env python3
"""Serve a local browser interface for the woodworking guide generators."""

import json
import math
import re
import secrets
import signal
import subprocess
import sys
import threading
from functools import cache
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

from common.brand import ICON_PNG, ICON_SVG, RESOURCES
from common.cutting_order import HINTS
from common.guide_document import Guide, to_html, to_markdown
from common.guide_settings import SUFFIX, load_settings
from fewer_settings import EXPLANATION
from gui_form import page
from models import MODELS


SCRIPTS = Path(__file__).resolve().parent
ROOT = SCRIPTS.parent                             # relative output folders start here
ARTIFACTS = ROOT / ".artifacts"
PORT = 8765
SERVER_ID = secrets.token_hex(8)                  # new at every start, so the page can tell a restart worked
RESTART = 75                                      # the server's exit code that asks main() to start it again
FOLDERS = "|".join(re.escape(model.folder) for model in MODELS.values())
IMAGES = {"/icon.svg": (ICON_SVG, "image/svg+xml"), "/icon.png": (ICON_PNG, "image/png")}
IMAGES.update({f"/help/{path.name}": (path, "image/svg+xml") for path in (RESOURCES / "help").glob("*.svg")})
NAME = r"[A-Za-z0-9][A-Za-z0-9._-]*"
# A guide is drawings and text only: the browser runs no script and loads nothing for it.
GUIDE_POLICY = "default-src 'none'; img-src data:; style-src 'unsafe-inline'; form-action 'none'; base-uri 'none'"


class InvalidRequest(ValueError):
    """A browser request contains an unsupported or malformed parameter."""


def _coerce_value(option, value):
    name, kind = option.name, option.kind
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
        if value not in option.choices:
            raise InvalidRequest(f"{name} must be {' or '.join(option.choices)}")
        return value
    if kind == "optional_size" and (value is None or value == ""):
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
    if kind in ("float", "size", "optional_size"):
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
    if not isinstance(script, str) or script not in MODELS:
        raise InvalidRequest("Choose a supported guide generator")
    if not isinstance(params, dict):
        raise InvalidRequest("Parameters must be an object")

    model = MODELS[script]
    unknown = set(params) - {option.name for option in model.options}
    if unknown:
        raise InvalidRequest(f"Unsupported parameter(s): {', '.join(sorted(unknown))}")

    command = [sys.executable, str(SCRIPTS / model.script)]
    for option in model.options:
        value = _coerce_value(option, params.get(option.name, option.default))
        if option.kind == "bool":
            if value:
                command.append(option.long)
        elif value is not None:
            command.extend((option.long, str(value)))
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
        model = MODELS[script]
        name = params.get("name", next(option.default for option in model.options if option.name == "name"))
        answer["guide"] = f"/guides/{model.folder}/{name}/{name}-guide.html"
    return answer


def find_boards(script, params):
    """Boards from the shop list that suit the design on the form."""
    python, _, *options = build_command(script, params)
    result = _run([python, str(SCRIPTS / "lumber.py"), script, "--json", *options])
    if result.returncode != 0:
        return {"ok": False, "message": failure_message(result.stderr)}
    return {"ok": True, **json.loads(result.stdout)}


def find_fewer_settings(script, params):
    """Nearby sizes for the design on the form that need fewer length settings on the saw jig."""
    python, _, *options = build_command(script, params)
    result = _run([python, str(SCRIPTS / "fewer_settings.py"), script, "--json", *options])
    if result.returncode != 0:
        return {"ok": False, "message": failure_message(result.stderr)}
    return {"ok": True, **json.loads(result.stdout)}


def draw_preview(script, params):
    """A drawing of the design on the form, and the line below it."""
    python, _, *options = build_command(script, params)
    result = _run([python, str(SCRIPTS / "preview.py"), script, "--json", *options])
    if result.returncode != 0:
        return {"ok": False, "message": failure_message(result.stderr)}
    return {"ok": True, **json.loads(result.stdout)}


@cache
def default_preview(url_path):
    """The drawing of a model with its default sizes, which the page opens with, or None."""
    for model in MODELS.values():
        if url_path == f"/preview/{model.folder}.svg":
            return model.preview(model.parse_arguments([])).encode("utf-8")
    return None


def check_golden_ratio(script, params):
    """How the shape of the shelf on the form compares with the golden ratio, and sizes that come closer."""
    python, _, *options = build_command(script, params)
    if script != "shoe_shelf":
        raise InvalidRequest("The golden ratio is only checked for the shoe shelf")
    result = _run([python, str(SCRIPTS / "golden_ratio.py"), "--json", *options])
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
        summary.text(f"Generate a {' or '.join(model.name.lower() for model in MODELS.values())} guide to see its configuration here.")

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

    The pages that explain the fewer-settings search and give cutting hints are the same for every design, so
    they come from docs/.
    """
    for shared in (EXPLANATION, HINTS):
        if re.fullmatch(rf"(/guides/({FOLDERS})/{NAME})?/{re.escape(shared.name)}", url_path):
            return shared
    match = re.fullmatch(rf"/guides/({FOLDERS})/({NAME})/\2-guide\.html", url_path)
    if not match:
        return None
    folder = Path(directory).resolve()
    path = folder / match[1] / match[2] / f"{match[2]}-guide.html"
    return path if path.is_file() and path.resolve() == path else None


def saved_guides(directory=ARTIFACTS):
    """{model key: its guides that the page can open, newest first}, with the time each was made in ms."""
    found = {}
    for model in MODELS.values():
        guides = []
        for path in (Path(directory) / model.folder).glob("*/*-guide.html"):
            address = f"/guides/{model.folder}/{path.parent.name}/{path.name}"
            if guide_file(address, directory):
                guides.append({"name": path.parent.name, "guide": address, "made": int(path.stat().st_mtime * 1000)})
        found[model.key] = sorted(guides, key=lambda guide: (-guide["made"], guide["name"]))
    return found


def delete_guide(script, params):
    """Delete the files Wood made for a saved design, and its folder unless other files are in it."""
    name = params.get("name") if isinstance(params, dict) else None
    if script not in MODELS or not isinstance(name, str):
        raise InvalidRequest("Choose a saved guide to delete")
    guide = guide_file(f"/guides/{MODELS[script].folder}/{name}/{name}-guide.html", ARTIFACTS)
    if guide is None:
        return {"ok": False, "message": f"{name} was not found. It may already be deleted."}
    folder = guide.parent
    shared = {path.name for path in EXPLANATION.parent.glob("*.html")}        # pages from docs/ that each design gets a copy of
    made = {f"{name}-guide.md", guide.name, name + SUFFIX} | shared
    files = [path for path in folder.iterdir() if path.is_file() and not path.is_symlink()
             and (path.name in made or path.name.startswith(f"{name}-") and path.suffix == ".svg")]
    try:
        for path in sorted(files, key=lambda path: path == guide):            # the guide last: while it is there, you can try again
            path.unlink()
        others = sorted(path.name for path in folder.iterdir())
        if not others:
            folder.rmdir()
    except OSError as error:
        return {"ok": False, "message": f"{name} could not be deleted completely: {error.strerror or error}. "
                                        "Close its files in other programs and try again."}
    return {"ok": True, "message": f"{name} is deleted." + (
        f" Its folder is still there, because it also holds {', '.join(others)}." if others else "")}


def check_new_code(script, params):
    """Try the code on disk before a restart, so a mistake in it cannot leave you without a server."""
    result = _run([sys.executable, str(Path(__file__).resolve()), "--check"])
    if result.returncode != 0:
        print(f"[gui] the new code does not start:\n{result.stderr}", file=sys.stderr)
        reason = (result.stderr.strip().splitlines() or ["no explanation was given"])[-1].rstrip(".")
        places = re.findall(r'File "([^"]+)", line (\d+)', result.stderr)
        where = f" ({Path(places[-1][0]).name}, line {places[-1][1]})" if places else ""
        return {"ok": False, "message": f"Not restarted, because the new code has an error: {reason}{where}. "
                                        "The details are in the terminal running the GUI."}
    return {"ok": True, "server": SERVER_ID}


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
        if request_path == "/server.json":
            self._send(200, json.dumps({"server": SERVER_ID}).encode("utf-8"), "application/json; charset=utf-8")
            return
        if request_path == "/guides.json":
            try:
                body = json.dumps(saved_guides(ARTIFACTS)).encode("utf-8")
            except OSError as error:
                self._send(500, f"Could not read saved guides: {error}".encode("utf-8"), "text/plain; charset=utf-8")
                return
            self._send(200, body, "application/json; charset=utf-8")
            return
        if request_path in IMAGES:
            path, content_type = IMAGES[request_path]
            self._send(200, path.read_bytes(), content_type)
            return
        if request_path.startswith("/preview/") and (drawing := default_preview(request_path)):
            self._send(200, drawing, "image/svg+xml")
            return
        guide = guide_file(request_path)
        if guide:
            self._send(200, guide.read_bytes(), "text/html; charset=utf-8", GUIDE_POLICY)
            return
        if request_path != "/":
            self._send(404, b"Not found", "text/plain; charset=utf-8")
            return
        self._send(200, page().encode("utf-8"), "text/html; charset=utf-8")

    def do_POST(self):
        action = {"/generate": run_generator, "/boards": find_boards,
                  "/settings": find_fewer_settings, "/golden": check_golden_ratio,
                  "/preview": draw_preview, "/delete": delete_guide,
                  "/restart": check_new_code}.get(urlsplit(self.path).path)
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
            if action is check_new_code and result["ok"]:
                self.server.restart = True
                threading.Thread(target=self.server.shutdown).start()     # apart, so this answer is finished first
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


def serve():
    """Run the server until Ctrl+C (returns 0) or the restart button (returns RESTART)."""
    server = make_server()
    server.restart = False
    print(f"Woodworking guide GUI: http://127.0.0.1:{PORT}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down.")
    finally:
        server.server_close()
    return RESTART if server.restart else 0


def main():
    """Run the server in a process of its own, and start a new one, with the code then on disk, when it asks.

    Replacing the running process with os.execv would be shorter, but on Windows it lets go of the terminal,
    and Ctrl+C would no longer stop the server.
    """
    if sys.argv[1:] == ["--check"]:
        page()
        return 0
    if sys.argv[1:] == ["--serve"]:
        return serve()
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(1))      # stops the server too, below
    server = None
    try:
        while True:
            server = subprocess.Popen([sys.executable, str(Path(__file__).resolve()), "--serve"])
            code = server.wait()
            if code != RESTART:
                return code
            print("[gui] restarting with the code now on disk", flush=True)
    except KeyboardInterrupt:                                  # the server gets Ctrl+C as well, and stops itself
        try:
            server.wait(5)
        except subprocess.TimeoutExpired:
            pass
        return 0
    finally:
        if server and server.poll() is None:
            server.terminate()


if __name__ == "__main__":
    sys.exit(main())
