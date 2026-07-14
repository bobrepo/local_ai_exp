"""Planner agent."""

from __future__ import annotations

import re

from constants import (
    AGENT_PLANNER,
    ARCHITECTURE_MD,
    FUNCTION_QUEUE_FILENAME,
    INTERFACES_MD,
    PROJECT_MD,
    VARIABLES_MD,
)
from orchestrator.file_manager import FileManager
from utils.parser import extract_json_block
from utils.validator import FunctionQueue, validate_function_queue

from .base import AgentBase


class PlannerAgent(AgentBase):
    def __init__(self, *args, file_manager: FileManager, **kwargs) -> None:
        super().__init__(AGENT_PLANNER, *args, **kwargs)
        self.file_manager = file_manager

    def run(self, enhanced_prompt: str) -> FunctionQueue:
        output = self.generate(enhanced_prompt)
        artifacts = _extract_artifacts(output)
        queue = validate_function_queue(artifacts[FUNCTION_QUEUE_FILENAME])
        for path in (PROJECT_MD, ARCHITECTURE_MD, VARIABLES_MD, INTERFACES_MD):
            self.file_manager.write_text(path, artifacts.get(path, ""))
        self.file_manager.write_json(FUNCTION_QUEUE_FILENAME, queue.model_dump(mode="json"))
        return queue


def _extract_artifacts(text: str) -> dict[str, str | dict]:
    artifacts: dict[str, str | dict] = {}
    pattern = re.compile(r"```([A-Za-z0-9_.-]+)\s*\n([\s\S]*?)```")
    for match in pattern.finditer(text):
        label = match.group(1).strip()
        content = match.group(2).strip()
        if label == FUNCTION_QUEUE_FILENAME:
            artifacts[label] = extract_json_block(content)
        else:
            artifacts[label] = content

    missing = [
        name
        for name in (PROJECT_MD, ARCHITECTURE_MD, VARIABLES_MD, INTERFACES_MD, FUNCTION_QUEUE_FILENAME)
        if name not in artifacts
    ]
    if missing:
        raise ValueError(f"Planner output missing required artifacts: {', '.join(missing)}")
    return artifacts
