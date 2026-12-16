"""Chat with one AMS role in the terminal; replies appear as the model writes them.

Usage:
    python D2-Meta-Statistician/chat.py [role]      (default role: coordinator)

Type /exit (or press Ctrl-D) to leave. Ctrl-C stops the reply being written; at the prompt
it leaves. After each reply the time taken and the number of tokens are shown.

Thinking is off unless OLLAMA_THINK=1: on a small local model it can take minutes before the
first word. The other settings (OLLAMA_URL, OLLAMA_MODEL, OLLAMA_NUM_CTX) are as in runner.py.
"""

import sys
import threading
import time
from collections.abc import Callable
from typing import TextIO

from runner import ChatEvent, OllamaModel, env_flag
from session import DEFAULT_ROLE, ChatSession, StreamingModel

EXIT_COMMANDS = {"/exit", "/quit"}
PROMPT = "\nYou: "
# How often the "is thinking… 3s" counter is redrawn in a real terminal.
TICK_SECONDS = 0.2
CLEAR_LINE = "\r\033[K"


def make_model() -> OllamaModel:
    """The Ollama model for the chat, with thinking off unless OLLAMA_THINK turns it on."""
    return OllamaModel(think=bool(env_flag("OLLAMA_THINK")))


class ThinkingIndicator:
    """Shows "<label> is thinking… 3s" until stop() is called.

    In a real terminal the seconds count up and the line is wiped on stop(). Anywhere else
    (a file, a pipe, a test) the text is printed once, without the counter.
    """

    def __init__(self, label: str, out: TextIO):
        self.text = f"{label} is thinking…"
        self.out = out
        self._stopped = threading.Event()
        self._thread: threading.Thread | None = None

    def start(self) -> None:
        if not self.out.isatty():
            print(self.text, file=self.out, flush=True)
            return
        self._thread = threading.Thread(target=self._count, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        """Stop the counter and wipe its line. Safe to call more than once."""
        if self._thread is None:
            return
        self._stopped.set()
        self._thread.join()
        self._thread = None
        self.out.write(CLEAR_LINE)
        self.out.flush()

    def _count(self) -> None:
        start = time.monotonic()
        while True:
            self.out.write(f"\r{self.text} {int(time.monotonic() - start)}s")
            self.out.flush()
            if self._stopped.wait(TICK_SECONDS):
                return


def stats(done: ChatEvent) -> str:
    """e.g. "(4.2 s, first word after 1.3 s, 57 tokens out, 6012 in)"."""
    parts = [f"{done.seconds:.1f} s"] if done.seconds is not None else []
    if done.first_word_seconds is not None:
        parts.append(f"first word after {done.first_word_seconds:.1f} s")
    if done.reply_tokens is not None:
        parts.append(f"{done.reply_tokens} tokens out")
    if done.prompt_tokens is not None:
        parts.append(f"{done.prompt_tokens} in")
    return f"({', '.join(parts)})"


def show_reply(session: ChatSession, message: str, out: TextIO) -> None:
    """Send one message and print the reply as it streams in."""
    indicator = ThinkingIndicator(session.label, out)
    started = False  # has "<label>: " been printed?

    def begin() -> None:
        nonlocal started
        indicator.stop()
        if not started:
            print(f"{session.label}: ", end="", file=out)
            started = True

    indicator.start()
    try:
        for event in session.send(message):
            if event.kind == "text":
                begin()
                print(event.text, end="", file=out, flush=True)
            elif event.kind == "done":
                begin()
                print(f"\n{stats(event)}", file=out)
            elif event.kind == "error":
                indicator.stop()
                new_line = "\n" if started else ""
                print(f"{new_line}Error: {event.text}", file=out)
    finally:
        indicator.stop()


def run_terminal(
    session: ChatSession,
    read: Callable[[str], str] | None = None,
    out: TextIO | None = None,
) -> int:
    """Chat until /exit, Ctrl-D or Ctrl-C at the prompt. Returns the exit code (0)."""
    read = read or input
    out = out or sys.stdout
    print(f"Chatting with the {session.label}. Type /exit or press Ctrl-D to leave.", file=out)
    while True:
        try:
            message = read(PROMPT).strip()
        except (EOFError, KeyboardInterrupt):
            print(file=out)
            return 0
        if not message:
            continue
        if message in EXIT_COMMANDS:
            return 0
        try:
            show_reply(session, message, out)
        except KeyboardInterrupt:
            print("\n(stopped)", file=out)


def main(argv: list[str] | None = None, model: StreamingModel | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) > 1:
        print("Usage: python D2-Meta-Statistician/chat.py [role]", file=sys.stderr)
        return 2
    role = args[0] if args else DEFAULT_ROLE
    try:
        session = ChatSession(role, model=model if model is not None else make_model())
    except (FileNotFoundError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    # Windows consoles may not use UTF-8 by default.
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    return run_terminal(session)


if __name__ == "__main__":
    sys.exit(main())
