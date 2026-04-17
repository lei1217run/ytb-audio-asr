from __future__ import annotations

import json
import subprocess
from pathlib import Path

from ytb_audio_asr.exceptions import DownloadFailed
from ytb_audio_asr.models.media import VideoRef


def _run(cmd: list[str]) -> subprocess.CompletedProcess[str]:
    try:
        return subprocess.run(cmd, check=False, text=True, capture_output=True)
    except FileNotFoundError as e:
        raise DownloadFailed(
            "yt-dlp not found",
            suggestion="install `yt-dlp` and ensure it is in PATH",
        ) from e


def _ssl_hint(stderr: str) -> str | None:
    s = stderr.lower()
    if "ssl" not in s:
        return None
    if "unexpected_eof_while_reading" in s or "eof occurred in violation of protocol" in s:
        return (
            "possible TLS/proxy issue. try: update yt-dlp; set download.proxy (or YTDLP_PROXY); "
            "or enable download.force_ipv4; if acceptable, enable download.insecure"
        )
    if "certificate_verify_failed" in s:
        return "certificate verify failed. check system CA, proxy interception, or enable download.insecure (not recommended)"
    return "SSL error. check network/proxy/certificates, or try enable download.force_ipv4"


def _proxy_hint(stderr: str) -> str | None:
    s = stderr.lower()
    if "to use an https proxy" in s and ("requests" in s or "curl_cffi" in s):
        return "your proxy is configured as https://. set download.proxy to http://HOST:PORT (common for local proxies), or install requests/curl_cffi for HTTPS-proxy support"
    return None


def _yt_dlp_cmd(*, proxy: str | None, insecure: bool, force_ipv4: bool) -> list[str]:
    cmd = ["yt-dlp"]
    if insecure:
        cmd.append("--no-check-certificate")
    if force_ipv4:
        cmd.append("--force-ipv4")
    if proxy:
        cmd.extend(["--proxy", proxy])
    return cmd


def fetch_video_info(
    *,
    url: str,
    proxy: str | None = None,
    insecure: bool = False,
    force_ipv4: bool = False,
) -> VideoRef:
    cmd = [*_yt_dlp_cmd(proxy=proxy, insecure=insecure, force_ipv4=force_ipv4), "-J", "--no-playlist", url]
    proc = _run(cmd)
    if proc.returncode != 0:
        hint = _proxy_hint(proc.stderr) or _ssl_hint(proc.stderr)
        raise DownloadFailed(
            f"yt-dlp info failed: {proc.stderr.strip()}",
            suggestion=hint or "check network access and yt-dlp installation",
        )
    data = json.loads(proc.stdout)
    return VideoRef(
        video_id=data.get("id") or "",
        source_url=url,
        title=data.get("title"),
        channel=data.get("channel") or data.get("uploader"),
        duration_seconds=data.get("duration"),
    )


def download_audio(
    *,
    url: str,
    video_id: str,
    out_dir: Path,
    force: bool,
    proxy: str | None = None,
    insecure: bool = False,
    force_ipv4: bool = False,
) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    template = str(out_dir / f"{video_id}.%(ext)s")

    existing = sorted(out_dir.glob(f"{video_id}.*"))
    if existing and not force:
        return existing[0]

    cmd = [
        *_yt_dlp_cmd(proxy=proxy, insecure=insecure, force_ipv4=force_ipv4),
        "-f",
        "bestaudio",
        "--no-playlist",
        "--no-progress",
        "-o",
        template,
        url,
    ]
    proc = _run(cmd)
    if proc.returncode != 0:
        hint = _proxy_hint(proc.stderr) or _ssl_hint(proc.stderr)
        raise DownloadFailed(
            f"yt-dlp download failed: {proc.stderr.strip()}",
            suggestion=hint or "try rerun with --force or update yt-dlp",
        )

    files = sorted(out_dir.glob(f"{video_id}.*"))
    if not files:
        raise DownloadFailed("yt-dlp reported success but no audio file produced")
    return files[0]
