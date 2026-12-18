"""Send a message to one AMS role and return its reply.

Usage:
    python D2-Meta-Statistician/runner.py <role> "your message"

Example:
    python D2-Meta-Statistician/runner.py coordinator "Hello, who are you?"

The system prompt is the body of agents/<role>.md (its YAML frontmatter is
parsed and not sent), then each skill the role lists, then the shared context
in context.md.

For a chat that keeps the conversation and streams replies, see session.py and chat.py.

Environment:
    OLLAMA_URL    Ollama server address (default http://localhost:11434)
    OLLAMA_MODEL    model name (default qwen3.5:4b)
    OLLAMA_NUM_CTX  context window in tokens (default 16384). Ollama's own
                    default (often 4096) is too small: it cuts the system prompt.
    OLLAMA_THINK    "0" turns the model's thinking off (faster), "1" turns it
                    on; unset leaves the model's default
"""

import json
import os
import re
import sys
import urllib.error
import urllib.request
from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal, Protocol

import yaml

BASE_DIR = Path(__file__).resolve().parent
AGENTS_DIR = BASE_DIR / "agents"
SKILLS_DIR = BASE_DIR / "skills"
CONTEXT_FILE = BASE_DIR / "context.md"

DEFAULT_OLLAMA_URL = "http://localhost:11434"
DEFAULT_OLLAMA_MODEL = "qwen3.5:4b"
# Role file + skills + context.md is at most about 5k words (roughly 7k tokens);
# leave room for the chat and reasoning.
DEFAULT_NUM_CTX = 16384

# Some models put their reasoning inline in the content instead of a separate field.
_THINK_BLOCK = re.compile(r"<think>.*?</think>", re.DOTALL)


def env_flag(name: str) -> bool | None:
    """Read a yes/no environment variable; None if unset or empty."""
    value = os.environ.get(name, "").strip().lower()
    if not value:
        return None
    if value in ("1", "true", "yes", "on"):
        return True
    if value in ("0", "false", "no", "off"):
        return False
    raise ValueError(f"{name} must be 0 or 1, not {value!r}")


class ChatModel(Protocol):
    def chat(self, messages: list[dict[str, str]]) -> str: ...


EventKind = Literal["waiting", "thinking", "text", "done", "error"]


@dataclass(frozen=True)
class ChatEvent:
    """One step of a streamed reply.

    kind:  "waiting" (message sent, nothing back yet), "thinking" (a piece of the model's
           reasoning), "text" (a piece of the answer), "done" (the reply is complete) or
           "error" (the reply failed).
    text:  the piece of thinking or answer; the whole answer on "done"; the message on "error".
    The timings (in seconds) and token counts are set on "done" when they are known.
    """

    kind: EventKind
    text: str = ""
    seconds: float | None = None
    first_word_seconds: float | None = None
    prompt_tokens: int | None = None
    reply_tokens: int | None = None


class OllamaModel:
    """Chat with a local Ollama server through its /api/chat endpoint."""

    def __init__(
        self,
        url: str | None = None,
        model: str | None = None,
        timeout: float = 600,
        num_ctx: int | None = None,
        think: bool | None = None,
    ):
        self.url = (url or os.environ.get("OLLAMA_URL", DEFAULT_OLLAMA_URL)).rstrip("/")
        self.model = model or os.environ.get("OLLAMA_MODEL", DEFAULT_OLLAMA_MODEL)
        self.timeout = timeout
        self.num_ctx = num_ctx or int(os.environ.get("OLLAMA_NUM_CTX", DEFAULT_NUM_CTX))
        self.think = think if think is not None else env_flag("OLLAMA_THINK")

    def payload(self, messages: list[dict[str, str]], stream: bool = False) -> dict[str, Any]:
        """The JSON body sent to /api/chat."""
        body: dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "stream": stream,
            "options": {"num_ctx": self.num_ctx},
        }
        if self.think is not None:
            body["think"] = self.think
        return body

    def _request(
        self, messages: list[dict[str, str]], stream: bool = False
    ) -> urllib.request.Request:
        """The POST request to /api/chat."""
        return urllib.request.Request(
            f"{self.url}/api/chat",
            data=json.dumps(self.payload(messages, stream)).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )

    def _open(self, messages: list[dict[str, str]], stream: bool = False):
        """Send the request; raise RuntimeError if Ollama can't be reached."""
        try:
            return urllib.request.urlopen(self._request(messages, stream), timeout=self.timeout)
        except urllib.error.URLError as exc:
            raise RuntimeError(f"Could not reach Ollama at {self.url}: {exc}") from exc

    def chat(self, messages: list[dict[str, str]]) -> str:
        with self._open(messages) as response:
            data = json.loads(response.read().decode("utf-8"))

        # Only the final answer is returned; any "thinking" field is dropped.
        content = data.get("message", {}).get("content", "")
        return _THINK_BLOCK.sub("", content).strip()

    def stream(self, messages: list[dict[str, str]]) -> Iterator[ChatEvent]:
        """Yield the reply as it is written: "thinking" and "text" pieces, then "done".

        Raises RuntimeError if Ollama can't be reached, reports an error, sends something
        that isn't JSON, or stops before the reply is complete.
        """
        with self._open(messages, stream=True) as response:
            try:
                for raw in response:
                    data = _stream_line(raw)
                    if data is None:
                        continue
                    yield from _stream_pieces(data)
                    if data.get("done"):
                        return
            except OSError as exc:  # the connection dropped partway through
                raise RuntimeError(f"Lost the connection to Ollama at {self.url}: {exc}") from exc
        raise RuntimeError("Ollama's stream ended before the reply finished")


