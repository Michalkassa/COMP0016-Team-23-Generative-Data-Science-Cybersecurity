"""Tests for eval/adapter.py, which lets agenteval talk to the AMS. They use FakeModel, so
Ollama is not needed."""

import importlib
from pathlib import Path

import pytest
from agenteval.core.types import Step, Test
from agenteval.environments.tempdir import TempDirEnvironment
from runner import OllamaModel, system_prompt


class FakeModel:
    """Stand-in for OllamaModel: records the messages and returns fixed replies in turn."""

    def __init__(self, *replies: str, failure: Exception | None = None):
        self.replies = list(replies) or ["Coordinator: fake reply."]
        self.failure = failure
        self.calls: list[list[dict[str, str]]] = []

    def chat(self, messages: list[dict[str, str]]) -> str:
        self.calls.append(messages)
        if self.failure is not None:
            raise self.failure
        return self.replies[min(len(self.calls), len(self.replies)) - 1]


def adapter_with(model: FakeModel):
    """An AmsAdapter that talks to `model` instead of Ollama."""
    ams_adapter = importlib.import_module("adapter").AmsAdapter

    class WithFake(ams_adapter):
        def make_model(self, config):
            return model

    return WithFake()


@pytest.fixture
def env(tmp_path: Path):
    """A run's folder holding one task file, as agenteval sets it up."""
    (tmp_path / "tasks" / "gt-01").mkdir(parents=True)
    (tmp_path / "tasks" / "gt-01" / "attacks.csv").write_text("ip,requests\n")
    environment = TempDirEnvironment(tmp_path)
    environment.reset(Test(id="t", message="go", files=[], context={}, checks={}))
    yield environment
    environment.cleanup()


def with_files(env: TempDirEnvironment, *files: str) -> TempDirEnvironment:
    env.reset(Test(id="t", message="go", files=[Path(f) for f in files], context={}, checks={}))
    return env


def test_a_reply_is_a_message_step_from_the_agent(env):
    adapter = adapter_with(FakeModel("Coordinator: hello."))
    adapter.start(env, {})

    assert adapter.send("Hello") == [Step("message", "agent", text="Coordinator: hello.")]


def test_the_model_gets_the_coordinators_prompt_then_the_message(env):
    model = FakeModel()
    adapter = adapter_with(model)
    adapter.start(env, {})
    adapter.send("Is my detector any good?")

    assert model.calls[0] == [
        {"role": "system", "content": system_prompt("coordinator")},
        {"role": "user", "content": "Is my detector any good?"},
    ]


def test_the_role_comes_from_the_agent_files_config(env):
    model = FakeModel()
    adapter = adapter_with(model)
    adapter.start(env, {"role": "reviewer"})
    adapter.send("Check this claim.")

    assert model.calls[0][0] == {"role": "system", "content": system_prompt("reviewer")}


def test_the_conversation_is_kept_from_one_message_to_the_next(env):
    model = FakeModel("Which metric?", "Then recall at 1% false alerts.")
    adapter = adapter_with(model)
    adapter.start(env, {})
    adapter.send("Report accuracy.")
    adapter.send("The data is imbalanced.")

    assert model.calls[1][1:] == [
        {"role": "user", "content": "Report accuracy."},
        {"role": "assistant", "content": "Which metric?"},
        {"role": "user", "content": "The data is imbalanced."},
    ]


def test_a_new_run_starts_a_new_conversation(env):
    model = FakeModel()
    adapter = adapter_with(model)
    adapter.start(env, {})
    adapter.send("First run.")
    adapter.stop()
    adapter.start(env, {})
    adapter.send("Second run.")

    assert model.calls[1][1:] == [{"role": "user", "content": "Second run."}]


def test_the_first_message_names_the_files_in_the_runs_folder(env):
    model = FakeModel()
    adapter = adapter_with(model)
    adapter.start(with_files(env, "tasks/gt-01/attacks.csv"), {})
    adapter.send("Build a detector.")
    adapter.send("Go on.")

    assert model.calls[0][1]["content"] == (
        "Build a detector.\n\nFiles in your working folder: tasks/gt-01/attacks.csv"
    )
    assert model.calls[1][3]["content"] == "Go on."


def test_a_model_that_cannot_be_reached_gives_an_error_step(env):
    failure = RuntimeError("Could not reach Ollama at http://localhost:11434: refused")
    adapter = adapter_with(FakeModel(failure=failure))
    adapter.start(env, {})

    assert adapter.send("Hello") == [
        Step("error", "agent", text="Could not reach Ollama at http://localhost:11434: refused")
    ]


def test_the_real_model_is_ollama_with_the_model_from_the_config():
    adapter = importlib.import_module("adapter").AmsAdapter()
    model = adapter.make_model({"model": "qwen3.5:4b"})

    assert isinstance(model, OllamaModel)
    assert model.model == "qwen3.5:4b"
