from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from typer.testing import CliRunner

from ytb_audio_asr.models.job import JobStage, JobState
from ytb_audio_asr.storage.state_store import StateStore


def _state(*, job_id: str, status: str, updated_at: datetime) -> JobState:
    return JobState(
        job_id=job_id,
        video_id="abc123xyz",
        status=status,
        stage=JobStage.failed if status == "failed" else JobStage.completed,
        created_at=updated_at,
        updated_at=updated_at,
    )


def test_state_store_delete(tmp_path: Path) -> None:
    store = StateStore(tmp_path)
    s = _state(job_id="job_1", status="failed", updated_at=datetime.now(UTC))
    store.save(s)
    assert store.delete("job_1") is True
    assert store.delete("job_1") is False


def test_job_cleanup_filters_failed(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    jobs_dir = tmp_path / "data" / "jobs"
    jobs_dir.mkdir(parents=True, exist_ok=True)
    store = StateStore(jobs_dir)
    now = datetime.now(UTC)
    store.save(_state(job_id="job_failed", status="failed", updated_at=now))
    store.save(_state(job_id="job_ok", status="completed", updated_at=now))

    monkeypatch.chdir(tmp_path)

    import ytb_audio_asr.cli as cli

    result = CliRunner().invoke(cli.app, ["job", "cleanup", "--status", "failed", "--dry-run"])
    assert result.exit_code == 0
    assert "job_failed" in result.output
    assert "job_ok" not in result.output


def test_job_cleanup_filters_older_than(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    jobs_dir = tmp_path / "data" / "jobs"
    jobs_dir.mkdir(parents=True, exist_ok=True)
    store = StateStore(jobs_dir)
    now = datetime.now(UTC)
    old = now - timedelta(days=10)
    store.save(_state(job_id="job_old", status="failed", updated_at=old))
    store.save(_state(job_id="job_new", status="failed", updated_at=now))

    monkeypatch.chdir(tmp_path)

    import ytb_audio_asr.cli as cli

    result = CliRunner().invoke(cli.app, ["job", "cleanup", "--older-than", "7d", "--dry-run"])
    assert result.exit_code == 0
    assert "job_old" in result.output
    assert "job_new" not in result.output
