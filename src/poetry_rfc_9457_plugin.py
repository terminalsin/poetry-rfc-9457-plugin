"""Show package source errors in Poetry (PEP 847 and RFC 9457)."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING
from urllib.parse import urlsplit

from cleo.events.console_command_event import ConsoleCommandEvent
from cleo.events.console_events import COMMAND, TERMINATE
from cleo.events.console_terminate_event import ConsoleTerminateEvent
from cleo.io.outputs.output import Type
from poetry.console.commands.installer_command import InstallerCommand
from poetry.plugins.application_plugin import ApplicationPlugin
from poetry.repositories.http_repository import HTTPRepository
from poetry.repositories.pypi_repository import PyPiRepository
from requests import RequestException
from requests.models import CONTENT_CHUNK_SIZE

if TYPE_CHECKING:
    from cleo.events.event import Event
    from cleo.events.event_dispatcher import EventDispatcher
    from poetry.console.application import Application
    from requests import Response, Session

MAX_BODY = 64 * 1024
MAX_MESSAGE = 1024


def _problem_details(response: Response, *, stream: bool) -> str | None:
    media_type = response.headers.get("Content-Type", "").partition(";")[0]
    if media_type.strip().lower() != "application/problem+json":
        return None

    try:
        if stream:
            # Poetry raises on a failed download before reading the artifact.
            body = bytearray()
            for chunk in response.iter_content(CONTENT_CHUNK_SIZE):
                body.extend(chunk)
                if len(body) > MAX_BODY:
                    response.close()
                    return None
            data = json.loads(body)
        else:
            # Requests still needs its buffered content after this hook returns.
            if len(response.content) > MAX_BODY:
                return None
            data = json.loads(response.content)
    except (RequestException, ValueError, RecursionError):
        return None

    if not isinstance(data, dict):
        return None

    parts = []
    for field in ("title", "detail"):
        value = data.get(field)
        if isinstance(value, str):
            text = "".join(c if c.isprintable() else " " for c in value)
            if text.strip():
                parts.append(" ".join(text.split()))

    message = ": ".join(parts)
    if len(message) > MAX_MESSAGE:
        return message[: MAX_MESSAGE - 1] + "…"
    return message or None


class ProblemDetailsPlugin(ApplicationPlugin):
    def __init__(self) -> None:
        self._sessions: set[Session] = set()
        self._problems: dict[tuple[str, str], str] = {}

    def activate(self, application: Application) -> None:
        dispatcher = application.event_dispatcher
        if dispatcher is not None:
            # Run after Poetry has built the command's installer.
            dispatcher.add_listener(COMMAND, self._start, priority=-10)
            dispatcher.add_listener(TERMINATE, self._finish)

    def _start(self, event: Event, name: str, dispatcher: EventDispatcher) -> None:
        if not isinstance(event, ConsoleCommandEvent):
            return
        command = event.command
        if not isinstance(command, InstallerCommand):
            return

        # The installer uses a separate HTTP client for locked artifacts.
        downloader = command.installer.executor._authenticator
        for repo in command.poetry.pool.all_repositories:
            if not isinstance(repo, HTTPRepository):
                continue
            for client in (repo.session, downloader):
                self._sessions.add(client.get_session(repo.url))
                if isinstance(repo, PyPiRepository):
                    self._sessions.add(
                        client.get_session("https://files.pythonhosted.org")
                    )

        for session in self._sessions:
            session.hooks["response"].append(self._observe)

    def _observe(
        self, response: Response, *, stream: bool = False, **kwargs: object
    ) -> None:
        if response.request.method != "GET":
            return
        url = urlsplit(response.url)
        if not url.hostname:
            return
        key = (url.hostname, url.path)
        # A later retry can succeed or replace a previous error.
        self._problems.pop(key, None)
        if 400 <= response.status_code < 600:
            message = _problem_details(response, stream=stream)
            if message:
                self._problems[key] = (
                    f"{url.hostname} returned HTTP {response.status_code}: {message}"
                )

    def _finish(self, event: Event, name: str, dispatcher: EventDispatcher) -> None:
        if not isinstance(event, ConsoleTerminateEvent):
            return
        for session in self._sessions:
            session.hooks["response"].remove(self._observe)
        self._sessions.clear()
        if event.exit_code:
            for message in self._problems.values():
                event.io.write_error_line(message, type=Type.RAW)
        self._problems.clear()
