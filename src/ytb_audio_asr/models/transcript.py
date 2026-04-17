from __future__ import annotations

from pydantic import BaseModel


class TranscriptSegment(BaseModel):
    segment_id: str
    start_ms: int
    end_ms: int
    text: str
    status: str
    model: str

