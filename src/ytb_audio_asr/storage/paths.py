from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from ytb_audio_asr.constants import (
    DEFAULT_CACHE_DIR,
    DEFAULT_DATA_DIR,
    DEFAULT_JOBS_DIR,
    DEFAULT_OUTPUT_DIR,
    DEFAULT_TMP_DIR,
)


@dataclass(frozen=True)
class Paths:
    data_dir: Path = DEFAULT_DATA_DIR
    cache_dir: Path = DEFAULT_CACHE_DIR
    jobs_dir: Path = DEFAULT_JOBS_DIR
    output_dir: Path = DEFAULT_OUTPUT_DIR
    tmp_dir: Path = DEFAULT_TMP_DIR

    @property
    def cache_audio_raw_dir(self) -> Path:
        return self.cache_dir / "audio_raw"

    @property
    def cache_audio_processed_dir(self) -> Path:
        return self.cache_dir / "audio"

    @property
    def cache_segments_dir(self) -> Path:
        return self.cache_dir / "segments"

    @property
    def cache_transcripts_dir(self) -> Path:
        return self.cache_dir / "transcripts"

    def ensure_dirs(self) -> None:
        for p in [
            self.data_dir,
            self.cache_dir,
            self.jobs_dir,
            self.output_dir,
            self.tmp_dir,
            self.cache_audio_raw_dir,
            self.cache_audio_processed_dir,
            self.cache_segments_dir,
            self.cache_transcripts_dir,
        ]:
            p.mkdir(parents=True, exist_ok=True)

