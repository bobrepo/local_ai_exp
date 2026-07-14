"""Per-function coder/reviewer retry loop."""

from __future__ import annotations

from agents.coder import CoderAgent
from agents.reviewer import ReviewerAgent
from constants import DIR_TEMP, FunctionStatus
from logger import OrchestratorLogger
from orchestrator.task_manager import TaskManager
from state import OrchestratorState


class RetryManager:
    def __init__(
        self,
        coder: CoderAgent,
        reviewer: ReviewerAgent,
        task_manager: TaskManager,
        state: OrchestratorState,
        logger: OrchestratorLogger,
        max_attempts: int,
    ) -> None:
        self.coder = coder
        self.reviewer = reviewer
        self.task_manager = task_manager
        self.state = state
        self.logger = logger
        self.max_attempts = max_attempts

    def run_function(self, function: dict, spec: str, context: str) -> bool:
        function_id = function["id"]
        function_name = function["name"]
        self.state.current_function_id = function_id

        for attempt in range(1, self.max_attempts + 1):
            self.state.attempt = attempt
            self.task_manager.set_status(function_id, FunctionStatus.IN_PROGRESS, attempt)
            self.task_manager.checkpoint()
            self.logger.retry_started(function_name, attempt)

            retry_report = self.coder.file_manager.read_text(
                f"{DIR_TEMP}/{function_name}_retry.md",
                default="",
            )
            code = self.coder.run(function, spec, context, retry_report)
            passed, _report = self.reviewer.run(
                function,
                spec,
                code,
                attempt,
                self.max_attempts,
            )
            self.logger.retry_finished(function_name, attempt, passed)
            if passed:
                self.logger.review_passed(function_name)
                self.task_manager.mark_completed(function_id, attempt)
                return True

            self.logger.review_failed(function_name, attempt)

        self.task_manager.mark_failed(function_id, self.max_attempts)
        return False
