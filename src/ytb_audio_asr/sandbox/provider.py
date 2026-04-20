from __future__ import annotations

from typing import Protocol

from ytb_audio_asr.exceptions import ValidationError
from ytb_audio_asr.sandbox.config import SandboxConfig
from ytb_audio_asr.sandbox.local import run_in_local_sandbox


class SandboxProvider(Protocol):
    def run(self, *, cfg: SandboxConfig, argv: list[str]) -> int: ...


class LocalSandboxProvider:
    def run(self, *, cfg: SandboxConfig, argv: list[str]) -> int:
        return run_in_local_sandbox(cfg=cfg, argv=argv)


def get_provider(cfg: SandboxConfig) -> SandboxProvider:
    if cfg.provider == "local":
        return LocalSandboxProvider()
    raise ValidationError(
        f"sandbox.provider '{cfg.provider}' is not supported in this version",
        suggestion="use --sandbox-provider local (docker is planned but not implemented)",
    )

