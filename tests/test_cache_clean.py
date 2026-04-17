import os
import time
from pathlib import Path

from ytb_audio_asr.services.cache_manager import plan_cache_clean


def _touch(path: Path, *, mtime: float) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("x", encoding="utf-8")
    os.utime(path, (mtime, mtime))


def _mkdir_with_file(path: Path, *, mtime: float) -> None:
    path.mkdir(parents=True, exist_ok=True)
    f = path / "seg_0001.mp3"
    f.write_text("x", encoding="utf-8")
    os.utime(f, (mtime, mtime))
    os.utime(path, (mtime, mtime))


def test_plan_cache_clean_older_than_selects_old_items(tmp_path: Path) -> None:
    now = time.time()
    old = now - 10 * 24 * 3600
    new = now - 1 * 24 * 3600

    cache_dir = tmp_path / "cache"
    _touch(cache_dir / "audio_raw" / "vid1.m4a", mtime=old)
    _touch(cache_dir / "audio" / "vid1.mp3", mtime=new)
    _mkdir_with_file(cache_dir / "segments" / "job_20260416_vid1", mtime=old)

    items, _bytes_before, _bytes_freed = plan_cache_clean(cache_dir=cache_dir, older_than="7d")
    paths = {i.path for i in items}
    assert (cache_dir / "audio_raw" / "vid1.m4a") in paths
    assert (cache_dir / "segments" / "job_20260416_vid1") in paths
    assert (cache_dir / "audio" / "vid1.mp3") not in paths


def test_plan_cache_clean_video_id_filters_items(tmp_path: Path) -> None:
    now = time.time()
    old = now - 10 * 24 * 3600

    cache_dir = tmp_path / "cache"
    _touch(cache_dir / "audio_raw" / "vid1.m4a", mtime=old)
    _touch(cache_dir / "audio_raw" / "vid2.m4a", mtime=old)
    _mkdir_with_file(cache_dir / "segments" / "job_20260416_vid2", mtime=old)

    items, _bytes_before, _bytes_freed = plan_cache_clean(cache_dir=cache_dir, older_than="7d", video_id="vid2")
    paths = {i.path for i in items}
    assert (cache_dir / "audio_raw" / "vid2.m4a") in paths
    assert (cache_dir / "segments" / "job_20260416_vid2") in paths
    assert (cache_dir / "audio_raw" / "vid1.m4a") not in paths
