"""Orchestrator state management and checkpointing."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from constants import FUNCTION_QUEUE_FILENAME, STATE_FILENAME
from utils.json_utils import load_json, save_json


@dataclass
class OrchestratorState:
    user_prompt: str
    enhanced_prompt: str = ""
    project_directory: Path = field(default_factory=Path)
    current_function_id: str | None = None
    attempt: int = 0
    review_passed: bool = False
    loaded_model: str | None = None
    completed_functions: list[str] = field(default_factory=list)
    failed_functions: list[str] = field(default_factory=list)
    queue: list[dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["project_directory"] = str(self.project_directory)
        return data

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> OrchestratorState:
        return cls(
            user_prompt=data["user_prompt"],
            enhanced_prompt=data.get("enhanced_prompt", ""),
            project_directory=Path(data.get("project_directory", ".")),
            current_function_id=data.get("current_function_id"),
            attempt=data.get("attempt", 0),
            review_passed=data.get("review_passed", False),
            loaded_model=data.get("loaded_model"),
            completed_functions=list(data.get("completed_functions", [])),
            failed_functions=list(data.get("failed_functions", [])),
            queue=list(data.get("queue", [])),
        )


def state_path(workspace: Path) -> Path:
    return workspace / STATE_FILENAME


def queue_path(workspace: Path) -> Path:
    return workspace / FUNCTION_QUEUE_FILENAME


def save_state(workspace: Path, state: OrchestratorState) -> None:
    save_json(state_path(workspace), state.to_dict())


def load_state(workspace: Path) -> OrchestratorState | None:
    path = state_path(workspace)
    if not path.is_file():
        return None
    return OrchestratorState.from_dict(load_json(path))


def sync_queue_from_file(workspace: Path, state: OrchestratorState) -> None:
    path = queue_path(workspace)
    if path.is_file():
        data = load_json(path)
        state.queue = data.get("functions", [])
