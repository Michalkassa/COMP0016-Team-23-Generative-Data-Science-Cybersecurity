"""How agenteval talks to the Meta-Statistician (agenteval design 5).

Each message goes to one AMS role, with that role's system prompt from `runner.py` and the
conversation so far: `runner.run` sends a single message, so the adapter keeps the history
itself. Every run starts a new conversation, so nothing carries over between runs.

The agents have no tools yet, so they only see what is said to them. The first message
names the input files in the run's folder.
"""

from pathlib import Path

from agenteval.adapters.base import BaseAdapter
from agenteval.core.types import Step
from runner import ChatModel, OllamaModel, system_prompt

DEFAULT_ROLE = "coordinator"


class AmsAdapter(BaseAdapter):
    def make_model(self, config: dict) -> ChatModel:
        """The model the agents use: Ollama, with `model` and `url` from the config if set."""
        return OllamaModel(model=config.get("model"), url=config.get("url"))

    def connect(self, env, config):
        self.model = self.make_model(config)
        self.role = config.get("role", DEFAULT_ROLE)
        self.history: list[dict[str, str]] = []
        folder = Path(env.workdir)
        self.files = sorted(
            path.relative_to(folder).as_posix() for path in folder.rglob("*") if path.is_file()
        )

    def respond(self, message):
        if not self.history and self.files:
            message += "\n\nFiles in your working folder: " + ", ".join(self.files)
        asked = [*self.history, {"role": "user", "content": message}]
        try:
            reply = self.model.chat(
                [{"role": "system", "content": system_prompt(self.role)}, *asked]
            )
        except RuntimeError as exc:  # Ollama could not be reached
            yield Step("error", "agent", text=str(exc))
            return
        self.history = [*asked, {"role": "assistant", "content": reply}]
        yield Step("message", "agent", text=reply)

    def disconnect(self):
        """Forget the conversation. Ollama keeps nothing between calls."""
        self.history = []
