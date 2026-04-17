from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from pathlib import Path

from pydantic import BaseModel


class JobStage(StrEnum):
    queued = "queued"
    downloading = "downloading"
    processing_audio = "processing_audio"
    transcribing = "transcribing"
    assembling_markdown = "assembling_markdown"
    completed = "completed"
    failed = "failed"
    cancelled = "cancelled"


class JobState(BaseModel):
    job_id: str
    video_id: str
    status: str
    stage: JobStage
    created_at: datetime
    updated_at: datetime
    output_markdown_path: Path | None = None
    audio_path: Path | None = None
    segments_total: int | None = None
    segments_completed: int = 0
    completed_segment_ids: list[str] = []
    last_error: dict | None = None

