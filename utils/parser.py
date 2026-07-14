"""Parse agent LLM outputs."""

from __future__ import annotations

import json
import re
from typing import Any

from constants import REVIEW_PASS


def extract_json_block(text: str) -> Any:
    """Extract the first JSON object or array from LLM output."""
    fenced = re.search(r"```(?:json)?\s*([\s\S]*?)```", text, re.IGNORECASE)
    if fenced:
        return json.loads(fenced.group(1).strip())

    for opener, closer in (("{", "}"), ("[", "]")):
        start = text.find(opener)
        if start == -1:
            continue
        depth = 0
        for idx in range(start, len(text)):
            char = text[idx]
            if char == opener:
                depth += 1
            elif char == closer:
                depth -= 1
                if depth == 0:
                    return json.loads(text[start : idx + 1])
    raise ValueError("No JSON block found in model output")


def parse_enhanced_prompt(text: str) -> str:
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```[\w]*\n?", "", cleaned)
        cleaned = re.sub(r"\n?```$", "", cleaned)
    return cleaned.strip()


def parse_review_result(text: str) -> tuple[bool, str]:
    stripped = text.strip()
    first_line = stripped.splitlines()[0].strip().upper() if stripped else ""
    if first_line == REVIEW_PASS or stripped.upper() == REVIEW_PASS:
        return True, ""
    return False, stripped


def extract_python_code(text: str) -> str:
    fenced = re.search(r"```(?:python)?\s*([\s\S]*?)```", text, re.IGNORECASE)
    if fenced:
        return fenced.group(1).strip()
    return text.strip()
