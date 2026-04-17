from __future__ import annotations

import json
import subprocess
from pathlib import Path

from ytb_audio_asr.exceptions import AudioProcessingFailed
from ytb_audio_asr.models.media import AudioMetadata


def _run(cmd: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(cmd, check=False, text=True, capture_output=True)


def probe_audio(path: Path) -> AudioMetadata:
    proc = _run(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration,size,bit_rate",
            "-show_entries",
            "stream=channels",
            "-of",
            "json",
            str(path),
        ]
    )
    if proc.returncode != 0:
        raise AudioProcessingFailed(f"ffprobe failed: {proc.stderr.strip()}")

    data = json.loads(proc.stdout)
    fmt = data.get("format") or {}
    streams = data.get("streams") or []
    channels = None
    if streams:
        channels = streams[0].get("channels")

    duration = fmt.get("duration")
    size = fmt.get("size")
    bit_rate = fmt.get("bit_rate")

    return AudioMetadata(
        duration_seconds=float(duration) if duration is not None else None,
        size_bytes=int(size) if size is not None else None,
        bit_rate=int(bit_rate) if bit_rate is not None else None,
        channels=int(channels) if channels is not None else None,
    )


def convert_to_mp3(*, input_path: Path, output_path: Path, force: bool) -> Path:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    if output_path.exists() and not force:
        return output_path

    proc = _run(
        [
            "ffmpeg",
            "-y",
            "-i",
            str(input_path),
            "-vn",
            "-ac",
            "1",
            "-ar",
            "16000",
            "-b:a",
            "64k",
            str(output_path),
        ]
    )
    if proc.returncode != 0:
        raise AudioProcessingFailed(f"ffmpeg convert failed: {proc.stderr.strip()}")
    return output_path


def segment_audio(
    *,
    input_path: Path,
    segments_dir: Path,
    chunk_seconds: int,
    force: bool,
) -> list[Path]:
    segments_dir.mkdir(parents=True, exist_ok=True)
    existing = sorted(segments_dir.glob("seg_*.mp3"))
    if existing and not force:
        return existing

    for p in existing:
        p.unlink()

    template = str(segments_dir / "seg_%04d.mp3")
    proc = _run(
        [
            "ffmpeg",
            "-y",
            "-i",
            str(input_path),
            "-f",
            "segment",
            "-segment_time",
            str(chunk_seconds),
            "-reset_timestamps",
            "1",
            "-c",
            "copy",
            template,
        ]
    )
    if proc.returncode != 0:
        raise AudioProcessingFailed(f"ffmpeg segment failed: {proc.stderr.strip()}")

    files = sorted(segments_dir.glob("seg_*.mp3"))
    if not files:
        raise AudioProcessingFailed("ffmpeg segmentation produced no segments")
    return files

