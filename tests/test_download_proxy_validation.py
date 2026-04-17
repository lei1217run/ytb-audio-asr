from __future__ import annotations

from pathlib import Path

import pytest

from ytb_audio_asr.config import load_config
from ytb_audio_asr.exceptions import ValidationError


def test_https_proxy_scheme_is_rejected(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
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
  base_url: https://env.example/v1
  api_key: ${OPENAI_API_KEY}
  model: env_model
download:
  proxy: https://127.0.0.1:7890
""".strip(),
        encoding="utf-8",
    )

    with pytest.raises(ValidationError):
        load_config(
            config_path=yaml_path,
            cli_provider={},
            cli_download={},
            cli_runtime={},
            cli_transcribe={},
        )
