from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class SandboxConfig(BaseModel):
    model_config = ConfigDict(extra="allow")

    enabled: bool = False
    provider: Literal["local", "docker"] = "local"
    venv_dir: Path = Path("data/sandbox/venv")
    passthrough_prefixes: list[str] = Field(default_factory=lambda: ["OPENAI_", "YTDLP_"])


class EnvSandboxSettings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    sandbox_enabled: bool | None = Field(default=None, alias="YTB_AUDIO_ASR_SANDBOX_ENABLED")
    sandbox_provider: str | None = Field(default=None, alias="YTB_AUDIO_ASR_SANDBOX_PROVIDER")
    sandbox_venv_dir: str | None = Field(default=None, alias="YTB_AUDIO_ASR_SANDBOX_VENV_DIR")
    sandbox_env_prefixes: str | None = Field(default=None, alias="YTB_AUDIO_ASR_SANDBOX_ENV_PREFIXES")


def _load_yaml(config_path: Path | None) -> dict[str, Any]:
    if not config_path:
        return {}
    raw = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    if not raw or not isinstance(raw, dict):
        return {}
    sandbox = raw.get("sandbox")
    if not sandbox or not isinstance(sandbox, dict):
        return {}
    return sandbox


def load_sandbox_config(
    *,
    config_path: Path | None,
    cli_enabled: bool | None,
    cli_provider: str | None,
    cli_venv_dir: Path | None,
    cli_env_prefixes: list[str] | None,
) -> SandboxConfig:
    env = EnvSandboxSettings()
    yaml_cfg = _load_yaml(config_path)

    merged: dict[str, Any] = {}

    if env.sandbox_enabled is not None:
        merged["enabled"] = env.sandbox_enabled
    if env.sandbox_provider is not None:
        merged["provider"] = env.sandbox_provider
    if env.sandbox_venv_dir is not None:
        merged["venv_dir"] = env.sandbox_venv_dir
    if env.sandbox_env_prefixes is not None:
        merged["passthrough_prefixes"] = [p for p in env.sandbox_env_prefixes.split(",") if p.strip()]

    merged.update(yaml_cfg)

    if cli_enabled is not None:
        merged["enabled"] = cli_enabled
    if cli_provider is not None:
        merged["provider"] = cli_provider
    if cli_venv_dir is not None:
        merged["venv_dir"] = str(cli_venv_dir)
    if cli_env_prefixes:
        existing = list(merged.get("passthrough_prefixes") or [])
        merged["passthrough_prefixes"] = existing + list(cli_env_prefixes)

    cfg = SandboxConfig.model_validate(merged)

    cfg.passthrough_prefixes = [p for p in cfg.passthrough_prefixes if p]
    return cfg


def in_sandbox() -> bool:
    return os.environ.get("YTB_AUDIO_ASR_IN_SANDBOX") == "1"
