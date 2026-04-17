from __future__ import annotations

from pathlib import Path

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

from ytb_audio_asr.config import ProviderConfig
from ytb_audio_asr.exceptions import ModelCallFailed


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=10))
def transcribe_audio_segment(
    *,
    audio_path: Path,
    provider: ProviderConfig,
    language: str | None,
) -> str:
    path = provider.audio_transcriptions_path.strip() or "/audio/transcriptions"
    if not path.startswith("/"):
        path = "/" + path
    url = provider.base_url.rstrip("/") + path
    headers = {"Authorization": f"Bearer {provider.api_key.get_secret_value()}"}

    with httpx.Client(timeout=60.0) as client:
        try:
            with audio_path.open("rb") as f:
                files = {"file": (audio_path.name, f, "audio/mpeg")}
                data: dict[str, str] = {"model": provider.model}
                if language:
                    data["language"] = language
                if provider.audio_response_format:
                    data["response_format"] = provider.audio_response_format
                resp = client.post(url, headers=headers, data=data, files=files)
        except httpx.HTTPError as e:
            raise ModelCallFailed(f"http error: {e}") from e

    if resp.status_code >= 400:
        raise ModelCallFailed(f"provider error {resp.status_code}: {resp.text[:500]}")

    payload = resp.json()
    text = payload.get("text")
    if not isinstance(text, str) or not text.strip():
        raise ModelCallFailed("provider response missing 'text'")
    return text.strip()
