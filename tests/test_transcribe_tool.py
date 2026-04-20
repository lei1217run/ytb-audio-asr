from __future__ import annotations

import json
from dataclasses import dataclass

import pytest


def test_build_transcribe_command_basic() -> None:
    from ytb_audio_asr.tools.transcribe_tool import build_transcribe_command

    payload = {"url": "https://example.com?v=1", "summary": True, "resume": True, "sandbox": False}
    cmd, meta = build_transcribe_command(payload)
    assert cmd[:3] == ["ytb-audio-asr", "transcribe", payload["url"]]
    assert "--json" in cmd
    assert "--summary" in cmd
    assert "--resume" in cmd
    assert meta["enabled"] is False


def test_build_transcribe_command_sandbox_flags() -> None:
    from ytb_audio_asr.tools.transcribe_tool import build_transcribe_command

    payload = {
        "url": "https://example.com?v=1",
        "sandbox": True,
        "sandbox_venv_dir": "data/sandbox/venv",
        "sandbox_env_prefixes": ["OPENAI_", "YTDLP_"],
    }
    cmd, meta = build_transcribe_command(payload)
    assert "--sandbox" in cmd
    assert "--sandbox-venv-dir" in cmd
    assert "data/sandbox/venv" in cmd
    assert cmd.count("--sandbox-env-prefix") == 2
    assert meta["enabled"] is True


def test_extract_error_json_last_line_wins() -> None:
    from ytb_audio_asr.tools.transcribe_tool import _extract_error_json

    stderr = "\n".join(
        [
            "log line",
            json.dumps({"foo": "bar"}),
            json.dumps(
                {
                    "error_code": 8,
                    "error_type": "ProviderConfigMissing",
                    "stage": "startup_validation",
                    "message": "missing",
                }
            ),
        ]
    )
    err = _extract_error_json(stderr)
    assert err is not None
    assert err["error_type"] == "ProviderConfigMissing"


@dataclass
class _Proc:
    returncode: int
    stdout: str
    stderr: str


def test_run_success_parses_stdout_json(monkeypatch: pytest.MonkeyPatch) -> None:
    from ytb_audio_asr.tools import transcribe_tool

    def fake_run(cmd, text, capture_output, check):  # noqa: ANN001
        return _Proc(returncode=0, stdout=json.dumps({"job_id": "x"}), stderr="")  # type: ignore[return-value]

    monkeypatch.setattr(transcribe_tool.subprocess, "run", fake_run)
    exit_code, out = transcribe_tool.run({"url": "https://x"}, verbose=False)
    assert exit_code == 0
    assert out["ok"] is True
    assert out["result"]["job_id"] == "x"


def test_run_failure_parses_stderr_error_json(monkeypatch: pytest.MonkeyPatch) -> None:
    from ytb_audio_asr.tools import transcribe_tool

    def fake_run(cmd, text, capture_output, check):  # noqa: ANN001
        err = json.dumps(
            {
                "error_code": 8,
                "error_type": "ProviderConfigMissing",
                "stage": "startup_validation",
                "message": "missing",
            }
        )
        return _Proc(returncode=8, stdout="", stderr=err)  # type: ignore[return-value]

    monkeypatch.setattr(transcribe_tool.subprocess, "run", fake_run)
    exit_code, out = transcribe_tool.run({"url": "https://x"}, verbose=False)
    assert exit_code == 8
    assert out["ok"] is False
    assert out["error"]["error_type"] == "ProviderConfigMissing"

