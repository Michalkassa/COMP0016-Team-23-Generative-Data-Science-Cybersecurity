"""Send a message to one AMS role and return its reply.

Usage:
    python runner.py <role> "your message"

Example:
    python runner.py coordinator "Hello, who are you?"

Environment:
    OLLAMA_URL    Ollama server address (default http://localhost:11434)
    OLLAMA_MODEL  model name (default qwen3.5:9b)
"""

import json
import os
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Protocol

AGENTS_DIR = Path(__file__).resolve().parent / "agents"

DEFAULT_OLLAMA_URL = "http://localhost:11434"
DEFAULT_OLLAMA_MODEL = "qwen3.5:9b"

# Some models put their reasoning inline in the content instead of a separate field.
_THINK_BLOCK = re.compile(r"<think>.*?</think>", re.DOTALL)


class ChatModel(Protocol):
    def chat(self, messages: list[dict[str, str]]) -> str: ...


class OllamaModel:
    """Chat with a local Ollama server through its /api/chat endpoint."""

    def __init__(self, url: str | None = None, model: str | None = None, timeout: float = 600):
        self.url = (url or os.environ.get("OLLAMA_URL", DEFAULT_OLLAMA_URL)).rstrip("/")
        self.model = model or os.environ.get("OLLAMA_MODEL", DEFAULT_OLLAMA_MODEL)
        self.timeout = timeout

    def chat(self, messages: list[dict[str, str]]) -> str:
        body = json.dumps({"model": self.model, "messages": messages, "stream": False})
        request = urllib.request.Request(
            f"{self.url}/api/chat",
            data=body.encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                data = json.loads(response.read().decode("utf-8"))
        except urllib.error.URLError as exc:
            raise RuntimeError(f"Could not reach Ollama at {self.url}: {exc}") from exc

        # Only the final answer is returned; any "thinking" field is dropped.
        content = data.get("message", {}).get("content", "")
        return _THINK_BLOCK.sub("", content).strip()


def load_role(role: str) -> str:
    """Return the instructions in agents/<role>.md."""
    path = AGENTS_DIR / f"{role}.md"
    if not path.is_file():
        available = sorted(p.stem for p in AGENTS_DIR.glob("*.md") if not p.stem.startswith("_"))
        raise FileNotFoundError(
            f"Unknown role '{role}': {path} does not exist. Available roles: {available}"
        )
    return path.read_text(encoding="utf-8")


def run(role: str, message: str, model: ChatModel) -> str:
    """Send the user's message to the given role and return the model's reply."""
    messages = [
        {"role": "system", "content": load_role(role)},
        {"role": "user", "content": message},
    ]
    return model.chat(messages)


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 2:
        print('Usage: python runner.py <role> "your message"', file=sys.stderr)
        return 2
    role, message = args
    try:
        reply = run(role, message, OllamaModel())
    except (FileNotFoundError, RuntimeError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    # Windows consoles may not use UTF-8 by default.
    sys.stdout.reconfigure(encoding="utf-8")
    print(reply)
    return 0


if __name__ == "__main__":
    sys.exit(main())
