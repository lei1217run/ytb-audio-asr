from __future__ import annotations

from pathlib import Path

import respx
from httpx import Response
from pydantic import SecretStr

from ytb_audio_asr.config import ProviderConfig
from ytb_audio_asr.services.transcriber import transcribe_audio_segment


@respx.mock
def test_transcriber_uses_configured_path_and_response_format(tmp_path: Path) -> None:
    audio = tmp_path / "seg.mp3"
    audio.write_bytes(b"fake")

    provider = ProviderConfig(
        base_url="https://api.example.com/v1",
        api_key=SecretStr("k"),
        model="m",
        audio_transcriptions_path="/audio/transcriptions",
        audio_response_format="json",
    )

    route = respx.post("https://api.example.com/v1/audio/transcriptions").mock(
        return_value=Response(200, json={"text": "ok"})
    )

    assert transcribe_audio_segment(audio_path=audio, provider=provider, language=None) == "ok"
    assert route.called

