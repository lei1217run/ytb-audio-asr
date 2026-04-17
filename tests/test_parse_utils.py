from datetime import timedelta

import pytest

from ytb_audio_asr.utils.parse import parse_duration, parse_size_bytes


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("15s", timedelta(seconds=15)),
        ("30m", timedelta(minutes=30)),
        ("12h", timedelta(hours=12)),
        ("7d", timedelta(days=7)),
        ("2w", timedelta(weeks=2)),
    ],
)
def test_parse_duration(raw: str, expected: timedelta) -> None:
    assert parse_duration(raw) == expected


@pytest.mark.parametrize("raw", ["", "7", "1y", "abc", "7dd"])
def test_parse_duration_rejects_invalid(raw: str) -> None:
    with pytest.raises(ValueError):
        parse_duration(raw)


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("1b", 1),
        ("1024", 1024),
        ("1k", 1024),
        ("1kb", 1024),
        ("1m", 1024**2),
        ("1g", 1024**3),
        ("1.5gb", int(1.5 * 1024**3)),
    ],
)
def test_parse_size_bytes(raw: str, expected: int) -> None:
    assert parse_size_bytes(raw) == expected


@pytest.mark.parametrize("raw", ["", "-1", "10bb", "2gg", "abc"])
def test_parse_size_bytes_rejects_invalid(raw: str) -> None:
    with pytest.raises(ValueError):
        parse_size_bytes(raw)
