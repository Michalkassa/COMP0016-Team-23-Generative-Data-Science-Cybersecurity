"""Chat with one AMS role in the browser: a small local server for the page in web/index.html.

Usage:
    python D2-Meta-Statistician/web.py [role] [--port 8000]

then open http://127.0.0.1:8000. The server listens on this computer only. It holds one
conversation and writes one reply at a time; reloading the page starts a new conversation.

    GET  /            the chat page
    GET  /api/chat    the role, its label and the team, for the page
    POST /api/chat    {"message": "..."} -> the reply as server-sent events, one per ChatEvent
    POST /api/reset   start a new conversation

The model is set up as for the terminal chat (chat.py): thinking is off unless OLLAMA_THINK=1.
"""

import argparse
import dataclasses
import json
import sys
import threading
from collections.abc import AsyncIterator, Callable, Generator, Iterator
from pathlib import Path
from urllib.parse import urlsplit

import uvicorn
from chat import make_model
from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel, Field, field_validator
from runner import ChatEvent
from session import DEFAULT_ROLE, ChatSession, role_label
from starlette.concurrency import run_in_threadpool

PAGE = Path(__file__).resolve().parent / "web" / "index.html"
HOST = "127.0.0.1"  # this computer only
DEFAULT_PORT = 8000
MAX_MESSAGE_CHARS = 4000
# The roles in the order the work flows through them, for the page's team panel.
TEAM = ("coordinator", "data_analyst", "experimenter", "reviewer", "interpreter")


class ChatBusy(Exception):
    """A reply is still being written."""


class WebChat:
    """One conversation for the page, with one reply at a time."""

    def __init__(self, new_session: Callable[[], ChatSession]):
        self.new_session = new_session
        self.session = new_session()
        self._writing = threading.Lock()

    def reply(self, message: str) -> Generator[ChatEvent, None, None]:
        """Start a reply; raises ChatBusy if one is still being written."""
        if not self._writing.acquire(blocking=False):
            raise ChatBusy
        try:
            events = self.session.send(message)
        except BaseException:
            self._writing.release()
            raise
        return self._until_done(events)

    def reset(self) -> None:
        """Start a new conversation; raises ChatBusy if a reply is still being written."""
        if not self._writing.acquire(blocking=False):
            raise ChatBusy
        try:
            self.session = self.new_session()
        finally:
            self._writing.release()

    def _until_done(self, events: Iterator[ChatEvent]) -> Generator[ChatEvent, None, None]:
        """Pass the events on; the next reply can start once this one ends or is stopped."""
        try:
            yield from events
        finally:
            self._writing.release()


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=MAX_MESSAGE_CHARS)

    @field_validator("message")
    @classmethod
    def not_blank(cls, message: str) -> str:
        if not message.strip():
            raise ValueError("The message is empty")
        return message


def from_this_page(request: Request) -> None:
    """Refuse requests sent by other websites open in the browser (they set Origin)."""
    origin = request.headers.get("origin")
    if origin is not None and urlsplit(origin).netloc != request.headers.get("host"):
        raise HTTPException(403, "Requests from other websites are not accepted")


def server_sent(event: ChatEvent) -> str:
    """One ChatEvent as a server-sent event."""
    return f"event: {event.kind}\ndata: {json.dumps(dataclasses.asdict(event))}\n\n"


async def _stream(events: Generator[ChatEvent, None, None]) -> AsyncIterator[str]:
    """The reply as server-sent events, each piece read in a worker thread (reading from
    Ollama blocks).

    If the browser leaves, Starlette cancels this generator once the piece being read has
    arrived; `finally` then closes the reply, which ends the request to Ollama and lets the
    next message start. (Starlette does not close a plain generator, so the reply would
    otherwise hang on and keep the chat busy.)
    """
    try:
        while (event := await run_in_threadpool(next, events, None)) is not None:
            yield server_sent(event)
    finally:
        events.close()


def create_app(chat: WebChat) -> FastAPI:
    app = FastAPI(title="Meta-Statistician web chat", docs_url=None, redoc_url=None)
    busy = HTTPException(409, "The agent is still writing a reply")

    @app.get("/", include_in_schema=False)
    def page() -> FileResponse:
        return FileResponse(PAGE, media_type="text/html")

    @app.get("/api/chat")
    def info() -> dict:
        return {
            "role": chat.session.role,
            "label": chat.session.label,
            "team": [{"role": role, "label": role_label(role)} for role in TEAM],
        }

    @app.post("/api/chat", dependencies=[Depends(from_this_page)])
    def send(request: ChatRequest) -> StreamingResponse:
        try:
            events = chat.reply(request.message)
        except ChatBusy:
            raise busy from None
        return StreamingResponse(_stream(events), media_type="text/event-stream")

    @app.post("/api/reset", status_code=204, dependencies=[Depends(from_this_page)])
    def reset() -> Response:
        try:
            chat.reset()
        except ChatBusy:
            raise busy from None
        return Response(status_code=204)

    return app


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Chat with an AMS role in the browser.")
    parser.add_argument("role", nargs="?", default=DEFAULT_ROLE, help="default: coordinator")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT, help="default: 8000")
    args = parser.parse_args(argv)
    try:
        model = make_model()
        chat = WebChat(lambda: ChatSession(args.role, model=model))
    except (FileNotFoundError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    print(f"Open http://{HOST}:{args.port} in your browser. Ctrl-C stops the server.")
    uvicorn.run(create_app(chat), host=HOST, port=args.port)
    return 0


if __name__ == "__main__":
    sys.exit(main())
