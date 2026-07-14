"""Structured JSON Lines logging with console summary."""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from constants import EventType


class OrchestratorLogger:
    def __init__(self, log_dir: Path) -> None:
        self.log_dir = log_dir
        self.log_dir.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        self.log_file = self.log_dir / f"run_{timestamp}.jsonl"

    def _write(self, event_type: EventType | str, message: str, **extra: Any) -> None:
        record = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "event_type": str(event_type),
            "message": message,
            **extra,
        }
        with open(self.log_file, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(record, default=str) + "\n")
        print(f"[{record['event_type']}] {message}", file=sys.stderr)

    def info(self, message: str, **extra: Any) -> None:
        self._write(EventType.INFO, message, **extra)

    def model_loaded(self, model_path: str, pid: int) -> None:
        self._write(EventType.MODEL_LOADED, f"Loaded model: {model_path}", model_path=model_path, pid=pid)

    def model_unloaded(self, model_path: str) -> None:
        self._write(EventType.MODEL_UNLOADED, f"Unloaded model: {model_path}", model_path=model_path)

    def generation_started(self, agent: str) -> None:
        self._write(EventType.GENERATION_STARTED, f"Generation started for {agent}", agent=agent)

    def generation_finished(self, agent: str) -> None:
        self._write(EventType.GENERATION_FINISHED, f"Generation finished for {agent}", agent=agent)

    def review_passed(self, function_name: str) -> None:
        self._write(EventType.REVIEW_PASSED, f"Review passed: {function_name}", function_name=function_name)

    def review_failed(self, function_name: str, attempt: int) -> None:
        self._write(
            EventType.REVIEW_FAILED,
            f"Review failed: {function_name} (attempt {attempt})",
            function_name=function_name,
            attempt=attempt,
        )

    def retry_started(self, function_name: str, attempt: int) -> None:
        self._write(
            EventType.RETRY_STARTED,
            f"Retry started: {function_name} attempt {attempt}",
            function_name=function_name,
            attempt=attempt,
        )

    def retry_finished(self, function_name: str, attempt: int, passed: bool) -> None:
        self._write(
            EventType.RETRY_FINISHED,
            f"Retry finished: {function_name} attempt {attempt} passed={passed}",
            function_name=function_name,
            attempt=attempt,
            passed=passed,
        )

    def mcp_call(self, tool: str, path: str) -> None:
        self._write(EventType.MCP_CALL, f"MCP tool {tool} on {path}", tool=tool, path=path)

    def error(self, message: str, exception_type: str | None = None, **extra: Any) -> None:
        self._write(EventType.ERROR, message, exception_type=exception_type, **extra)
