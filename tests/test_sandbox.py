from pathlib import Path

import pytest
from typer.testing import CliRunner


def test_strip_sandbox_args() -> None:
    from ytb_audio_asr.sandbox.argv import strip_sandbox_args

    argv = [
        "cache",
        "clean",
        "--video-id",
        "abc",
        "--sandbox",
        "--sandbox-provider",
        "local",
        "--sandbox-venv-dir",
        "data/sandbox/venv",
        "--sandbox-env-prefix",
        "OPENAI_",
        "--sandbox-env-prefix=YTDLP_",
        "--dry-run",
    ]
    assert strip_sandbox_args(argv) == [
        "cache",
        "clean",
        "--video-id",
        "abc",
        "--dry-run",
    ]


def test_cli_accepts_sandbox_flags_without_reexec(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("YTB_AUDIO_ASR_IN_SANDBOX", "1")

    import ytb_audio_asr.cli as cli

    result = CliRunner().invoke(
        cli.app,
        [
            "cache",
            "list",
            "--sandbox",
            "--sandbox-provider",
            "local",
            "--sandbox-venv-dir",
            "data/sandbox/venv",
            "--sandbox-env-prefix",
            "OPENAI_",
            "--sandbox-env-prefix",
            "YTDLP_",
        ],
    )
    assert result.exit_code == 0


def test_cli_sandbox_flags_cover_job_commands(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("YTB_AUDIO_ASR_IN_SANDBOX", "1")

    import ytb_audio_asr.cli as cli

    result = CliRunner().invoke(
        cli.app,
        [
            "job",
            "list",
            "--sandbox",
            "--sandbox-provider",
            "local",
        ],
    )
    assert result.exit_code == 0

