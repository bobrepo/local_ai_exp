"""Unified file I/O with optional MCP routing."""

from __future__ import annotations

import asyncio
import json
import os
from pathlib import Path
from typing import Any

from config import McpConfig
from logger import OrchestratorLogger


class FileManager:
    """Single interface for all orchestrator file operations."""

    def __init__(
        self,
        workspace_root: Path,
        mcp_config: McpConfig,
        logger: OrchestratorLogger,
    ) -> None:
        self.workspace_root = workspace_root.resolve()
        self.mcp_config = mcp_config
        self.logger = logger
        self._use_mcp = False
        self._mcp_session: Any = None
        self._mcp_tools: dict[str, Any] = {}
        self._read_tool: str | None = None
        self._write_tool: str | None = None
        self._mkdir_tool: str | None = None
        self._list_tool: str | None = None
        self._warned_mcp_fallback = False

        if mcp_config.enabled:
            self._try_init_mcp()

    def _try_init_mcp(self) -> None:
        try:
            asyncio.run(self._connect_mcp())
            self._use_mcp = True
            self.logger.info("MCP file operations enabled")
        except Exception as exc:
            self._warn_mcp_fallback(str(exc))

    def _warn_mcp_fallback(self, reason: str) -> None:
        if not self._warned_mcp_fallback:
            self.logger.info(
                f"MCP unavailable, using local filesystem fallback: {reason}"
            )
            self._warned_mcp_fallback = True
        self._use_mcp = False

    async def _connect_mcp(self) -> None:
        from mcp import ClientSession, StdioServerParameters
        from mcp.client.stdio import stdio_client

        if not self.mcp_config.servers:
            raise RuntimeError("No MCP servers configured")

        name, entry = next(iter(self.mcp_config.servers.items()))
        env = os.environ.copy()
        if entry.env:
            env.update(entry.env)
        params = StdioServerParameters(
            command=entry.command,
            args=entry.args,
            cwd=entry.cwd,
            env=env,
        )

        async with stdio_client(params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                tools_result = await session.list_tools()
                self._map_tools([t.name for t in tools_result.tools])
                self._mcp_session = session
                self.logger.info(f"Connected to MCP server: {name}")

    def _map_tools(self, tool_names: list[str]) -> None:
        lowered = {name.lower(): name for name in tool_names}

        def pick(candidates: tuple[str, ...]) -> str | None:
            for candidate in candidates:
                if candidate in lowered:
                    return lowered[candidate]
            for name in tool_names:
                for candidate in candidates:
                    if candidate in name.lower():
                        return name
            return None

        self._read_tool = pick(("read_file", "read", "file_read", "get_file"))
        self._write_tool = pick(("write_file", "write", "file_write", "save_file"))
        self._mkdir_tool = pick(("mkdir", "create_directory", "make_directory"))
        self._list_tool = pick(("list_directory", "list_dir", "list", "ls"))

    def _resolve(self, path: str | Path) -> Path:
        candidate = Path(path)
        if candidate.is_absolute():
            return candidate.resolve()
        return (self.workspace_root / candidate).resolve()

    def ensure_workspace(self) -> None:
        for subdir in ("specs", "code", "reviews", "temp", "logs", "tests"):
            self.mkdir(self.workspace_root / subdir)

    def mkdir(self, path: str | Path) -> None:
        resolved = self._resolve(path)
        if self._use_mcp and self._mkdir_tool:
            self._call_mcp(self._mkdir_tool, {"path": str(resolved)})
        else:
            resolved.mkdir(parents=True, exist_ok=True)

    def read_text(self, path: str | Path, default: str = "") -> str:
        resolved = self._resolve(path)
        if not self.exists(resolved):
            return default
        if self._use_mcp and self._read_tool:
            result = self._call_mcp(self._read_tool, {"path": str(resolved)})
            if isinstance(result, dict):
                return str(result.get("content", result.get("text", "")))
            return str(result)
        return resolved.read_text(encoding="utf-8")

    def write_text(self, path: str | Path, content: str) -> None:
        resolved = self._resolve(path)
        self.mkdir(resolved.parent)
        if self._use_mcp and self._write_tool:
            self._call_mcp(
                self._write_tool,
                {"path": str(resolved), "content": content},
            )
        else:
            resolved.write_text(content, encoding="utf-8")

    def write_json(self, path: str | Path, data: Any) -> None:
        self.write_text(path, json.dumps(data, indent=2, default=str))

    def read_json(self, path: str | Path) -> Any:
        text = self.read_text(path)
        if not text.strip():
            return {}
        return json.loads(text)

    def exists(self, path: str | Path) -> bool:
        resolved = self._resolve(path)
        if self._use_mcp and self._list_tool:
            parent = resolved.parent
            try:
                entries = self.list_dir(parent)
                return resolved.name in entries
            except Exception:
                return resolved.exists()
        return resolved.exists()

    def list_dir(self, path: str | Path) -> list[str]:
        resolved = self._resolve(path)
        if self._use_mcp and self._list_tool:
            result = self._call_mcp(self._list_tool, {"path": str(resolved)})
            if isinstance(result, list):
                return [str(item) for item in result]
            if isinstance(result, dict):
                return [str(item) for item in result.get("entries", result.get("files", []))]
        if not resolved.is_dir():
            return []
        return [p.name for p in resolved.iterdir()]

    def workspace_has_artifacts(self) -> bool:
        markers = (
            "project.md",
            "function_queue.json",
            "state.json",
            "specs",
            "code",
        )
        return any(self.exists(self.workspace_root / marker) for marker in markers)

    def _call_mcp(self, tool: str, arguments: dict[str, Any]) -> Any:
        self.logger.mcp_call(tool, arguments.get("path", ""))

        async def _invoke() -> Any:
            from mcp import ClientSession, StdioServerParameters
            from mcp.client.stdio import stdio_client

            name, entry = next(iter(self.mcp_config.servers.items()))
            env = os.environ.copy()
            if entry.env:
                env.update(entry.env)
            params = StdioServerParameters(
                command=entry.command,
                args=entry.args,
                cwd=entry.cwd,
                env=env,
            )
            async with stdio_client(params) as (read, write):
                async with ClientSession(read, write) as session:
                    await session.initialize()
                    result = await session.call_tool(tool, arguments)
                    if result.content:
                        block = result.content[0]
                        text = getattr(block, "text", None)
                        if text:
                            try:
                                return json.loads(text)
                            except json.JSONDecodeError:
                                return text
                    return None

        try:
            return asyncio.run(_invoke())
        except Exception as exc:
            self._warn_mcp_fallback(str(exc))
            return self._local_fallback(tool, arguments)

    def _local_fallback(self, tool: str, arguments: dict[str, Any]) -> Any:
        path = Path(arguments["path"])
        if "read" in tool.lower():
            return path.read_text(encoding="utf-8")
        if "write" in tool.lower():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(arguments.get("content", ""), encoding="utf-8")
            return None
        if "mkdir" in tool.lower() or "directory" in tool.lower():
            path.mkdir(parents=True, exist_ok=True)
            return None
        if "list" in tool.lower():
            return [p.name for p in path.iterdir()] if path.is_dir() else []
        raise RuntimeError(f"No local fallback for MCP tool: {tool}")
