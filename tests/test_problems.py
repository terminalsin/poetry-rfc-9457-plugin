from __future__ import annotations

import json
import unittest
from io import BytesIO

from requests import Request, Response

from poetry_rfc_9457_plugin import MAX_BODY, MAX_MESSAGE, _problem_details


class ProblemTest(unittest.TestCase):
    def parse(self, data: bytes, stream: bool = False) -> str | None:
        response = Response()
        response.request = Request("GET", "https://example.org/demo").prepare()
        response.status_code = 403
        response.headers["Content-Type"] = "Application/Problem+JSON; charset=utf-8"
        response.raw = BytesIO(data)
        return _problem_details(response, stream=stream)

    def test_ignore_invalid_members_independently(self) -> None:
        self.assertEqual(self.parse(b'{"title": 3, "detail": "Denied"}'), "Denied")
        self.assertEqual(self.parse(b'{"title": "Denied", "detail": []}'), "Denied")

    def test_invalid_or_unusable_document(self) -> None:
        for body in (b"{", b"[]", b"null", b'{"title": " "}', b'{"status": 451}'):
            with self.subTest(body=body):
                self.assertIsNone(self.parse(body))

    def test_ignore_oversized_body(self) -> None:
        body = json.dumps({"detail": "x" * MAX_BODY}).encode()
        for stream in (True, False):
            self.assertIsNone(self.parse(body, stream=stream))

    def test_terminal_controls_and_long_messages(self) -> None:
        body = json.dumps({"title": "Blocked\r\n", "detail": "bad\x1b\tinput"}).encode()
        self.assertEqual(self.parse(body), "Blocked: bad input")
        long_body = json.dumps({"detail": "x" * (MAX_MESSAGE + 1)}).encode()
        self.assertEqual(self.parse(long_body), "x" * (MAX_MESSAGE - 1) + "…")
