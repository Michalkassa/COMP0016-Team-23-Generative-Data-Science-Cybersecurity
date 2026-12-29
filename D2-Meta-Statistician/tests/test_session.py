"""Tests for session.py: a chat with one role that keeps the conversation and streams replies.

They use FakeStreamModel and FakeClock, so Ollama is not needed and timings are exact.
"""

from collections.abc import Iterator

import pytest
from runner import ChatEvent, system_prompt
from session import ChatSession


class FakeClock:
    """A clock the fake model moves forward; the session reads it with clock()."""

    def __init__(self, start: float = 100.0):
        self.now = start

    def __call__(self) -> float:
        return self.now


class FakeStreamModel:
    """Stand-in for OllamaModel.stream: plays back scripted replies, one per call.

    A reply is a list of (time, event) pairs; the clock is set to `time` just before the
    event is yielded. An exception in the list is raised at that point instead.
    """

    def __init__(self, clock: FakeClock, *replies: list):
        self.clock = clock
        self.replies = list(replies)
        self.calls: list[list[dict[str, str]]] = []

    def stream(self, messages: list[dict[str, str]]) -> Iterator[ChatEvent]:
        self.calls.append(messages)
        for item in self.replies[len(self.calls) - 1]:
            if isinstance(item, BaseException):
                raise item
            self.clock.now, event = item
            yield event


def reply(*words: str, thinking: str = "", tokens: tuple[int, int] = (18, 4), start=100.0):
    """A scripted reply: optional thinking, then each word half a second apart, then done."""
    items, t = [], start
    if thinking:
        t += 0.5
        items.append((t, ChatEvent("thinking", thinking)))
    for word in words:
        t += 0.5
        items.append((t, ChatEvent("text", word)))
    t += 0.5
    items.append((t, ChatEvent("done", prompt_tokens=tokens[0], reply_tokens=tokens[1])))
    return items


@pytest.fixture
def clock():
    return FakeClock()


def test_default_role_is_the_coordinator(clock):
    session = ChatSession(model=FakeStreamModel(clock, reply("Hi")), clock=clock)

    assert session.role == "coordinator"
    assert session.label == "Coordinator"


def test_label_is_the_role_name_in_words(clock):
    session = ChatSession("data_analyst", model=FakeStreamModel(clock), clock=clock)

    assert session.label == "Data Analyst"


def test_unknown_role_fails_at_the_start(clock):
    with pytest.raises(FileNotFoundError, match="no_such_role"):
        ChatSession("no_such_role", model=FakeStreamModel(clock), clock=clock)


def test_first_event_is_waiting_before_the_model_answers(clock):
    model = FakeStreamModel(clock, reply("Hi"))
    session = ChatSession(model=model, clock=clock)

    events = session.send("Hello")
    first = next(events)

    assert first == ChatEvent("waiting")


def test_thinking_and_text_are_passed_on_in_order(clock):
    model = FakeStreamModel(clock, reply("Hello", " there", thinking="Greet them."))
    session = ChatSession(model=model, clock=clock)

    events = list(session.send("Hello"))

    assert [(e.kind, e.text) for e in events[:-1]] == [
        ("waiting", ""),
        ("thinking", "Greet them."),
        ("text", "Hello"),
        ("text", " there"),
    ]


def test_done_carries_the_whole_reply_timings_and_tokens(clock):
    # thinking at +0.5 s, first word at +1.0 s, second at +1.5 s, done at +2.0 s
    model = FakeStreamModel(clock, reply("Hello", " there", thinking="Hm.", tokens=(18, 4)))
    session = ChatSession(model=model, clock=clock)

    last = list(session.send("Hello"))[-1]

    assert last == ChatEvent(
        "done",
        text="Hello there",
        seconds=2.0,
        first_word_seconds=1.0,
        prompt_tokens=18,
        reply_tokens=4,
    )


def test_model_gets_the_role_system_prompt_then_the_message(clock):
    model = FakeStreamModel(clock, reply("Hi"))
    session = ChatSession(model=model, clock=clock)

    list(session.send("Is my detector any good?"))

    assert model.calls[0] == [
        {"role": "system", "content": system_prompt("coordinator")},
        {"role": "user", "content": "Is my detector any good?"},
    ]


def test_conversation_is_kept_between_messages(clock):
    model = FakeStreamModel(clock, reply("Hello", " World."), reply("Yes."))
    session = ChatSession(model=model, clock=clock)

    list(session.send("I'm World."))
    list(session.send("Do you remember me?"))

    assert model.calls[1][1:] == [
        {"role": "user", "content": "I'm World."},
        {"role": "assistant", "content": "Hello World."},
        {"role": "user", "content": "Do you remember me?"},
    ]


def test_history_holds_messages_and_replies_but_not_thinking(clock):
    model = FakeStreamModel(clock, reply("Hi.", thinking="secret reasoning"))
    session = ChatSession(model=model, clock=clock)

    list(session.send("Hello"))

    assert session.history == (
        {"role": "user", "content": "Hello"},
        {"role": "assistant", "content": "Hi."},
    )


