from __future__ import annotations

import shutil
import time
from dataclasses import dataclass
from datetime import timedelta
from pathlib import Path

from ytb_audio_asr.utils.parse import parse_duration, parse_size_bytes


def _dir_size_bytes(path: Path) -> int:
    total = 0
    for p in path.rglob("*"):
        if p.is_file():
            total += p.stat().st_size
    return total


def human_bytes(n: int) -> str:
    units = ["B", "KB", "MB", "GB", "TB"]
    value = float(n)
    idx = 0
    while value >= 1024 and idx < len(units) - 1:
        value /= 1024
        idx += 1
    if idx == 0:
        return f"{int(value)}{units[idx]}"
    return f"{value:.1f}{units[idx]}"


@dataclass(frozen=True)
class CacheEntry:
    path: Path
    size_bytes: int


@dataclass(frozen=True)
class CacheItem:
    path: Path
    size_bytes: int
    mtime: float


def list_cache_entries(cache_dir: Path) -> list[CacheEntry]:
    if not cache_dir.exists():
        return []
    entries: list[CacheEntry] = []
    for p in sorted(cache_dir.iterdir()):
        if p.is_dir():
            entries.append(CacheEntry(path=p, size_bytes=_dir_size_bytes(p)))
        elif p.is_file():
            entries.append(CacheEntry(path=p, size_bytes=p.stat().st_size))
    return entries


def _collect_cache_items(cache_dir: Path) -> list[CacheItem]:
    if not cache_dir.exists():
        return []

    items: list[CacheItem] = []

    known_files_dirs = {
        "audio_raw": "files",
        "audio": "files",
        "transcripts": "files",
        "segments": "dirs",
    }

    for child in sorted(cache_dir.iterdir()):
        if child.is_dir() and child.name in known_files_dirs:
            mode = known_files_dirs[child.name]
            if mode == "files":
                for p in sorted(child.iterdir()):
                    if p.is_file():
                        st = p.stat()
                        items.append(CacheItem(path=p, size_bytes=st.st_size, mtime=st.st_mtime))
            elif mode == "dirs":
                for p in sorted(child.iterdir()):
                    if p.is_dir():
                        st = p.stat()
                        items.append(CacheItem(path=p, size_bytes=_dir_size_bytes(p), mtime=st.st_mtime))
            continue

        if child.is_file():
            st = child.stat()
            items.append(CacheItem(path=child, size_bytes=st.st_size, mtime=st.st_mtime))
        elif child.is_dir():
            st = child.stat()
            items.append(CacheItem(path=child, size_bytes=_dir_size_bytes(child), mtime=st.st_mtime))

    return items


def _matches_video_id(path: Path, video_id: str) -> bool:
    if not video_id:
        return True
    name = path.name
    if path.is_file():
        return path.stem == video_id or video_id in name
    return name.endswith(f"_{video_id}") or video_id in name


def plan_cache_clean(
    *,
    cache_dir: Path,
    older_than: str | None = None,
    max_size: str | None = None,
    video_id: str | None = None,
) -> tuple[list[CacheItem], int, int]:
    items = _collect_cache_items(cache_dir)
    bytes_before = sum(i.size_bytes for i in items)

    pool = [i for i in items if _matches_video_id(i.path, video_id or "")]

    selected: list[CacheItem] = []
    selected_paths: set[Path] = set()

    if older_than:
        delta: timedelta = parse_duration(older_than)
        cutoff = time.time() - delta.total_seconds()
        for i in pool:
            if i.mtime < cutoff:
                selected.append(i)
                selected_paths.add(i.path)

    remaining = [i for i in items if i.path not in selected_paths]
    bytes_after = sum(i.size_bytes for i in remaining)

    if max_size:
        target_bytes = parse_size_bytes(max_size)
        if bytes_after > target_bytes:
            candidates = [i for i in pool if i.path not in selected_paths]
            candidates.sort(key=lambda x: x.mtime)
            for i in candidates:
                if bytes_after <= target_bytes:
                    break
                selected.append(i)
                selected_paths.add(i.path)
                bytes_after -= i.size_bytes

    selected.sort(key=lambda x: (x.mtime, str(x.path)))
    bytes_freed = sum(i.size_bytes for i in selected)
    return selected, bytes_before, bytes_freed


def delete_cache_items(items: list[CacheItem]) -> None:
    for item in items:
        p = item.path
        if not p.exists():
            continue
        if p.is_dir():
            shutil.rmtree(p, ignore_errors=True)
        else:
            try:
                p.unlink(missing_ok=True)
            except OSError:
                pass
