"""A chat with one AMS role: keeps the conversation and streams each reply as events.

    session = ChatSession("coordinator")
    for event in session.send("Hello, who are you?"):
        ...  # "waiting", then "thinking" / "text" pieces, then "done" or "error"

Used by the terminal chat (chat.py) and later the web chat. The conversation lives only in
memory: a new session starts a new conversation. A reply that fails or is stopped part way
is not remembered, so the model never sees a half answer.

Each agent file tells its role to start a reply with its name ("Coordinator: ..."). A chat
already shows who is speaking, so that name is taken off the text passed on; the remembered
conversation keeps the reply exactly as the model wrote it.
"""

import time
from collections.abc import Callable, Iterable, Iterator
from typing import Protocol

from runner import ChatEvent, OllamaModel, system_prompt

DEFAULT_ROLE = "coordinator"

Message = dict[str, str]


def role_label(role: str) -> str:
    """A role's name in words, e.g. "data_analyst" -> "Data Analyst"."""
    return role.replace("_", " ").title()


class StreamingModel(Protocol):
    def stream(self, messages: list[Message]) -> Iterable[ChatEvent]: ...


class RoleNameFilter:
    """Takes "<label>:" (and the spaces after it) off the start of a streamed reply.

    Feed it each piece of the reply in turn; it returns the text to show now. The start is
    held back until it is clear whether it is the role name, so call flush() at the end to
    get back anything still held.
    """

    def __init__(self, label: str):
        self.name = f"{label}:"
        self.state = "start"  # "start" -> "after_name" (dropping spaces) -> "passing"
        self.held = ""

    def feed(self, piece: str) -> str:
        if self.state == "passing":
            return piece
        if self.state == "after_name":
            shown = piece.lstrip()
            self.state = "passing" if shown else "after_name"
            return shown
        self.held += piece
        start = self.held.lstrip()
        if start.startswith(self.name):
            self.state, self.held = "after_name", ""
            return self.feed(start[len(self.name) :])
        if self.name.startswith(start):  # could still become the name
            return ""
        self.state = "passing"
        return self.flush()

    def flush(self) -> str:
        held, self.held = self.held, ""
        return held


class ChatSession:
    def __init__(
        self,
        role: str = DEFAULT_ROLE,
        model: StreamingModel | None = None,
        clock: Callable[[], float] = time.monotonic,
    ):
        self.role = role
        self.system_prompt = system_prompt(role)  # fails here for an unknown role
        self.model = model if model is not None else OllamaModel()
        self.clock = clock
        self.history: tuple[Message, ...] = ()

    @property
    def label(self) -> str:
        """The role's name in words, e.g. "Data Analyst"."""
        return role_label(self.role)

    def send(self, message: str) -> Iterator[ChatEvent]:
        """Send a message and yield the reply as events. Raises ValueError if it is blank."""
        if not message.strip():
            raise ValueError("The message is empty")
        return self._reply(message)

    def _reply(self, message: str) -> Iterator[ChatEvent]:
        asked = (*self.history, {"role": "user", "content": message})
        start = self.clock()
        yield ChatEvent("waiting")

        written: list[str] = []  # the reply as the model wrote it
        shown: list[str] = []  # the reply as passed on, without the role name
        name_filter = RoleNameFilter(self.label)
        first_word: float | None = None
        last = ChatEvent("done")
        try:
            for event in self.model.stream([self._system_message(), *asked]):
                if event.kind == "done":
                    last = event
                elif event.kind == "text":
                    first_word = self.clock() - start if first_word is None else first_word
                    written.append(event.text)
                    yield from _shown(name_filter.feed(event.text), shown)
                else:
                    yield event
        except RuntimeError as exc:
            yield ChatEvent("error", str(exc))
            return
        yield from _shown(name_filter.flush(), shown)

        self.history = (*asked, {"role": "assistant", "content": "".join(written)})
        yield ChatEvent(
            "done",
            text="".join(shown),
            seconds=self.clock() - start,
            first_word_seconds=first_word,
            prompt_tokens=last.prompt_tokens,
            reply_tokens=last.reply_tokens,
        )

    def _system_message(self) -> Message:
        return {"role": "system", "content": self.system_prompt}


def _shown(text: str, shown: list[str]) -> Iterator[ChatEvent]:
    """A "text" event for `text` if there is any, noting it in `shown`."""
    if text:
        shown.append(text)
        yield ChatEvent("text", text)
