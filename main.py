"""CLI entrypoint for the local AI orchestrator."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from config import load_config
from orchestrator.orchestrator import LocalAIOrchestrator


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run the local AI orchestrator.")
    parser.add_argument("--config", default="config.yaml", help="Path to config YAML.")
    parser.add_argument("--resume", action="store_true", help="Resume from state.json.")
    parser.add_argument("--yes", action="store_true", help="Skip overwrite confirmation.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    try:
        config = load_config(Path(args.config))
        orchestrator = LocalAIOrchestrator(config)
        state = orchestrator.run(resume=args.resume, assume_yes=args.yes)
    except (OSError, ValueError, RuntimeError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    print(
        "Run complete: "
        f"{len(state.completed_functions)} completed, "
        f"{len(state.failed_functions)} failed."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
