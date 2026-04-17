from __future__ import annotations

from datetime import UTC, datetime


def utc_now() -> datetime:
    return datetime.now(UTC)


def utc_compact_date(dt: datetime) -> str:
    return dt.astimezone(UTC).strftime("%Y%m%d")

