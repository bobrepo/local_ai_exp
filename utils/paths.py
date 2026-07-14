"""Path resolution utilities."""

from __future__ import annotations

import shutil
from pathlib import Path


def normalize_path(value: str | Path) -> Path:
    return Path(value).expanduser().resolve()


def find_executable(base_path: str | Path, names: tuple[str, ...]) -> Path:
    """Find an executable by name within a directory tree or PATH."""
    base = Path(base_path)
    if base.is_file() and base.name.lower() in {n.lower() for n in names}:
        return base.resolve()

    if base.is_dir():
        for name in names:
            direct = base / name
            if direct.is_file():
                return direct.resolve()
        for name in names:
            matches = list(base.rglob(name))
            if matches:
                return matches[0].resolve()

    for name in names:
        found = shutil.which(name)
        if found:
            return Path(found).resolve()

    raise FileNotFoundError(
        f"Could not find any of {names} under or via PATH from: {base_path}"
    )


def resolve_llama_server(server_path: str | Path) -> Path:
    return find_executable(server_path, ("llama-server.exe", "llama-server", "server.exe"))


def resolve_llama_cli(cli_path: str | Path) -> Path:
    return find_executable(cli_path, ("llama-cli.exe", "llama-cli", "llama.exe", "main.exe"))
