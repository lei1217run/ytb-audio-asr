from __future__ import annotations

from pathlib import Path

from ytb_audio_asr.models.job import JobStage, JobState
from ytb_audio_asr.storage.state_store import StateStore
from ytb_audio_asr.utils.time import utc_now


def test_state_store_roundtrip(tmp_path: Path) -> None:
    store = StateStore(tmp_path)
    state = JobState(
        job_id="job_1",
        video_id="abc",
        status="running",
        stage=JobStage.queued,
        created_at=utc_now(),
        updated_at=utc_now(),
        segments_total=3,
        segments_completed=1,
        completed_segment_ids=["seg_0001"],
    )
    store.save(state)
    loaded = store.load("job_1")
    assert loaded.job_id == state.job_id
    assert loaded.completed_segment_ids == ["seg_0001"]

