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
        "fit": ("--fit", "float", 1.0),
        "load": ("--load", "float", 15.0),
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


class InvalidRequest(ValueError):
    """A browser request contains an unsupported or malformed parameter."""


def _coerce_value(name, value, kind):
    if kind == "bool":
        if not isinstance(value, bool):
            raise InvalidRequest(f"{name} must be a boolean")
        return value
    if kind == "name":
        if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", value):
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


def run_generator(script, params):
    command = build_command(script, params)
    try:
        result = subprocess.run(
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
    ok = result.returncode == 0
    if not ok:
        print(f"[gui] generator failed:\n{result.stderr}", file=sys.stderr)
    return {
        "ok": ok,
        "message": result.stdout if ok else failure_message(result.stderr),
    }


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


def _markdown_table_rows(lines):
    rows = []
    for line in lines:
        if not line.strip().startswith("|"):
            if rows:
                break
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if all(re.fullmatch(r":?-{3,}:?", cell) for cell in cells):
            continue
        if len(cells) >= 2 and cells[0] and cells[0].lower() != "parameter":
            rows.append((cells[0], cells[1]))
    return rows


def _configuration_rows(text):
    lines = text.splitlines()
    for index, line in enumerate(lines):
        if line.strip() == "**Parameters given to the script**":
            rows = _markdown_table_rows(lines[index + 1:])
            if rows:
                return rows

    # Older birdhouse guides predate the explicit parameter table.
    if lines and lines[0].startswith("# Birdhouse"):
        rows = []
        board_match = re.search(
            r"Generated for boards \*\*([^*]+)\*\*", text
        )
        if board_match:
            rows.append(("Stock boards", board_match.group(1)))
        for index, line in enumerate(lines):
            if line.strip() == "|  |  |":
                rows.extend(_markdown_table_rows(lines[index:]))
                break
        kerf = re.search(r"saw blade turns about \*\*([^*]+)\*\*", text)
        if kerf:
            rows.append(("Saw kerf", kerf.group(1)))
        trim = re.search(r"first cut ([\d.]+ cm) off the end", text)
        if trim:
            rows.append(("End trim", trim.group(1)))
        return rows
    return []


def configuration_summary(directory=ARTIFACTS):
    """Create a Markdown summary from saved guide configuration tables."""
    directory = Path(directory)
    guides = sorted(
        path for path in directory.rglob("*.md")
        if path.is_file() and not path.is_symlink()
    ) if directory.is_dir() else []
    summary = ["# Saved guide configurations", "",
               f"Found {len(guides)} Markdown guide(s) in `.artifacts/`.", ""]
    if not guides:
        summary.extend([
            "No saved Markdown guides were found. Generate a birdhouse or shoe shelf guide to see its configuration here.",
            "",
        ])
        return "\n".join(summary)

    for path in guides:
        text = path.read_text(encoding="utf-8", errors="replace")
        heading = next(
            (line.lstrip("# ").strip() for line in text.splitlines() if line.startswith("# ")),
            path.stem,
        )
        summary.extend([f"## {heading}", "", f"Source: `{path.relative_to(directory).as_posix()}`", ""])
        rows = _configuration_rows(text)
        if rows:
            summary.extend(["| Configuration | Saved value |", "|---|---|"])
            summary.extend(f"| {key} | {value} |" for key, value in rows)
        else:
            summary.append("No configuration table is available in this Markdown file.")
        summary.append("")
    return "\n".join(summary)


class GuiHandler(BaseHTTPRequestHandler):
    server_version = "WoodGuideGUI/1.0"

    def _send(self, status, body, content_type):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cache-Control", "no-store")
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
        if request_path == "/configurations.md":
            try:
                body = configuration_summary().encode("utf-8")
            except OSError as error:
                body = f"Could not read saved configurations: {error}".encode("utf-8")
                self._send(500, body, "text/plain; charset=utf-8")
                return
            self._send(200, body, "text/markdown; charset=utf-8")
            return
        if request_path != "/":
            self._send(404, b"Not found", "text/plain; charset=utf-8")
            return
        body = (ROOT / "index.html").read_bytes()
        self._send(200, body, "text/html; charset=utf-8")

    def do_POST(self):
        if urlsplit(self.path).path != "/generate":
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
            result = run_generator(payload.get("script"), payload.get("params", {}))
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
