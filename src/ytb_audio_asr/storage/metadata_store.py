from __future__ import annotations

from pathlib import Path

from ytb_audio_asr.models.media import VideoRef


class MetadataStore:
    def __init__(self, cache_dir: Path) -> None:
        self.cache_dir = cache_dir
        self.video_dir = cache_dir / "video"
        self.video_dir.mkdir(parents=True, exist_ok=True)

    def path_for(self, video_id: str) -> Path:
        return self.video_dir / f"{video_id}.json"

    def save_video(self, video: VideoRef) -> None:
        self.path_for(video.video_id).write_text(video.model_dump_json(indent=2), encoding="utf-8")

    def load_video(self, video_id: str) -> VideoRef | None:
        path = self.path_for(video_id)
        if not path.exists():
            return None
        return VideoRef.model_validate_json(path.read_text(encoding="utf-8"))

