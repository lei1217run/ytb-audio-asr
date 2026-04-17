from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

from ytb_audio_asr.models.media import VideoRef


def init_markdown(
    *,
    path: Path,
    video: VideoRef,
    model: str,
    summary: bool,
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    generated_at = datetime.now(UTC).isoformat()
    summary_text = "TBD" if summary else "(disabled)"

    content = (
        f"# {video.title or video.video_id}\n\n"
        "## Metadata\n\n"
        f"- Source: {video.source_url}\n"
        f"- Video ID: {video.video_id}\n"
        f"- Channel: {video.channel or ''}\n"
        f"- Duration: {video.duration_seconds or ''}s\n"
        f"- Generated At: {generated_at}\n"
        f"- Model: {model}\n\n"
        "## Summary\n\n"
        f"{summary_text}\n\n"
        "## Transcript\n"
    )
    path.write_text(content, encoding="utf-8")


def append_segment(
    *,
    path: Path,
    index: int,
    start_ms: int,
    end_ms: int,
    text: str,
) -> None:
    start = _format_ms(start_ms)
    end = _format_ms(end_ms)
    block = (
        f"\n\n### Segment {index:02d} [{start} - {end}]\n\n"
        f"{text.strip()}\n"
    )
    with path.open("a", encoding="utf-8") as f:
        f.write(block)


def finalize_summary(*, path: Path, summary_text: str) -> None:
    content = path.read_text(encoding="utf-8")
    if "## Summary" not in content:
        return
    content = content.replace("## Summary\n\nTBD", f"## Summary\n\n{summary_text.strip()}")
    path.write_text(content, encoding="utf-8")


def _format_ms(ms: int) -> str:
    total_seconds = ms // 1000
    h = total_seconds // 3600
    m = (total_seconds % 3600) // 60
    s = total_seconds % 60
    return f"{h:02d}:{m:02d}:{s:02d}"

