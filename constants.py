"""Shared constants for the AI Orchestrator."""

from __future__ import annotations

import re
from enum import StrEnum

PLACEHOLDER_PATTERN = re.compile(r"^\{user\.enter\.[^}]+\}$")

AGENT_ENHANCER = "enhancer"
AGENT_PLANNER = "planner"
AGENT_SPEC_WRITER = "spec_writer"
AGENT_CODER = "coder"
AGENT_REVIEWER = "reviewer"

AGENT_ORDER = (
    AGENT_ENHANCER,
    AGENT_PLANNER,
    AGENT_SPEC_WRITER,
    AGENT_CODER,
    AGENT_REVIEWER,
)


class FunctionStatus(StrEnum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"


class EventType(StrEnum):
    MODEL_LOADED = "model_loaded"
    MODEL_UNLOADED = "model_unloaded"
    GENERATION_STARTED = "generation_started"
    GENERATION_FINISHED = "generation_finished"
    REVIEW_PASSED = "review_passed"
    REVIEW_FAILED = "review_failed"
    RETRY_STARTED = "retry_started"
    RETRY_FINISHED = "retry_finished"
    MCP_CALL = "mcp_call"
    ERROR = "error"
    INFO = "info"


STATE_FILENAME = "state.json"
FUNCTION_QUEUE_FILENAME = "function_queue.json"
PROJECT_MD = "project.md"
ARCHITECTURE_MD = "architecture.md"
VARIABLES_MD = "variables.md"
INTERFACES_MD = "interfaces.md"

DIR_SPECS = "specs"
DIR_CODE = "code"
DIR_REVIEWS = "reviews"
DIR_TEMP = "temp"
DIR_LOGS = "logs"
DIR_TESTS = "tests"

REVIEW_PASS = "PASS"
