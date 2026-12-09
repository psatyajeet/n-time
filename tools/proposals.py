"""Local-only HTTP transport between the board editor and the user's Codex CLI."""

import json
import shutil
import subprocess
import tempfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import BoundedSemaphore


def propose(instructions):
    executable = shutil.which("codex")
    if not executable:
        raise ValueError("Install and sign in to Codex CLI, or choose a quick change.")
    with tempfile.TemporaryDirectory(prefix="board-proposal-") as folder:
        output = Path(folder) / "proposal.txt"
        command = [
            executable,
            "exec",
            "--ephemeral",
            "--skip-git-repo-check",
            "--ignore-user-config",
            "--sandbox",
            "read-only",
            "-c",
            "features.shell_tool=false",
            "-o",
            str(output),
            "-",
        ]
        result = subprocess.run(
            command,
            input=instructions,
            cwd=folder,
            text=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=100,
        )
        if result.returncode or not output.exists():
            raise ValueError(
                "Codex could not generate this proposal. Check your CLI sign-in or choose a quick change."
            )
        return output.read_text()


def editor_server(html, port):
    slot = BoundedSemaphore()

    class Handler(BaseHTTPRequestHandler):
        def reply(self, status, content, mime):
            self.send_response(status)
            self.send_header("Content-Type", mime)
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(content)))
            self.end_headers()
            self.wfile.write(content)

        def do_GET(self):
            if self.path != "/" or self.headers.get("Host") != self.server.authority:
                return self.send_error(404)
            self.reply(200, html, "text/html; charset=utf-8")

        def do_POST(self):
            if (
                self.path != "/proposal"
                or self.headers.get("Host") != self.server.authority
                or self.headers.get("Origin") != "http://" + self.server.authority
                or self.headers.get_content_type() != "application/json"
            ):
                return self.send_error(403)
            if not slot.acquire(blocking=False):
                return self.send_error(429)
            try:
                size = int(self.headers.get("Content-Length", 0))
                if not 0 < size <= 24000:
                    raise ValueError("Request is too large.")
                prompt = json.loads(self.rfile.read(size))["prompt"]
                if not isinstance(prompt, str):
                    raise ValueError("Expected a text request.")
                response = {"text": propose(prompt)}
                status = 200
            except subprocess.TimeoutExpired:
                status, response = 504, {"error": "Codex timed out. Retry or choose a quick change."}
            except (KeyError, ValueError, OSError) as error:
                status, response = 400, {"error": str(error)}
            finally:
                slot.release()
            self.reply(status, json.dumps(response).encode(), "application/json")

    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    server.authority = "127.0.0.1:" + str(server.server_port)
    return server
