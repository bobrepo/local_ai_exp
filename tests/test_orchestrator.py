from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from orchestrator.dependency_resolver import DependencyCycleError, topological_sort
from state import OrchestratorState, load_state, save_state
from utils.parser import parse_review_result


class OrchestratorUnitTests(unittest.TestCase):
    def test_dependency_order_uses_dependencies_before_priority(self) -> None:
        functions = [
            {"id": "b", "name": "b", "dependencies": ["a"], "priority": 0},
            {"id": "a", "name": "a", "dependencies": [], "priority": 10},
        ]
        self.assertEqual([item["id"] for item in topological_sort(functions)], ["a", "b"])

    def test_dependency_cycle_names_cycle(self) -> None:
        functions = [
            {"id": "a", "name": "a", "dependencies": ["b"], "priority": 0},
            {"id": "b", "name": "b", "dependencies": ["a"], "priority": 0},
        ]
        with self.assertRaisesRegex(DependencyCycleError, "a|b"):
            topological_sort(functions)

    def test_state_round_trip(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            workspace = Path(tmp)
            state = OrchestratorState(
                user_prompt="build",
                project_directory=workspace,
                completed_functions=["func_0001"],
            )
            save_state(workspace, state)
            loaded = load_state(workspace)
            self.assertIsNotNone(loaded)
            self.assertEqual(loaded.completed_functions, ["func_0001"])

    def test_review_parser_pass(self) -> None:
        self.assertEqual(parse_review_result("PASS\n"), (True, ""))

    def test_review_parser_retry(self) -> None:
        passed, report = parse_review_result("Review\nFunction: x")
        self.assertFalse(passed)
        self.assertIn("Function: x", report)

    def test_config_rejects_placeholder_with_field_name(self) -> None:
        try:
            from config import load_config
        except ModuleNotFoundError as exc:
            if exc.name == "yaml":
                self.skipTest("PyYAML is not installed in this Python environment")
            raise

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "config.yaml"
            path.write_text(
                """
prompt: "{user.enter.prompt}"
project_directory: "C:/rpo"
models:
  enhancer_path: "m.gguf"
  planner_path: "m.gguf"
  spec_writer_path: "m.gguf"
  coder_path: "m.gguf"
  reviewer_path: "m.gguf"
llama:
  server_path: "llama-server.exe"
  cli_path: "llama-cli.exe"
mcp:
  enabled: false
runtime:
  python_executable: "python"
""",
                encoding="utf-8",
            )
            with self.assertRaisesRegex(ValueError, "prompt"):
                load_config(path)


if __name__ == "__main__":
    unittest.main()
