from __future__ import annotations

from ytb_audio_asr.models.job import JobStage, JobState


def can_resume(state: JobState) -> bool:
    return state.stage not in {JobStage.completed, JobStage.cancelled}

