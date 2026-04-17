import pytest

from ytb_audio_asr.utils.validators import extract_youtube_video_id, normalize_url


@pytest.mark.parametrize(
    ("url", "video_id"),
    [
        ("https://www.youtube.com/watch?v=abc123xyz", "abc123xyz"),
        ("https://youtu.be/abc123xyz", "abc123xyz"),
        ("https://www.youtube.com/shorts/abc123xyz", "abc123xyz"),
    ],
)
def test_extract_youtube_video_id(url: str, video_id: str) -> None:
    assert extract_youtube_video_id(url) == video_id


def test_extract_youtube_video_id_rejects_non_youtube() -> None:
    with pytest.raises(Exception):
        extract_youtube_video_id("https://example.com/watch?v=abc")


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        (" `https://www.youtube.com/watch?v=abc123xyz` ", "https://www.youtube.com/watch?v=abc123xyz"),
        ("\"https://youtu.be/abc123xyz\"", "https://youtu.be/abc123xyz"),
        ("'https://www.youtube.com/shorts/abc123xyz'", "https://www.youtube.com/shorts/abc123xyz"),
    ],
)
def test_normalize_url(raw: str, expected: str) -> None:
    assert normalize_url(raw) == expected
