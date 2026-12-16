"""Tests for OllamaModel.stream. Ollama's HTTP reply is faked, so Ollama is not needed.

The fake lines follow what a local Ollama (0.40) sends for /api/chat with "stream": true:
one JSON object per line, thinking and content in separate fields, and a last line with
"done": true and the token counts.
"""

import io
import json
import urllib.error

import pytest
import runner
from runner import ChatEvent, OllamaModel

MESSAGES = [{"role": "user", "content": "Say hi in three words."}]


def line(**fields) -> bytes:
    return (json.dumps(fields) + "\n").encode("utf-8")


def chunk(content: str = "", thinking: str | None = None) -> bytes:
    message = {"role": "assistant", "content": content}
    if thinking is not None:
        message["thinking"] = thinking
    return line(model="m", message=message, done=False)


def done(prompt_tokens: int = 18, reply_tokens: int = 4) -> bytes:
    return line(
        model="m",
        message={"role": "assistant", "content": ""},
        done=True,
        done_reason="stop",
        prompt_eval_count=prompt_tokens,
        eval_count=reply_tokens,
    )


@pytest.fixture
def ollama(monkeypatch):
    """Replace urlopen; set `.lines` to what Ollama sends. Requests are kept in `.requests`."""

    class FakeOllama:
        lines: list[bytes] = []
        requests: list = []

        def urlopen(self, request, timeout=None):
            self.requests.append(request)
            return io.BytesIO(b"".join(self.lines))

    fake = FakeOllama()
    monkeypatch.setattr(runner.urllib.request, "urlopen", fake.urlopen)
    return fake


def test_payload_asks_for_a_stream_when_streaming():
    model = OllamaModel(model="m")

    assert model.payload(MESSAGES, stream=True)["stream"] is True
    assert model.payload(MESSAGES)["stream"] is False


def test_stream_posts_the_messages_to_api_chat_with_stream_on(ollama):
    ollama.lines = [chunk("Hi"), done()]

    list(OllamaModel(url="http://ollama:11434", model="m").stream(MESSAGES))

    request = ollama.requests[0]
    assert request.full_url == "http://ollama:11434/api/chat"
    body = json.loads(request.data)
    assert body["stream"] is True
    assert body["messages"] == MESSAGES


def test_stream_yields_thinking_then_text_then_done_with_token_counts(ollama):
    ollama.lines = [
        chunk(thinking="The user"),
        chunk(thinking=" wants hi."),
        chunk("Hello"),
        chunk(" there"),
        done(prompt_tokens=18, reply_tokens=4),
    ]

    events = list(OllamaModel(model="m").stream(MESSAGES))

    assert events == [
        ChatEvent("thinking", "The user"),
        ChatEvent("thinking", " wants hi."),
        ChatEvent("text", "Hello"),
        ChatEvent("text", " there"),
        ChatEvent("done", prompt_tokens=18, reply_tokens=4),
    ]


def test_stream_skips_empty_pieces(ollama):
    ollama.lines = [chunk(""), chunk("", thinking=""), chunk("Hi"), b"\n", done()]

    kinds = [event.kind for event in OllamaModel(model="m").stream(MESSAGES)]

    assert kinds == ["text", "done"]


def test_stream_done_without_token_counts_leaves_them_unset(ollama):
    ollama.lines = [chunk("Hi"), line(model="m", message={"content": ""}, done=True)]

    last = list(OllamaModel(model="m").stream(MESSAGES))[-1]

    assert last == ChatEvent("done")
    assert last.prompt_tokens is None and last.reply_tokens is None


def test_stream_raises_when_ollama_cannot_be_reached(monkeypatch):
    def refuse(request, timeout=None):
        raise urllib.error.URLError("Connection refused")

    monkeypatch.setattr(runner.urllib.request, "urlopen", refuse)

    with pytest.raises(RuntimeError, match="Could not reach Ollama at http://nowhere:1"):
        list(OllamaModel(url="http://nowhere:1", model="m").stream(MESSAGES))


def test_stream_raises_ollamas_own_error_message(ollama):
    ollama.lines = [line(error="model 'nope' not found")]

    with pytest.raises(RuntimeError, match="model 'nope' not found"):
        list(OllamaModel(model="nope").stream(MESSAGES))


def test_stream_raises_when_the_reply_stops_before_done(ollama):
    ollama.lines = [chunk("Hel")]

    with pytest.raises(RuntimeError, match="ended before the reply finished"):
        list(OllamaModel(model="m").stream(MESSAGES))


def test_stream_raises_on_a_line_that_is_not_json(ollama):
    ollama.lines = [chunk("Hi"), b"<html>502 Bad Gateway</html>\n"]

    with pytest.raises(RuntimeError, match="not JSON"):
        list(OllamaModel(model="m").stream(MESSAGES))


def test_stream_raises_on_json_that_is_not_an_object(ollama):
    ollama.lines = [chunk("Hi"), b"[1, 2, 3]\n"]

    with pytest.raises(RuntimeError, match="not a JSON object"):
        list(OllamaModel(model="m").stream(MESSAGES))


def test_stream_raises_on_a_line_that_is_not_utf8(ollama):
    ollama.lines = [chunk("Hi"), b"\xff\xfe broken\n"]

    with pytest.raises(RuntimeError, match="not valid UTF-8"):
        list(OllamaModel(model="m").stream(MESSAGES))


class DroppingResponse:
    """An HTTP response that sends its lines, then loses the connection."""

    def __init__(self, lines: list[bytes], failure: OSError):
        self.lines = lines
        self.failure = failure

    def __enter__(self):
        return self

    def __exit__(self, *exc_info):
        return False

    def __iter__(self):
        yield from self.lines
        raise self.failure


@pytest.mark.parametrize(
    "failure",
    [ConnectionResetError("Connection reset by peer"), TimeoutError("timed out")],
    ids=["reset", "timeout"],
)
def test_stream_raises_when_the_connection_drops_partway(monkeypatch, failure):
    response = DroppingResponse([chunk("Hel")], failure)
    monkeypatch.setattr(runner.urllib.request, "urlopen", lambda request, timeout=None: response)
    model = OllamaModel(url="http://ollama:11434", model="m")

    events = model.stream(MESSAGES)
    first = next(events)

    assert first == ChatEvent("text", "Hel")
    with pytest.raises(RuntimeError, match="Lost the connection to Ollama at http://ollama:11434"):
        next(events)
