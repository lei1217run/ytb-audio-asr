from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Literal

import yaml
from pydantic import BaseModel, Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

from ytb_audio_asr.constants import DEFAULT_CHUNK_SECONDS, DEFAULT_OUTPUT_DIR
from ytb_audio_asr.exceptions import ProviderConfigMissing, ValidationError


class ProviderConfig(BaseModel):
    name: Literal["openai"] = "openai"
    base_url: str
    api_key: SecretStr
    model: str
    audio_transcriptions_path: str = "/audio/transcriptions"
    audio_response_format: str | None = None


class RuntimeConfig(BaseModel):
    output_dir: Path = DEFAULT_OUTPUT_DIR
    keep_audio: bool = False
    log_format: Literal["text", "json"] = "text"


class TranscribeConfig(BaseModel):
    language: str | None = None
    summary: bool = False
    resume: bool = False
    force: bool = False
    chunk_seconds: int = Field(default=DEFAULT_CHUNK_SECONDS, ge=30, le=3600)


class DownloadConfig(BaseModel):
    proxy: str | None = None
    force_ipv4: bool = False
    insecure: bool = False


class AppConfig(BaseModel):
    provider: ProviderConfig
    runtime: RuntimeConfig = RuntimeConfig()
    download: DownloadConfig = DownloadConfig()
    transcribe: TranscribeConfig = TranscribeConfig()


class EnvSettings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    openai_base_url: str | None = None
    openai_api_key: SecretStr | None = None
    openai_model: str | None = None
    openai_audio_transcriptions_path: str | None = Field(default=None, alias="OPENAI_AUDIO_TRANSCRIPTIONS_PATH")
    openai_audio_response_format: str | None = Field(default=None, alias="OPENAI_AUDIO_RESPONSE_FORMAT")

    ytdlp_proxy: str | None = Field(default=None, alias="YTDLP_PROXY")
    ytdlp_force_ipv4: bool | None = Field(default=None, alias="YTDLP_FORCE_IPV4")
    ytdlp_insecure: bool | None = Field(default=None, alias="YTDLP_INSECURE")


def _expand_env_vars(value: Any) -> Any:
    if isinstance(value, str):
        for key, env_val in os.environ.items():
            value = value.replace(f"${{{key}}}", env_val)
        return value
    if isinstance(value, dict):
        return {k: _expand_env_vars(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_expand_env_vars(v) for v in value]
    return value


def _load_yaml_config(config_path: Path | None) -> dict[str, Any]:
    if not config_path:
        return {}
    raw = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    if not raw:
        return {}
    expanded = _expand_env_vars(raw)
    if not isinstance(expanded, dict):
        return {}
    return expanded


def load_config(
    *,
    config_path: Path | None,
    cli_provider: dict[str, Any],
    cli_download: dict[str, Any],
    cli_runtime: dict[str, Any],
    cli_transcribe: dict[str, Any],
) -> AppConfig:
    env = EnvSettings()
    yaml_cfg = _load_yaml_config(config_path)

    provider_cfg: dict[str, Any] = {}
    provider_cfg.update(
        {
            "name": "openai",
            "base_url": env.openai_base_url,
            "api_key": env.openai_api_key,
            "model": env.openai_model,
        }
    )
    if env.openai_audio_transcriptions_path is not None:
        provider_cfg["audio_transcriptions_path"] = env.openai_audio_transcriptions_path
    if env.openai_audio_response_format is not None:
        provider_cfg["audio_response_format"] = env.openai_audio_response_format
    provider_cfg.update((yaml_cfg.get("provider") or {}))
    provider_cfg.update({k: v for k, v in cli_provider.items() if v is not None})

    runtime_cfg: dict[str, Any] = {}
    runtime_cfg.update((yaml_cfg.get("runtime") or {}))
    runtime_cfg.update({k: v for k, v in cli_runtime.items() if v is not None})

    download_cfg: dict[str, Any] = {}
    if env.ytdlp_proxy is not None:
        download_cfg["proxy"] = env.ytdlp_proxy
    if env.ytdlp_force_ipv4 is not None:
        download_cfg["force_ipv4"] = env.ytdlp_force_ipv4
    if env.ytdlp_insecure is not None:
        download_cfg["insecure"] = env.ytdlp_insecure
    download_cfg.update((yaml_cfg.get("download") or {}))
    download_cfg.update({k: v for k, v in cli_download.items() if v is not None})

    transcribe_cfg: dict[str, Any] = {}
    transcribe_cfg.update((yaml_cfg.get("transcribe") or {}))
    transcribe_cfg.update({k: v for k, v in cli_transcribe.items() if v is not None})

    missing: list[str] = []
    if not provider_cfg.get("base_url"):
        missing.append("provider.base_url")
    if not provider_cfg.get("api_key"):
        missing.append("provider.api_key")
    if not provider_cfg.get("model"):
        missing.append("provider.model")
    if missing:
        raise ProviderConfigMissing(
            f"missing required config: {', '.join(missing)}",
            suggestion="set CLI flags, YAML provider.* or OPENAI_* env vars",
        )

    cfg = AppConfig.model_validate(
        {
            "provider": provider_cfg,
            "runtime": runtime_cfg,
            "download": download_cfg,
            "transcribe": transcribe_cfg,
        }
    )

    if cfg.download.proxy and cfg.download.proxy.strip().startswith("https://"):
        raise ValidationError(
            "download.proxy must not use https:// scheme",
            suggestion="use http://HOST:PORT or socks5h://HOST:PORT; if you truly need HTTPS proxy, install requests/curl_cffi and extend implementation",
        )

    if cfg.provider.audio_transcriptions_path.strip() == "":
        raise ValidationError(
            "provider.audio_transcriptions_path must not be empty",
            suggestion="set provider.audio_transcriptions_path to /audio/transcriptions (OpenAI-compatible default)",
        )

    return cfg
