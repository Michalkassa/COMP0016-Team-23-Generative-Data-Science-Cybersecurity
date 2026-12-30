"""Tests for web.py, the local server behind the web chat page. They use FakeStreamModel,
so Ollama is not needed. The page itself (web/index.html) is checked by hand in a browser.

POST /api/chat answers with server-sent events, one per ChatEvent:

    event: text
    data: {"kind": "text", "text": "Hello", ...}
"""

import json
import threading
import time

import anyio
import pytest
import web
from fastapi.testclient import TestClient
from runner import ChatEvent
from session import ChatSession
from test_session import FakeClock, FakeStreamModel, reply
from web import MAX_MESSAGE_CHARS, ChatBusy, WebChat, create_app

TEAM = [
    {"role": "coordinator", "label": "Coordinator"},
    {"role": "data_analyst", "label": "Data Analyst"},
    {"role": "experimenter", "label": "Experimenter"},
    {"role": "reviewer", "label": "Reviewer"},
    {"role": "interpreter", "label": "Interpreter"},
]


def server_with(*replies):
    """A test client for the server, its fake model and its WebChat."""
    clock = FakeClock()
    model = FakeStreamModel(clock, *replies)
    chat = WebChat(lambda: ChatSession(model=model, clock=clock))
    return TestClient(create_app(chat)), model, chat


def events(response) -> list[dict]:
    """The server-sent events in a response: each event's data, plus its name as "event"."""
    found = []
    for block in response.text.strip().split("\n\n"):
        fields = dict(line.split(": ", 1) for line in block.splitlines())
        found.append({"event": fields["event"], **json.loads(fields["data"])})
    return found


def sent_messages(model: FakeStreamModel) -> list[str]:
    """The last user message of every call to the model."""
    return [call[-1]["content"] for call in model.calls]


def test_home_page_is_the_chat_page():
    client, _, _ = server_with()

    response = client.get("/")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")
    assert "Meta-Statistician" in response.text


def test_chat_info_names_the_role_and_the_team_in_order():
    client, _, _ = server_with()

    info = client.get("/api/chat").json()

    assert info == {"role": "coordinator", "label": "Coordinator", "team": TEAM}


def test_message_is_answered_with_a_stream_of_events():
    client, _, _ = server_with(reply("Hello", " there"))

    response = client.post("/api/chat", json={"message": "Hi"})

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")
    assert [(e["event"], e["text"]) for e in events(response)] == [
        ("waiting", ""),
        ("text", "Hello"),
        ("text", " there"),
        ("done", "Hello there"),
    ]


def test_each_event_carries_all_its_fields():
    client, _, _ = server_with(reply("Coordinator: Hello", tokens=(18, 4)))

    done = events(client.post("/api/chat", json={"message": "Hi"}))[-1]

    assert done == {
        "event": "done",
        "kind": "done",
        "text": "Hello",
        "seconds": 1.0,
        "first_word_seconds": 0.5,
        "prompt_tokens": 18,
        "reply_tokens": 4,
    }


def test_conversation_is_kept_between_messages():
    client, model, _ = server_with(reply("Hi World."), reply("Yes."))

    client.post("/api/chat", json={"message": "I'm World."})
    client.post("/api/chat", json={"message": "Remember me?"})

    assert model.calls[1][1:] == [
        {"role": "user", "content": "I'm World."},
        {"role": "assistant", "content": "Hi World."},
        {"role": "user", "content": "Remember me?"},
    ]


def test_model_failure_is_an_error_event_and_the_chat_goes_on():
    down = [RuntimeError("Could not reach Ollama at http://localhost:11434")]
    client, _, _ = server_with(down, reply("Back."))

    first = client.post("/api/chat", json={"message": "Hi"})
    second = client.post("/api/chat", json={"message": "Hi again"})

    assert first.status_code == 200
    last = events(first)[-1]
    assert (last["event"], last["kind"]) == ("error", "error")
    assert last["text"] == "Could not reach Ollama at http://localhost:11434"
    assert events(second)[-1]["text"] == "Back."


@pytest.mark.parametrize(
    "body",
    [{}, {"message": ""}, {"message": "   \n"}, {"message": 42}, {"message": "x" * 4001}],
    ids=["missing", "empty", "blank", "not-text", "too-long"],
)
def test_bad_message_is_refused_without_calling_the_model(body):
    client, model, _ = server_with(reply("Hi"))

    response = client.post("/api/chat", json=body)

    assert response.status_code == 422
    assert model.calls == []


def test_longest_allowed_message_is_accepted():
    client, model, _ = server_with(reply("Hi"))

    response = client.post("/api/chat", json={"message": "x" * MAX_MESSAGE_CHARS})

    assert response.status_code == 200
    assert MAX_MESSAGE_CHARS == 4000
    assert len(model.calls) == 1


def test_message_while_a_reply_is_being_written_is_refused():
    client, model, chat = server_with(reply("Hel", "lo"), reply("Hi"))
    open_reply = chat.reply("first")
    next(open_reply)  # the first reply has started

    response = client.post("/api/chat", json={"message": "second"})

    assert response.status_code == 409
    assert "second" not in sent_messages(model)


