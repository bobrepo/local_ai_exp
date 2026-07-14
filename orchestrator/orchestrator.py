"""Top-level orchestrator assembly."""

from __future__ import annotations

from pathlib import Path

from agents.coder import CoderAgent
from agents.enhancer import EnhancerAgent
from agents.planner import PlannerAgent
from agents.reviewer import ReviewerAgent
from agents.spec_writer import SpecWriterAgent
from config import OrchestratorConfig
from constants import DIR_LOGS, PROJECT_MD
from logger import OrchestratorLogger
from orchestrator.file_manager import FileManager
from orchestrator.model_manager import ModelManager
from orchestrator.retry_manager import RetryManager
from orchestrator.task_manager import TaskManager
from orchestrator.workflow import Workflow
from state import OrchestratorState, load_state, save_state, sync_queue_from_file


class LocalAIOrchestrator:
    def __init__(self, config: OrchestratorConfig) -> None:
        self.config = config
        self.workspace = config.workspace_root
        self.logger = OrchestratorLogger(self.workspace / DIR_LOGS)
        self.file_manager = FileManager(self.workspace, config.mcp, self.logger)
        self.model_manager = ModelManager(config.llama, config.models, self.logger)

    def run(self, resume: bool = False, assume_yes: bool = False) -> OrchestratorState:
        self._prepare_workspace(resume, assume_yes)
        state = self._load_or_create_state(resume)
        task_manager = TaskManager(self.file_manager, state)

        enhancer = EnhancerAgent(self.model_manager, self.config.models)
        planner = PlannerAgent(self.model_manager, self.config.models, file_manager=self.file_manager)
        spec_writer = SpecWriterAgent(self.model_manager, self.config.models, file_manager=self.file_manager)
        coder = CoderAgent(self.model_manager, self.config.models, file_manager=self.file_manager)
        reviewer = ReviewerAgent(
            self.model_manager,
            self.config.models,
            file_manager=self.file_manager,
            runtime_config=self.config.runtime,
        )
        retry_manager = RetryManager(
            coder,
            reviewer,
            task_manager,
            state,
            self.logger,
            self.config.runtime.max_retry_attempts,
        )
        workflow = Workflow(
            enhancer,
            planner,
            spec_writer,
            retry_manager,
            task_manager,
            self.file_manager,
            state,
        )

        try:
            self.model_manager.verify_cli()
            workflow.run(resume=resume)
            self._append_summary(state)
            save_state(self.workspace, state)
            return state
        finally:
            self.model_manager.shutdown()

    def _prepare_workspace(self, resume: bool, assume_yes: bool) -> None:
        self.file_manager.ensure_workspace()
        if resume or not self.file_manager.workspace_has_artifacts():
            return
        if assume_yes:
            return
        answer = input(
            f"Workspace {self.workspace} already contains artifacts. Continue and overwrite? [y/N] "
        ).strip().lower()
        if answer not in {"y", "yes"}:
            raise RuntimeError("Run cancelled by user.")

    def _load_or_create_state(self, resume: bool) -> OrchestratorState:
        if resume:
            existing = load_state(self.workspace)
            if existing is not None:
                sync_queue_from_file(self.workspace, existing)
                return existing
        state = OrchestratorState(
            user_prompt=self.config.prompt,
            project_directory=self.workspace,
        )
        save_state(self.workspace, state)
        return state

    def _append_summary(self, state: OrchestratorState) -> None:
        total = len(state.queue)
        completed = len(state.completed_functions)
        failed = len(state.failed_functions)
        failed_names = [
            item["name"] for item in state.queue if item["id"] in state.failed_functions
        ]
        summary = (
            "\n\n## Final Summary\n"
            f"- Total functions: {total}\n"
            f"- Completed functions: {completed}\n"
            f"- Failed functions: {failed}\n"
        )
        if failed_names:
            summary += f"- Failed function names: {', '.join(failed_names)}\n"
        existing = self.file_manager.read_text(PROJECT_MD)
        self.file_manager.write_text(PROJECT_MD, existing.rstrip() + summary)
