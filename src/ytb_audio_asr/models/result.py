from __future__ import annotations

from pydantic import BaseModel


class TranscribeResult(BaseModel):
    job_id: str
    video_id: str
    status: str
    markdown_path: str
    cache_hit: bool
    duration_seconds: int | None = None
    segments_total: int | None = None
    provider: str
    model: str