def test_chat_accepts_messages_again_after_a_reply_is_stopped():
    """A browser that closes the page stops reading; the next message must still work."""
    client, model, chat = server_with(reply("Hel", "lo"), reply("Hi"))
    open_reply = chat.reply("first")
    next(open_reply)
    open_reply.close()

    response = client.post("/api/chat", json={"message": "second"})

    assert response.status_code == 200
    assert sent_messages(model)[-1] == "second"


def test_new_chat_forgets_the_conversation():
    client, model, _ = server_with(reply("Hi World."), reply("Hello."))
    client.post("/api/chat", json={"message": "I'm World."})

    response = client.post("/api/reset")
    client.post("/api/chat", json={"message": "Who am I?"})

    assert response.status_code == 204
    assert model.calls[1][1:] == [{"role": "user", "content": "Who am I?"}]


def test_new_chat_while_a_reply_is_being_written_is_refused():
    client, _, chat = server_with(reply("Hel", "lo"))
    open_reply = chat.reply("first")
    next(open_reply)

    assert client.post("/api/reset").status_code == 409


@pytest.mark.parametrize("path", ["/api/chat", "/api/reset"])
def test_requests_from_another_website_are_refused(path):
    """Any website open in the browser could otherwise post to the chat on localhost."""
    client, model, _ = server_with(reply("Hi"))

    response = client.post(path, json={"message": "Hi"}, headers={"Origin": "https://evil.example"})

    assert response.status_code == 403
    assert model.calls == []


def test_requests_from_the_chat_page_itself_are_accepted():
    client, _, _ = server_with(reply("Hi"))

    response = client.post(
        "/api/chat", json={"message": "Hi"}, headers={"Origin": "http://testserver"}
    )

    assert response.status_code == 200


def test_main_serves_on_this_computer_only(monkeypatch):
    started = {}
    monkeypatch.setattr(web.uvicorn, "run", lambda app, **options: started.update(options))

    code = web.main([])

    assert code == 0
    assert started["host"] == "127.0.0.1"
    assert started["port"] == 8000


def test_main_takes_a_port_and_a_role(monkeypatch):
    started = {}
    apps = []

    def run(app, **options):
        apps.append(app)
        started.update(options)

    monkeypatch.setattr(web.uvicorn, "run", run)

    web.main(["--port", "8123", "reviewer"])

    assert started["port"] == 8123
    assert TestClient(apps[0]).get("/api/chat").json()["label"] == "Reviewer"


def test_main_with_an_unknown_role_prints_an_error(monkeypatch, capsys):
    monkeypatch.setattr(web.uvicorn, "run", lambda app, **options: pytest.fail("started"))

    code = web.main(["no_such_role"])

    assert code == 1
    assert "no_such_role" in capsys.readouterr().err


class SlowModel:
    """Writes a long reply a piece at a time, like Ollama; notes when its stream is closed."""

    def __init__(self):
        self.closed = threading.Event()
        self.calls: list = []

    def stream(self, messages):
        self.calls.append(messages)
        try:
            for i in range(500):
                time.sleep(0.01)
                yield ChatEvent("text", f"word{i} ")
            yield ChatEvent("done")
        finally:
            self.closed.set()


def test_browser_leaving_partway_stops_the_reply_and_frees_the_chat():
    """Regression: the reply went on in the background and every later message got 409."""
    model = SlowModel()
    chat = WebChat(lambda: ChatSession(model=model))
    app = create_app(chat)
    body = json.dumps({"message": "Write a long story."}).encode()
    sent: list[dict] = []
    asked = False

    async def receive():
        nonlocal asked
        if not asked:
            asked = True
            return {"type": "http.request", "body": body, "more_body": False}
        while not any(m["type"] == "http.response.body" and m.get("body") for m in sent):
            await anyio.sleep(0.01)  # leave once the first piece has arrived
        return {"type": "http.disconnect"}

    async def send(message):
        sent.append(message)

    scope = {
        "type": "http",
        "asgi": {"version": "3.0", "spec_version": "2.3"},  # what uvicorn reports
        "http_version": "1.1",
        "method": "POST",
        "scheme": "http",
        "path": "/api/chat",
        "raw_path": b"/api/chat",
        "query_string": b"",
        "root_path": "",
        "headers": [(b"host", b"127.0.0.1:8000"), (b"content-type", b"application/json")],
        "client": ("127.0.0.1", 50000),
        "server": ("127.0.0.1", 8000),
    }

    async def browser_leaves_then_sends_again():
        await app(scope, receive, send)
        # still inside the running server, as when the next message comes in
        stopped = await anyio.to_thread.run_sync(model.closed.wait, 2)
        try:
            chat.reset()
            free = True
        except ChatBusy:
            free = False
        return stopped, free

    stopped, free = anyio.run(browser_leaves_then_sends_again)

    assert stopped, "the model's stream was left running"
    assert free, "the chat still refuses new messages"
