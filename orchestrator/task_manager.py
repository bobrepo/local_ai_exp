"""Function queue status updates."""

from __future__ import annotations

from constants import FUNCTION_QUEUE_FILENAME, FunctionStatus
from orchestrator.file_manager import FileManager
from state import OrchestratorState, save_state


class TaskManager:
    def __init__(self, file_manager: FileManager, state: OrchestratorState) -> None:
        self.file_manager = file_manager
        self.state = state

    def set_status(self, function_id: str, status: FunctionStatus, attempts: int | None = None) -> None:
        for item in self.state.queue:
            if item["id"] == function_id:
                item["status"] = status.value
                if attempts is not None:
                    item["attempts"] = attempts
                break
        else:
            raise KeyError(f"Function not found in queue: {function_id}")
        self.file_manager.write_json(FUNCTION_QUEUE_FILENAME, {"functions": self.state.queue})

    def mark_completed(self, function_id: str, attempts: int) -> None:
        self.set_status(function_id, FunctionStatus.COMPLETED, attempts)
        if function_id not in self.state.completed_functions:
            self.state.completed_functions.append(function_id)
        if function_id in self.state.failed_functions:
            self.state.failed_functions.remove(function_id)
        self.state.review_passed = True
        self.checkpoint()

    def mark_failed(self, function_id: str, attempts: int) -> None:
        self.set_status(function_id, FunctionStatus.FAILED, attempts)
        if function_id not in self.state.failed_functions:
            self.state.failed_functions.append(function_id)
        self.state.review_passed = False
        self.checkpoint()

    def checkpoint(self) -> None:
        save_state(self.file_manager.workspace_root, self.state)