def test_model_failure_gives_an_error_event_and_leaves_history_unchanged(clock):
    model = FakeStreamModel(
        clock, [RuntimeError("Could not reach Ollama at http://localhost:11434")], reply("Hi.")
    )
    session = ChatSession(model=model, clock=clock)

    events = list(session.send("Hello"))

    assert events[-1] == ChatEvent("error", "Could not reach Ollama at http://localhost:11434")
    assert session.history == ()


def test_failure_partway_through_a_reply_keeps_no_half_reply(clock):
    half = [(100.5, ChatEvent("text", "Hel")), RuntimeError("Ollama's reply ended early")]
    model = FakeStreamModel(clock, half)
    session = ChatSession(model=model, clock=clock)

    events = list(session.send("Hello"))

    assert events[-1].kind == "error"
    assert session.history == ()


def test_chat_goes_on_after_an_error(clock):
    model = FakeStreamModel(clock, [RuntimeError("down")], reply("Hi."))
    session = ChatSession(model=model, clock=clock)

    list(session.send("Hello"))
    last = list(session.send("Hello again"))[-1]

    assert last.kind == "done"
    assert model.calls[1][1:] == [{"role": "user", "content": "Hello again"}]


def test_reply_stopped_by_the_reader_is_not_kept(clock):
    """Ctrl-C in a client stops reading the events; the half reply must not be remembered."""
    model = FakeStreamModel(clock, reply("Hel", "lo", " there"))
    session = ChatSession(model=model, clock=clock)

    events = session.send("Hello")
    next(events)  # waiting
    next(events)  # "Hel"
    events.close()

    assert session.history == ()


@pytest.mark.parametrize("message", ["", "   ", "\n"])
def test_empty_message_is_refused_without_calling_the_model(clock, message):
    model = FakeStreamModel(clock, reply("Hi"))
    session = ChatSession(model=model, clock=clock)

    with pytest.raises(ValueError, match="empty"):
        list(session.send(message))
    assert model.calls == []


# The agent files tell each role to start its reply with its name ("Coordinator: ...").
# The chat already shows the name, so the session takes it off what it passes on, but the
# remembered conversation keeps the reply as the model wrote it.


def shown(events: list[ChatEvent]) -> str:
    return "".join(e.text for e in events if e.kind == "text")


def test_role_name_the_model_starts_with_is_not_passed_on(clock):
    model = FakeStreamModel(clock, reply("Coordinator: Hello", " World."))
    session = ChatSession(model=model, clock=clock)

    events = list(session.send("Hello"))

    assert shown(events) == "Hello World."
    assert events[-1].text == "Hello World."


def test_role_name_split_over_several_pieces_is_taken_off(clock):
    model = FakeStreamModel(clock, reply("Coord", "inator", ":", " Hello", " World."))
    session = ChatSession(model=model, clock=clock)

    events = list(session.send("Hello"))

    assert shown(events) == "Hello World."


def test_role_name_after_leading_blank_lines_is_taken_off(clock):
    model = FakeStreamModel(clock, reply("\n\nCoordinator:", "\nHello."))
    session = ChatSession(model=model, clock=clock)

    assert shown(list(session.send("Hello"))) == "Hello."


def test_role_name_of_another_role_is_taken_off_for_that_role(clock):
    model = FakeStreamModel(clock, reply("Data Analyst: Two problems."))
    session = ChatSession("data_analyst", model=model, clock=clock)

    assert shown(list(session.send("Check my data"))) == "Two problems."


def test_reply_without_the_role_name_is_passed_on_unchanged(clock):
    model = FakeStreamModel(clock, reply("Coord", "inates are", " fine."))
    session = ChatSession(model=model, clock=clock)

    events = list(session.send("Hello"))

    assert shown(events) == "Coordinates are fine."
    assert events[-1].text == "Coordinates are fine."


def test_reply_shorter_than_the_role_name_is_still_passed_on(clock):
    model = FakeStreamModel(clock, reply("Co"))
    session = ChatSession(model=model, clock=clock)

    events = list(session.send("Hello"))

    assert shown(events) == "Co"
    assert events[-1].text == "Co"


def test_role_name_later_in_the_reply_is_kept(clock):
    model = FakeStreamModel(clock, reply("Ask the Coordinator: it plans the work."))
    session = ChatSession(model=model, clock=clock)

    assert shown(list(session.send("Hello"))) == "Ask the Coordinator: it plans the work."


def test_remembered_reply_keeps_the_role_name_the_model_wrote(clock):
    model = FakeStreamModel(clock, reply("Coordinator: Hello", " World."))
    session = ChatSession(model=model, clock=clock)

    list(session.send("Hello"))

    assert session.history[-1] == {"role": "assistant", "content": "Coordinator: Hello World."}
