"""Tests for runner.py. They use FakeModel, so Ollama is not needed."""

import pytest
from runner import AGENTS_DIR, run


class FakeModel:
    """Stand-in for OllamaModel: records the messages and returns fixed text."""

    def __init__(self, reply: str = "Coordinator: fake reply."):
        self.reply = reply
        self.calls: list[list[dict[str, str]]] = []

    def chat(self, messages: list[dict[str, str]]) -> str:
        self.calls.append(messages)
        return self.reply


def test_system_message_is_the_role_file():
    model = FakeModel()
    run("coordinator", "Hello", model)

    first = model.calls[0][0]
    expected = (AGENTS_DIR / "coordinator.md").read_text(encoding="utf-8")
    assert first == {"role": "system", "content": expected}


def test_user_message_is_passed_on():
    model = FakeModel()
    run("coordinator", "Is my detector any good?", model)

    assert model.calls[0][1:] == [{"role": "user", "content": "Is my detector any good?"}]


def test_returns_the_model_reply():
    model = FakeModel(reply="Coordinator: hello.")

    assert run("coordinator", "Hello", model) == "Coordinator: hello."


def test_unknown_role_raises():
    model = FakeModel()

    with pytest.raises(FileNotFoundError, match="no_such_role"):
        run("no_such_role", "Hello", model)
    assert model.calls == []
