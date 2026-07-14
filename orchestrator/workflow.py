"""Pipeline sequencing."""

from __future__ import annotations

from agents.enhancer import EnhancerAgent
from agents.planner import PlannerAgent
from agents.spec_writer import SpecWriterAgent
from constants import ARCHITECTURE_MD, INTERFACES_MD, VARIABLES_MD, FunctionStatus
from orchestrator.dependency_resolver import topological_sort
from orchestrator.file_manager import FileManager
from orchestrator.retry_manager import RetryManager
from orchestrator.task_manager import TaskManager
from state import OrchestratorState
from utils.markdown import extract_by_keywords


class Workflow:
    def __init__(
        self,
        enhancer: EnhancerAgent,
        planner: PlannerAgent,
        spec_writer: SpecWriterAgent,
        retry_manager: RetryManager,
        task_manager: TaskManager,
        file_manager: FileManager,
        state: OrchestratorState,
    ) -> None:
        self.enhancer = enhancer
        self.planner = planner
        self.spec_writer = spec_writer
        self.retry_manager = retry_manager
        self.task_manager = task_manager
        self.file_manager = file_manager
        self.state = state

    def run(self, resume: bool = False) -> None:
        if not resume or not self.state.enhanced_prompt:
            self.state.enhanced_prompt = self.enhancer.run(self.state.user_prompt)
            self.task_manager.checkpoint()

        if not resume or not self.state.queue:
            queue = self.planner.run(self.state.enhanced_prompt)
            self.state.queue = [item.model_dump(mode="json") for item in queue.functions]
            self.task_manager.checkpoint()

        for function in topological_sort(self.state.queue):
            if self._should_skip(function):
                continue
            spec = self.spec_writer.run(function)
            context = self._context_for(function)
            self.retry_manager.run_function(function, spec, context)

    def _should_skip(self, function: dict) -> bool:
        return (
            function.get("status") == FunctionStatus.COMPLETED.value
            or function["id"] in self.state.completed_functions
        )

    def _context_for(self, function: dict) -> str:
        keywords = [function["id"], function["name"], *function.get("dependencies", [])]
        parts = []
        for filename in (ARCHITECTURE_MD, VARIABLES_MD, INTERFACES_MD):
            text = self.file_manager.read_text(filename)
            selected = extract_by_keywords(text, keywords) or text[:4000]
            parts.append(f"# {filename}\n{selected}".strip())
        return "\n\n".join(parts)
