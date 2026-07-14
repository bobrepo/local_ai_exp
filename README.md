# Local AI Orchestrator

Local-only Python orchestrator for a fixed five-agent pipeline:
Enhancer -> Planner -> Spec Writer -> Coder -> Reviewer.

The app drives `llama-server` from llama.cpp and keeps only one model process alive at a time. Outputs are written under `project_directory`, outside this repo if you configure it that way.

## Setup

1. Use Python 3.11 or newer.
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Install or build llama.cpp and set `llama.server_path` and `llama.cli_path` in `config.yaml`. If those fields point at a directory, startup searches recursively for `llama-server.exe` and `llama-cli.exe`.
4. Copy `config.example.yaml` to `config.yaml` if needed and replace every `{user.enter.*}` placeholder.
5. Optional MCP file IO can be enabled with `mcp.enabled: true`; if the configured MCP server is unavailable, the orchestrator falls back to local filesystem IO once per run.

## Run

```bash
python main.py
python main.py --resume
python main.py --config path/to/config.yaml
```

If `project_directory` already has artifacts and `--resume` is not used, the CLI asks before continuing. `--resume` loads `state.json` and `function_queue.json`, skips completed functions, and continues pending or failed functions in dependency order.

## Outputs

The configured `project_directory` receives:

- `project.md`, `architecture.md`, `variables.md`, `interfaces.md`
- `function_queue.json`, `state.json`
- `specs/`, `code/`, `reviews/`, `temp/`, `logs/`, `tests/`

The final summary is appended to `project.md`.
