"""Shared helpers for agent wrappers."""

from __future__ import annotations

from config import ModelsConfig
from orchestrator.model_manager import ModelManager
from orchestrator.prompt_loader import load_system_prompt


def build_messages(system_prompt: str, user_content: str) -> list[dict[str, str]]:
    return [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_content},
    ]


class AgentBase:
    def __init__(self, name: str, model_manager: ModelManager, models: ModelsConfig) -> None:
        self.name = name
        self.model_manager = model_manager
        self.models = models
        self.system_prompt = load_system_prompt(name)

    def generate(self, user_content: str) -> str:
        return self.model_manager.generate(
            self.name,
            build_messages(self.system_prompt, user_content),
            self.models.path_for_agent(self.name),
        )
