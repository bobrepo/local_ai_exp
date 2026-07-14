"""Configuration loading and validation."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, Field, field_validator, model_validator

from constants import PLACEHOLDER_PATTERN


class ModelAgentConfig(BaseModel):
    """Per-agent model path and optional llama overrides."""

    path: str = Field(alias="enhancer_path", default="")
    temperature: float | None = None
    max_tokens: int | None = None

    model_config = {"populate_by_name": True, "extra": "ignore"}


class ModelsConfig(BaseModel):
    enhancer_path: str
    planner_path: str
    spec_writer_path: str
    coder_path: str
    reviewer_path: str
    enhancer_temperature: float | None = None
    planner_temperature: float | None = None
    spec_writer_temperature: float | None = None
    coder_temperature: float | None = None
    reviewer_temperature: float | None = None
    enhancer_max_tokens: int | None = None
    planner_max_tokens: int | None = None
    spec_writer_max_tokens: int | None = None
    coder_max_tokens: int | None = None
    reviewer_max_tokens: int | None = None

    def path_for_agent(self, agent: str) -> str:
        mapping = {
            "enhancer": self.enhancer_path,
            "planner": self.planner_path,
            "spec_writer": self.spec_writer_path,
            "coder": self.coder_path,
            "reviewer": self.reviewer_path,
        }
        return mapping[agent]

    def temperature_for_agent(self, agent: str, default: float) -> float:
        override = getattr(self, f"{agent}_temperature", None)
        return default if override is None else override

    def max_tokens_for_agent(self, agent: str, default: int) -> int:
        override = getattr(self, f"{agent}_max_tokens", None)
        return default if override is None else override


class LlamaConfig(BaseModel):
    server_path: str
    cli_path: str
    context_size: int = 16384
    gpu_layers: int = -1
    threads: int = 4
    temperature: float = 0.6
    max_tokens: int = 16384
    host: str = "127.0.0.1"
    port: int = 8080
    startup_timeout_seconds: int = 120


class McpServerEntry(BaseModel):
    command: str
    args: list[str] = Field(default_factory=list)
    cwd: str | None = None
    env: dict[str, str] | None = None


class McpConfig(BaseModel):
    json_path: str = ""
    enabled: bool = False
    servers: dict[str, McpServerEntry] = Field(default_factory=dict)


class RuntimeConfig(BaseModel):
    python_executable: str = "python"
    max_retry_attempts: int = 2
    output_language: str = "python"
    run_generated_tests: bool = False


class OrchestratorConfig(BaseModel):
    prompt: str
    project_directory: str
    models: ModelsConfig
    llama: LlamaConfig
    mcp: McpConfig
    runtime: RuntimeConfig

    @field_validator("*", mode="before")
    @classmethod
    def reject_placeholders(cls, value: Any, info) -> Any:
        if isinstance(value, str) and PLACEHOLDER_PATTERN.match(value.strip()):
            raise ValueError(
                f"Config field '{info.field_name}' still contains unfilled placeholder: {value}"
            )
        return value

    @model_validator(mode="after")
    def validate_nested_placeholders(self) -> OrchestratorConfig:
        self._check_model(self.model_dump(), "")
        return self

    def _check_model(self, data: Any, prefix: str) -> None:
        if isinstance(data, dict):
            for key, value in data.items():
                field_path = f"{prefix}.{key}" if prefix else key
                self._check_model(value, field_path)
        elif isinstance(data, list):
            for idx, item in enumerate(data):
                self._check_model(item, f"{prefix}[{idx}]")
        elif isinstance(data, str) and PLACEHOLDER_PATTERN.match(data.strip()):
            raise ValueError(
                f"Config field '{prefix}' still contains unfilled placeholder: {data}"
            )

    @property
    def workspace_root(self) -> Path:
        return Path(self.project_directory).resolve()


def _load_mcp_servers(raw: dict[str, Any]) -> dict[str, McpServerEntry]:
    """Load MCP servers from inline config or external JSON file."""
    servers: dict[str, McpServerEntry] = {}
    inline = raw.get("mcpServers") or raw.get("servers") or {}
    for name, entry in inline.items():
        servers[name] = McpServerEntry.model_validate(entry)

    json_path = raw.get("json_path", "")
    if json_path and Path(json_path).is_file():
        with open(json_path, encoding="utf-8") as fh:
            external = yaml.safe_load(fh) if json_path.endswith((".yaml", ".yml")) else __import__("json").load(fh)
        if isinstance(external, dict):
            for name, entry in external.get("mcpServers", {}).items():
                servers[name] = McpServerEntry.model_validate(entry)
    return servers


def load_config(config_path: Path | str = "config.yaml") -> OrchestratorConfig:
    """Load and validate orchestrator configuration."""
    path = Path(config_path)
    if not path.is_file():
        raise FileNotFoundError(f"Config file not found: {path}")

    with open(path, encoding="utf-8") as fh:
        raw = yaml.safe_load(fh) or {}

    mcp_raw = raw.get("mcp", {})
    mcp_servers = _load_mcp_servers(mcp_raw)
    raw.setdefault("mcp", {})
    raw["mcp"]["servers"] = {k: v.model_dump() for k, v in mcp_servers.items()}

    try:
        return OrchestratorConfig.model_validate(raw)
    except ValueError as exc:
        raise ValueError(f"Invalid configuration: {exc}") from exc
