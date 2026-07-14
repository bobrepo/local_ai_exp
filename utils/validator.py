"""Pydantic validators for agent outputs."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field, field_validator

from constants import FunctionStatus


class FunctionEntry(BaseModel):
    id: str
    name: str
    description: str
    dependencies: list[str] = Field(default_factory=list)
    priority: int = 0
    status: FunctionStatus = FunctionStatus.PENDING
    attempts: int = 0


class FunctionQueue(BaseModel):
    functions: list[FunctionEntry]

    @field_validator("functions")
    @classmethod
    def non_empty(cls, value: list[FunctionEntry]) -> list[FunctionEntry]:
        if not value:
            raise ValueError("function_queue must contain at least one function")
        return value


def validate_function_queue(data: dict[str, Any]) -> FunctionQueue:
    return FunctionQueue.model_validate(data)
