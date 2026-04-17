from __future__ import annotations

import re
from urllib.parse import parse_qs, urlparse

from ytb_audio_asr.exceptions import ValidationError


_VIDEO_ID_RE = re.compile(r"^[a-zA-Z0-9_-]{6,}$")


def normalize_url(url: str) -> str:
    s = url.strip()
    if len(s) >= 2 and s[0] == s[-1] and s[0] in {"'", '"', "`"}:
        s = s[1:-1].strip()
    if s.startswith("`") and s.endswith("`") and len(s) >= 2:
        s = s[1:-1].strip()
    return s


def extract_youtube_video_id(url: str) -> str:
    parsed = urlparse(url)
    host = (parsed.netloc or "").lower()

    if host in {"youtu.be"}:
        video_id = (parsed.path or "").lstrip("/")
    elif host.endswith("youtube.com"):
        qs = parse_qs(parsed.query)
        video_id = (qs.get("v") or [""])[0]
        if not video_id and parsed.path.startswith("/shorts/"):
            video_id = parsed.path.split("/shorts/", 1)[1].split("/", 1)[0]
    else:
        raise ValidationError(
            "url is not a YouTube link",
            suggestion="use https://www.youtube.com/watch?v=... or https://youtu.be/...",
        )

    if not video_id or not _VIDEO_ID_RE.match(video_id):
        raise ValidationError("cannot extract video_id from url")
    return video_id
