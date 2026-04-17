from __future__ import annotations

from pathlib import Path

import pytest

from ytb_audio_asr.config import load_config


def test_config_precedence_cli_over_yaml_over_env(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OPENAI_BASE_URL", "https://env.example/v1")
    monkeypatch.setenv("OPENAI_API_KEY", "env_key")
    monkeypatch.setenv("OPENAI_MODEL", "env_model")
    monkeypatch.setenv("YTDLP_PROXY", "")
    monkeypatch.setenv("YTDLP_FORCE_IPV4", "false")
    monkeypatch.setenv("YTDLP_INSECURE", "false")

    yaml_path = tmp_path / "cfg.yaml"
    yaml_path.write_text(
        """
provider:
  name: openai
  base_url: https://yaml.example/v1
  api_key: ${OPENAI_API_KEY}
  model: yaml_model
runtime:
  output_dir: ./data/output
""".strip(),
        encoding="utf-8",
    )

    cfg = load_config(
        config_path=yaml_path,
        cli_provider={"base_url": "https://cli.example/v1", "api_key": "cli_key", "model": "cli_model"},
        cli_download={},
        cli_runtime={},
        cli_transcribe={},
    )

    assert cfg.provider.base_url == "https://cli.example/v1"
    assert cfg.provider.api_key.get_secret_value() == "cli_key"
    assert cfg.provider.model == "cli_model"
