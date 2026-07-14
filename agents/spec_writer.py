"""Spec Writer agent."""

from __future__ import annotations

from constants import AGENT_SPEC_WRITER, DIR_SPECS
from orchestrator.file_manager import FileManager

from .base import AgentBase


class SpecWriterAgent(AgentBase):
    def __init__(self, *args, file_manager: FileManager, **kwargs) -> None:
        super().__init__(AGENT_SPEC_WRITER, *args, **kwargs)
        self.file_manager = file_manager

    def run(self, function: dict) -> str:
        content = self.generate(
            "Write a minimal spec for this function object:\n"
            f"{function}"
        ).strip()
        self.file_manager.write_text(f"{DIR_SPECS}/{function['name']}.md", content)
        return content
