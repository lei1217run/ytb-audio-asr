from __future__ import annotations

import re
from datetime import timedelta


_DURATION_RE = re.compile(r"^(?P<value>\d+)\s*(?P<unit>[smhdw])$", re.IGNORECASE)
_SIZE_RE = re.compile(r"^(?P<value>\d+(?:\.\d+)?)\s*(?P<unit>b|kb|mb|gb|tb|pb|k|m|g|t|p)?$", re.IGNORECASE)


def parse_duration(value: str) -> timedelta:
    s = (value or "").strip()
    m = _DURATION_RE.match(s)
    if not m:
        raise ValueError("invalid duration format, expected like 7d/12h/30m/15s")

    n = int(m.group("value"))
    unit = m.group("unit").lower()

    if unit == "s":
        return timedelta(seconds=n)
    if unit == "m":
        return timedelta(minutes=n)
    if unit == "h":
        return timedelta(hours=n)
    if unit == "d":
        return timedelta(days=n)
    if unit == "w":
        return timedelta(weeks=n)
    raise ValueError("invalid duration unit")


def parse_size_bytes(value: str) -> int:
    s = (value or "").strip()
    m = _SIZE_RE.match(s)
    if not m:
        raise ValueError("invalid size format, expected like 500MB/2GB/100k")

    number = float(m.group("value"))
    unit = (m.group("unit") or "b").lower()
    if unit in {"b"}:
        mult = 1
    elif unit in {"k", "kb"}:
        mult = 1024
    elif unit in {"m", "mb"}:
        mult = 1024**2
    elif unit in {"g", "gb"}:
        mult = 1024**3
    elif unit in {"t", "tb"}:
        mult = 1024**4
    elif unit in {"p", "pb"}:
        mult = 1024**5
    else:
        raise ValueError("invalid size unit")

    n = int(number * mult)
    if n < 0:
        raise ValueError("size must be non-negative")
    return n
