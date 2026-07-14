"""llama.cpp server lifecycle and generation."""

from __future__ import annotations

import socket
import subprocess
import time
from typing import Any

import httpx

from config import LlamaConfig, ModelsConfig
from logger import OrchestratorLogger
from utils.paths import resolve_llama_cli, resolve_llama_server


class OrchestratorError(Exception):
    """Base orchestrator error."""


class ModelLoadError(OrchestratorError):
    """Failed to load a model into llama-server."""


class ModelTimeoutError(ModelLoadError):
    """Model server did not become ready in time."""


class GenerationError(OrchestratorError):
    """HTTP generation request failed."""


class ModelManager:
    def __init__(
        self,
        llama_config: LlamaConfig,
        models_config: ModelsConfig,
        logger: OrchestratorLogger,
    ) -> None:
        self.llama_config = llama_config
        self.models_config = models_config
        self.logger = logger
        self._process: subprocess.Popen[str] | None = None
        self._loaded_model: str | None = None
        self._server_exe = resolve_llama_server(llama_config.server_path)
        self._cli_exe = resolve_llama_cli(llama_config.cli_path)

    @property
    def loaded_model(self) -> str | None:
        return self._loaded_model

    @property
    def base_url(self) -> str:
        return f"http://{self.llama_config.host}:{self.llama_config.port}"

    def verify_cli(self) -> None:
        try:
            result = subprocess.run(
                [str(self._cli_exe), "--version"],
                capture_output=True,
                text=True,
                timeout=30,
                check=False,
            )
            if result.returncode != 0:
                self.logger.info(
                    "llama-cli --version returned non-zero; continuing",
                    stdout=result.stdout,
                    stderr=result.stderr,
                )
        except subprocess.TimeoutExpired as exc:
            raise ModelLoadError("llama-cli --version timed out") from exc
        except FileNotFoundError as exc:
            raise ModelLoadError(f"llama-cli not found: {self._cli_exe}") from exc

    def ensure_model(self, model_path: str) -> None:
        if self._loaded_model == model_path and self._process and self._process.poll() is None:
            return
        if self._process is not None:
            self.unload_model()

        cmd = [
            str(self._server_exe),
            "-m",
            model_path,
            "-c",
            str(self.llama_config.context_size),
            "-ngl",
            str(self.llama_config.gpu_layers),
            "-t",
            str(self.llama_config.threads),
            "--host",
            self.llama_config.host,
            "--port",
            str(self.llama_config.port),
        ]
        try:
            self._process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
            )
        except OSError as exc:
            raise ModelLoadError(f"Failed to start llama-server: {exc}") from exc

        if not self._wait_for_ready():
            self.unload_model()
            raise ModelTimeoutError(
                f"llama-server did not become ready within "
                f"{self.llama_config.startup_timeout_seconds}s for model {model_path}"
            )

        self._loaded_model = model_path
        self.logger.model_loaded(model_path, self._process.pid or -1)

    def unload_model(self) -> None:
        if self._process is None:
            return
        model = self._loaded_model
        if self._process.poll() is None:
            self._process.terminate()
            try:
                self._process.wait(timeout=15)
            except subprocess.TimeoutExpired:
                self._process.kill()
                self._process.wait(timeout=5)
        self._wait_for_port_release()
        if model:
            self.logger.model_unloaded(model)
        self._process = None
        self._loaded_model = None

    def _wait_for_ready(self) -> bool:
        deadline = time.time() + self.llama_config.startup_timeout_seconds
        with httpx.Client(timeout=5.0) as client:
            while time.time() < deadline:
                if self._process and self._process.poll() is not None:
                    stderr = self._process.stderr.read() if self._process.stderr else ""
                    raise ModelLoadError(f"llama-server exited early: {stderr}")
                for endpoint in ("/health", "/v1/models"):
                    try:
                        response = client.get(f"{self.base_url}{endpoint}")
                        if response.status_code < 500:
                            return True
                    except httpx.HTTPError:
                        pass
                time.sleep(1.0)
        return False

    def _wait_for_port_release(self) -> None:
        deadline = time.time() + 30
        while time.time() < deadline:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
                sock.settimeout(1)
                if sock.connect_ex((self.llama_config.host, self.llama_config.port)) != 0:
                    return
            time.sleep(0.5)

    def generate(
        self,
        agent: str,
        messages: list[dict[str, str]],
        model_path: str,
    ) -> str:
        self.ensure_model(model_path)
        temperature = self.models_config.temperature_for_agent(
            agent, self.llama_config.temperature
        )
        max_tokens = self.models_config.max_tokens_for_agent(
            agent, self.llama_config.max_tokens
        )

        payload: dict[str, Any] = {
            "model": model_path,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "stream": False,
        }

        self.logger.generation_started(agent)
        try:
            with httpx.Client(timeout=None) as client:
                response = client.post(
                    f"{self.base_url}/v1/chat/completions",
                    json=payload,
                )
                response.raise_for_status()
                data = response.json()
        except httpx.HTTPError as exc:
            raise GenerationError(f"Generation failed for {agent}: {exc}") from exc
        finally:
            self.logger.generation_finished(agent)

        try:
            return data["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise GenerationError(f"Unexpected response format from llama-server: {data}") from exc

    def shutdown(self) -> None:
        self.unload_model()
