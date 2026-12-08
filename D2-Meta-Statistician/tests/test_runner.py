"""Tests for runner.py. They use FakeModel, so Ollama is not needed."""

import pytest
from runner import (
    AGENTS_DIR,
    DEFAULT_NUM_CTX,
    OllamaModel,
    load_context,
    load_role,
    run,
    split_frontmatter,
)


class FakeModel:
    """Stand-in for OllamaModel: records the messages and returns fixed text."""

    def __init__(self, reply: str = "Coordinator: fake reply."):
        self.reply = reply
        self.calls: list[list[dict[str, str]]] = []

    def chat(self, messages: list[dict[str, str]]) -> str:
        self.calls.append(messages)
        return self.reply


def test_system_message_is_role_body_then_context():
    model = FakeModel()
    run("coordinator", "Hello", model)

    first = model.calls[0][0]
    expected = load_role("coordinator").instructions.strip() + "\n\n" + load_context() + "\n"
    assert first == {"role": "system", "content": expected}


def test_frontmatter_is_not_sent_to_the_model():
    model = FakeModel()
    run("coordinator", "Hello", model)

    system = model.calls[0][0]["content"]
    raw = (AGENTS_DIR / "coordinator.md").read_text(encoding="utf-8")
    assert raw.startswith("---")
    assert not system.startswith("---")
    frontmatter = raw.split("---")[1].strip()
    assert frontmatter not in system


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


def test_split_frontmatter_parses_yaml_and_body():
    meta, body = split_frontmatter("---\nname: x  # a comment\nskills: [a, b]\n---\n\n# X\n")

    assert meta == {"name": "x", "skills": ["a", "b"]}
    assert body == "# X\n"


def test_text_without_frontmatter_is_all_body():
    assert split_frontmatter("# Just a body\n") == ({}, "# Just a body\n")


def test_unclosed_frontmatter_raises():
    with pytest.raises(ValueError, match="never closed"):
        split_frontmatter("---\nname: x\n# X\n")


def test_frontmatter_must_be_a_mapping():
    with pytest.raises(ValueError, match="mapping"):
        split_frontmatter("---\n- a\n- b\n---\nbody\n")


def test_ollama_payload_sets_a_large_context_window(monkeypatch):
    monkeypatch.delenv("OLLAMA_NUM_CTX", raising=False)
    monkeypatch.delenv("OLLAMA_THINK", raising=False)
    body = OllamaModel(model="m").payload([{"role": "user", "content": "hi"}])

    assert body["options"] == {"num_ctx": DEFAULT_NUM_CTX}
    assert "think" not in body
    assert body["stream"] is False


@pytest.mark.parametrize(("value", "expected"), [("0", False), ("1", True), ("off", False)])
def test_ollama_think_from_environment(monkeypatch, value, expected):
    monkeypatch.setenv("OLLAMA_THINK", value)

    assert OllamaModel(model="m").payload([])["think"] is expected


def test_ollama_num_ctx_from_environment(monkeypatch):
    monkeypatch.setenv("OLLAMA_NUM_CTX", "8192")

    assert OllamaModel(model="m").payload([])["options"]["num_ctx"] == 8192


def test_bad_think_value_raises(monkeypatch):
    monkeypatch.setenv("OLLAMA_THINK", "maybe")

    with pytest.raises(ValueError, match="OLLAMA_THINK"):
        OllamaModel(model="m")
