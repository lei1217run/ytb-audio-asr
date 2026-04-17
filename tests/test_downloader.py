from __future__ import annotations

import json
import subprocess
from typing import Any

import pytest

from ytb_audio_asr.exceptions import DownloadFailed
from ytb_audio_asr.services.downloader import fetch_video_info


def test_fetch_video_info_applies_network_switches(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[list[str]] = []

    def fake_run(cmd: list[str], **_: Any) -> subprocess.CompletedProcess[str]:
        calls.append(cmd)
        payload = {"id": "abc123xyz", "title": "t", "channel": "c", "duration": 1}
        return subprocess.CompletedProcess(cmd, 0, stdout=json.dumps(payload), stderr="")

    monkeypatch.setattr(subprocess, "run", fake_run)

    video = fetch_video_info(
        url="https://www.youtube.com/watch?v=abc123xyz",
        proxy="http://127.0.0.1:8080",
        insecure=True,
        force_ipv4=True,
    )

    assert video.video_id == "abc123xyz"
    cmd = calls[0]
    assert cmd[0] == "yt-dlp"
    assert "--no-check-certificate" in cmd
    assert "--force-ipv4" in cmd
    assert "--proxy" in cmd
    assert "http://127.0.0.1:8080" in cmd


def test_fetch_video_info_ssl_error_has_actionable_suggestion(monkeypatch: pytest.MonkeyPatch) -> None:
    def fake_run(cmd: list[str], **_: Any) -> subprocess.CompletedProcess[str]:
        return subprocess.CompletedProcess(
            cmd,
            1,
            stdout="",
            stderr="[SSL: UNEXPECTED_EOF_WHILE_READING] EOF occurred in violation of protocol (_ssl.c:1010)",
        )

    monkeypatch.setattr(subprocess, "run", fake_run)

    with pytest.raises(DownloadFailed) as ei:
        fetch_video_info(url="https://www.youtube.com/watch?v=abc123xyz")

    assert ei.value.payload.suggestion is not None
    assert "download.force_ipv4" in ei.value.payload.suggestion
    assert "download.insecure" in ei.value.payload.suggestion

