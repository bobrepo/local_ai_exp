"""Reviewer agent."""

from __future__ import annotations

import subprocess

from config import RuntimeConfig
from constants import AGENT_REVIEWER, DIR_TEMP, DIR_TESTS
from orchestrator.file_manager import FileManager
from utils.parser import parse_review_result

from .base import AgentBase


class ReviewerAgent(AgentBase):
    def __init__(
        self,
        *args,
        file_manager: FileManager,
        runtime_config: RuntimeConfig,
        **kwargs,
    ) -> None:
        super().__init__(AGENT_REVIEWER, *args, **kwargs)
        self.file_manager = file_manager
        self.runtime_config = runtime_config

    def run(
        self,
        function: dict,
        spec: str,
        code: str,
        attempt: int,
        max_attempts: int,
    ) -> tuple[bool, str]:
        test_report = self._run_generated_test(function["name"])
        prompt = (
            f"Function: {function['name']}\n"
            f"Attempt: {attempt}/{max_attempts}\n\n"
            f"Specification:\n{spec}\n\n"
            f"Code:\n{code}\n"
        )
        if test_report:
            prompt += f"\nGenerated test result:\n{test_report}\n"
        passed, report = parse_review_result(self.generate(prompt))
        if not passed:
            self.file_manager.write_text(f"{DIR_TEMP}/{function['name']}_retry.md", report)
        return passed, report

    def _run_generated_test(self, function_name: str) -> str:
        if not self.runtime_config.run_generated_tests:
            return ""
        test_path = self.file_manager.workspace_root / DIR_TESTS / f"{function_name}_test.py"
        if not test_path.is_file():
            return ""
        result = subprocess.run(
            [self.runtime_config.python_executable, str(test_path)],
            cwd=self.file_manager.workspace_root,
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )
        if result.returncode == 0:
            return "PASS"
        return f"FAIL\nstdout:\n{result.stdout}\nstderr:\n{result.stderr}"
