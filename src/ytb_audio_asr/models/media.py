from __future__ import annotations

from pydantic import BaseModel


class VideoRef(BaseModel):
    video_id: str
    source_url: str
    title: str | None = None
    channel: str | None = None
    duration_seconds: int | None = None


class AudioMetadata(BaseModel):
    duration_seconds: float | None = None
    size_bytes: int | None = None
    bit_rate: int | None = None
    channels: int | None = None

