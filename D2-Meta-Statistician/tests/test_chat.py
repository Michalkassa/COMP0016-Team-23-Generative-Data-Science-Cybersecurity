"""Tests for chat.py, the terminal chat. They use a fake model, fake input and a text buffer
for the screen, so Ollama and a real terminal are not needed.

The screen is not a terminal here, so the "is thinking" indicator is printed once as plain
text; in a real terminal it counts the seconds and is wiped when the first word arrives.
"""

import io

import chat
import pytest
from runner import ChatEvent, OllamaModel
from session import ChatSession
from test_session import FakeClock, FakeStreamModel, reply


class Reader:
    """Stand-in for input(): returns the lines in turn, raises any exception in the list,
    and raises EOFError (Ctrl-D) when it runs out."""

    def __init__(self, *lines):
        self.lines = list(lines)

    def __call__(self, prompt: str = "") -> str:
        if not self.lines:
            raise EOFError
        item = self.lines.pop(0)
        if isinstance(item, BaseException):
            raise item
        return item


def chat_with(*replies, lines=(), role="coordinator"):
    """Run the terminal chat on scripted replies and input lines; return (exit code, screen,
    model, session)."""
    clock = FakeClock()
    model = FakeStreamModel(clock, *replies)
    session = ChatSession(role, model=model, clock=clock)
    screen = io.StringIO()
    code = chat.run_terminal(session, read=Reader(*lines), out=screen)
    return code, screen.getvalue(), model, session


def test_reply_is_printed_after_the_role_name():
    code, screen, _, _ = chat_with(reply("Hello", " there"), lines=["Hi", "/exit"])

    assert code == 0
    assert "Coordinator: Hello there" in screen


def test_thinking_indicator_comes_before_the_reply():
    _, screen, _, _ = chat_with(reply("Hello", thinking="Hm."), lines=["Hi", "/exit"])

    assert "Coordinator is thinking" in screen
    assert screen.index("Coordinator is thinking") < screen.index("Coordinator: Hello")


def test_thinking_text_itself_is_not_printed():
    _, screen, _, _ = chat_with(reply("Hello", thinking="secret reasoning"), lines=["Hi"])

    assert "secret reasoning" not in screen


def test_time_and_tokens_are_shown_after_each_reply():
    # first word after 0.5 s, done after 1.0 s, 4 reply tokens
    _, screen, _, _ = chat_with(reply("Hello", tokens=(18, 4)), lines=["Hi"])

    after = screen[screen.index("Coordinator: Hello") :]
    assert "1.0 s" in after
    assert "4 tokens" in after


def test_conversation_is_kept_across_lines():
    _, screen, model, _ = chat_with(reply("Hi World."), reply("Yes."), lines=["I'm World.", "And?"])

    assert "Coordinator: Hi World." in screen
    assert "Coordinator: Yes." in screen
    assert model.calls[1][1:3] == [
        {"role": "user", "content": "I'm World."},
        {"role": "assistant", "content": "Hi World."},
    ]


@pytest.mark.parametrize("command", ["/exit", "/quit", " /exit "])
def test_exit_command_leaves_without_calling_the_model(command):
    code, _, model, _ = chat_with(reply("Hi"), lines=[command, "never read"])

    assert code == 0
    assert model.calls == []


def test_ctrl_d_leaves_the_chat():
    code, _, model, _ = chat_with(lines=[EOFError()])

    assert code == 0
    assert model.calls == []


def test_ctrl_c_at_the_prompt_leaves_the_chat():
    code, _, _, _ = chat_with(lines=[KeyboardInterrupt()])

    assert code == 0


def test_blank_lines_are_ignored():
    _, _, model, _ = chat_with(reply("Hi"), lines=["", "   ", "Hello", "/exit"])

    assert len(model.calls) == 1


def test_model_error_is_printed_and_the_chat_goes_on():
    down = [RuntimeError("Could not reach Ollama at http://localhost:11434")]
    code, screen, model, _ = chat_with(down, reply("Back."), lines=["Hi", "Hi again"])

    assert code == 0
    assert "Error: Could not reach Ollama at http://localhost:11434" in screen
    assert "Coordinator: Back." in screen
    assert len(model.calls) == 2


def test_ctrl_c_during_a_reply_stops_it_and_the_chat_goes_on():
    stopped = [(100.5, ChatEvent("text", "Hel")), KeyboardInterrupt()]
    code, screen, model, session = chat_with(stopped, reply("Hi."), lines=["Hello", "Again"])

    assert code == 0
    assert "(stopped)" in screen
    assert "Coordinator: Hi." in screen
    assert session.history == (
        {"role": "user", "content": "Again"},
        {"role": "assistant", "content": "Hi."},
    )


def test_main_chats_with_the_coordinator_by_default(monkeypatch, capsys):
    clock = FakeClock()
    model = FakeStreamModel(clock, reply("Hello."))
    monkeypatch.setattr("builtins.input", Reader("Hi", "/exit"))

    code = chat.main([], model=model)

    assert code == 0
    assert "Coordinator: Hello." in capsys.readouterr().out


def test_main_chats_with_the_role_given(monkeypatch, capsys):
    clock = FakeClock()
    model = FakeStreamModel(clock, reply("Checking."))
    monkeypatch.setattr("builtins.input", Reader("Hi", "/exit"))

    chat.main(["data_analyst"], model=model)

    assert "Data Analyst: Checking." in capsys.readouterr().out


def test_main_with_an_unknown_role_prints_an_error(capsys):
    code = chat.main(["no_such_role"], model=FakeStreamModel(FakeClock()))

    assert code == 1
    assert "no_such_role" in capsys.readouterr().err


def test_main_with_too_many_arguments_prints_usage(capsys):
    code = chat.main(["coordinator", "extra"], model=FakeStreamModel(FakeClock()))

    assert code == 2
    assert "Usage" in capsys.readouterr().err


def test_chat_turns_thinking_off_unless_asked(monkeypatch):
    """On a small local model, thinking can take minutes before the first word."""
    monkeypatch.delenv("OLLAMA_THINK", raising=False)

    assert chat.make_model().think is False


def test_chat_thinking_can_be_turned_on(monkeypatch):
    monkeypatch.setenv("OLLAMA_THINK", "1")

    model = chat.make_model()

    assert isinstance(model, OllamaModel)
    assert model.think is True


def test_role_name_is_shown_once_when_the_model_writes_it_too():
    _, screen, _, _ = chat_with(reply("Coordinator: Hello", " World."), lines=["Hi"])

    assert "Coordinator: Hello World." in screen
    assert "Coordinator: Coordinator:" not in screen


def test_ollama_failure_partway_is_shown_as_an_error_and_the_chat_goes_on():
    half = [(100.5, ChatEvent("text", "Hel")), RuntimeError("Lost the connection to Ollama")]
    code, screen, _, _ = chat_with(half, reply("Back."), lines=["Hi", "Hi again"])

    assert code == 0
    assert "Coordinator: Hel\nError: Lost the connection to Ollama" in screen
    assert "Coordinator: Back." in screen
