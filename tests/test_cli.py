"""Run the installed wheel against a local Simple API index."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

WHEEL = "/demo-1.0-py3-none-any.whl"
DETAIL = "demo 1.0 is too new."


class Index(BaseHTTPRequestHandler):
    blocked = "/simple/demo/"
    media_type = "application/problem+json"
    retry_once = False

    def do_GET(self) -> None:
        if self.retry_once:
            type(self).retry_once = False
            self.reply(503, self.media_type, '{"detail":"Temporary outage"}')
        elif self.path == self.blocked:
            self.reply(
                451,
                self.media_type,
                json.dumps({"title": "Release blocked", "detail": DETAIL}),
            )
        elif self.path == "/simple/demo/":
            self.reply(
                200,
                "text/html",
                f'<html><body><a href="{WHEEL}#sha256={"a" * 64}" '
                f'data-core-metadata="true">{WHEEL[1:]}</a></body></html>',
            )
        elif self.path == WHEEL + ".metadata":
            self.reply(
                200, "text/plain", "Metadata-Version: 2.1\nName: demo\nVersion: 1.0\n\n"
            )
        else:
            self.send_error(404)

    def reply(self, status: int, content_type: str, text: str) -> None:
        body = text.encode()
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format: str, *args: object) -> None:
        pass


class PoetryTest(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.project = Path(temp.name)

        class TestIndex(Index):
            pass

        self.index: type[Index] = TestIndex
        server = ThreadingHTTPServer(("127.0.0.1", 0), self.index)
        self.addCleanup(server.server_close)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.shutdown)
        (self.project / "pyproject.toml").write_text(f"""
[tool.poetry]
name = "fixture"
version = "0.1.0"
package-mode = false

[tool.poetry.dependencies]
python = ">=3.10"
demo = "1.0"

[[tool.poetry.source]]
name = "fixture"
url = "http://127.0.0.1:{server.server_port}/simple/"
priority = "primary"
""")

    def poetry(self, *args: str, status: int = 1) -> str:
        env = os.environ.copy()
        env.pop("VIRTUAL_ENV", None)
        env.update(
            POETRY_CACHE_DIR=str(self.project / "cache"),
            POETRY_CONFIG_DIR=str(self.project / "config"),
            POETRY_KEYRING_ENABLED="false",
            POETRY_VIRTUALENVS_IN_PROJECT="true",
            NO_PROXY="127.0.0.1",
        )
        result = subprocess.run(
            [sys.executable, "-m", "poetry", "--no-ansi", "--no-interaction", *args],
            cwd=self.project,
            env=env,
            capture_output=True,
            text=True,
            timeout=45,
        )
        self.assertEqual(result.returncode, status, result.stdout + result.stderr)
        self.assertNotIn(DETAIL, result.stdout)
        return result.stderr

    def test_index_error(self) -> None:
        self.assertNotIn(DETAIL, self.poetry("--no-plugins", "lock"))
        output = self.poetry("lock")
        self.assertIn(f"127.0.0.1 returned HTTP 451: Release blocked: {DETAIL}", output)
        self.assertIn("451 Client Error", output)

    def test_locked_wheel_error(self) -> None:
        self.index.blocked = WHEEL
        self.poetry("lock", status=0)
        output = self.poetry("install", "--no-root")
        self.assertEqual(output.count(DETAIL), 1, output)

    def test_retry_replaces_the_transient_error(self) -> None:
        self.index.retry_once = True
        output = self.poetry("lock")
        self.assertNotIn("Temporary outage", output)
        self.assertEqual(output.count(DETAIL), 1, output)

    def test_plain_json_keeps_original_error(self) -> None:
        self.index.media_type = "application/json"
        output = self.poetry("lock")
        self.assertNotIn(DETAIL, output)
        self.assertIn("451 Client Error", output)