def _stream_line(raw: bytes) -> dict[str, Any] | None:
    """Parse one line of Ollama's stream; None for a blank line."""
    try:
        text = raw.decode("utf-8").strip()
    except UnicodeDecodeError as exc:
        raise RuntimeError(f"Ollama sent a line that is not valid UTF-8: {raw[:80]!r}") from exc
    if not text:
        return None
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"Ollama sent a line that is not JSON: {text[:80]!r}") from exc
    if not isinstance(data, dict):
        raise RuntimeError(f"Ollama sent a line that is not a JSON object: {text[:80]!r}")
    if "error" in data:
        raise RuntimeError(f"Ollama reported an error: {data['error']}")
    return data


def _stream_pieces(data: dict[str, Any]) -> Iterator[ChatEvent]:
    """The events in one parsed line: its thinking, its text, and "done" if it is the last."""
    message = data.get("message") or {}
    if message.get("thinking"):
        yield ChatEvent("thinking", message["thinking"])
    if message.get("content"):
        yield ChatEvent("text", message["content"])
    if data.get("done"):
        yield ChatEvent(
            "done", prompt_tokens=data.get("prompt_eval_count"), reply_tokens=data.get("eval_count")
        )


@dataclass
class Role:
    """An agent file split into its frontmatter and its instructions."""

    name: str
    description: str
    instructions: str
    skills: list[str] = field(default_factory=list)
    tools: list[str] = field(default_factory=list)
    meta: dict[str, Any] = field(default_factory=dict)


def available_roles() -> list[str]:
    """Names of the agent files, without templates (files starting with '_')."""
    return sorted(p.stem for p in AGENTS_DIR.glob("*.md") if not p.stem.startswith("_"))


def split_frontmatter(text: str) -> tuple[dict[str, Any], str]:
    """Split '---' YAML frontmatter from the body. Text without frontmatter gives {}."""
    lines = text.splitlines(keepends=True)
    if not lines or lines[0].strip() != "---":
        return {}, text
    for i, line in enumerate(lines[1:], start=1):
        if line.strip() == "---":
            meta = yaml.safe_load("".join(lines[1:i])) or {}
            if not isinstance(meta, dict):
                raise ValueError("frontmatter must be a YAML mapping")
            return meta, "".join(lines[i + 1 :]).strip() + "\n"
    raise ValueError("frontmatter starts with '---' but is never closed")


def load_role(role: str) -> Role:
    """Read and parse agents/<role>.md."""
    path = AGENTS_DIR / f"{role}.md"
    if not path.is_file():
        raise FileNotFoundError(
            f"Unknown role '{role}': {path} does not exist. Available roles: {available_roles()}"
        )
    try:
        meta, body = split_frontmatter(path.read_text(encoding="utf-8"))
    except (ValueError, yaml.YAMLError) as exc:
        raise ValueError(f"Bad frontmatter in {path}: {exc}") from exc
    return Role(
        name=meta.get("name", role),
        description=meta.get("description", ""),
        instructions=body,
        skills=list(meta.get("skills") or []),
        tools=list(meta.get("tools") or []),
        meta=meta,
    )


def load_skill(name: str) -> str:
    """Return skills/<name>/SKILL.md, then every other .md file in the folder.

    The other files (for example charts/types/*.md) are read in path order,
    including subfolders. Files or folders starting with '_' are templates and
    are skipped. Frontmatter is not sent.
    """
    folder = SKILLS_DIR / name
    main = folder / "SKILL.md"
    if not main.is_file():
        raise FileNotFoundError(f"Unknown skill '{name}': {main} does not exist")
    extra = sorted(
        p
        for p in folder.rglob("*.md")
        if p != main and not any(part.startswith("_") for part in p.relative_to(folder).parts)
    )
    parts = []
    for path in [main, *extra]:
        try:
            _, body = split_frontmatter(path.read_text(encoding="utf-8"))
        except (ValueError, yaml.YAMLError) as exc:
            raise ValueError(f"Bad frontmatter in {path}: {exc}") from exc
        parts.append(body.strip())
    return "\n\n".join(parts)


def load_context() -> str:
    """Return the shared context sent to every role ('' if context.md is missing)."""
    if not CONTEXT_FILE.is_file():
        return ""
    return CONTEXT_FILE.read_text(encoding="utf-8").strip()


def system_prompt(role: str) -> str:
    """The role's instructions, then its skills in frontmatter order, then the shared context."""
    parsed = load_role(role)
    try:
        skills = [load_skill(name) for name in parsed.skills]
    except FileNotFoundError as exc:
        raise FileNotFoundError(f"Role '{role}' lists a missing skill. {exc}") from exc
    parts = [parsed.instructions.strip(), *skills, load_context()]
    return "\n\n".join(p for p in parts if p) + "\n"


def run(role: str, message: str, model: ChatModel) -> str:
    """Send the user's message to the given role and return the model's reply."""
    messages = [
        {"role": "system", "content": system_prompt(role)},
        {"role": "user", "content": message},
    ]
    return model.chat(messages)


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 2:
        print('Usage: python D2-Meta-Statistician/runner.py <role> "your message"', file=sys.stderr)
        return 2
    role, message = args
    try:
        reply = run(role, message, OllamaModel())
    except (FileNotFoundError, RuntimeError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    # Windows consoles may not use UTF-8 by default.
    sys.stdout.reconfigure(encoding="utf-8")
    print(reply)
    return 0


if __name__ == "__main__":
    sys.exit(main())
