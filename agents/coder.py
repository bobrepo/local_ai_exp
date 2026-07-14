"""Coder agent."""

from __future__ import annotations

from constants import AGENT_CODER, DIR_CODE
from orchestrator.file_manager import FileManager
from utils.parser import extract_python_code

from .base import AgentBase


class CoderAgent(AgentBase):
    def __init__(self, *args, file_manager: FileManager, **kwargs) -> None:
        super().__init__(AGENT_CODER, *args, **kwargs)
        self.file_manager = file_manager

    def run(
        self,
        function: dict,
        spec: str,
        context: str,
        retry_report: str = "",
    ) -> str:
        prompt = (
            f"Function object:\n{function}\n\n"
            f"Specification:\n{spec}\n\n"
            f"Relevant project context:\n{context}\n"
        )
        if retry_report:
            prompt += f"\nMost recent retry report:\n{retry_report}\n"
        code = extract_python_code(self.generate(prompt))
        self.file_manager.write_text(f"{DIR_CODE}/{function['name']}.py", code)
        return code
