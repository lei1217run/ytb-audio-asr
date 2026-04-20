from __future__ import annotations

from pathlib import Path

from ytb_audio_asr.sandbox.argv import strip_sandbox_args
from ytb_audio_asr.sandbox.config import in_sandbox, load_sandbox_config
from ytb_audio_asr.sandbox.provider import get_provider


def maybe_reexec_in_sandbox(
    *,
    argv: list[str],
    config_path: Path | None,
    cli_enabled: bool | None,
    cli_provider: str | None,
    cli_venv_dir: Path | None,
    cli_env_prefixes: list[str] | None,
) -> int | None:
    if in_sandbox():
        return None

    cfg = load_sandbox_config(
        config_path=config_path,
        cli_enabled=cli_enabled,
        cli_provider=cli_provider,
        cli_venv_dir=cli_venv_dir,
        cli_env_prefixes=cli_env_prefixes,
    )

    if not cfg.enabled:
        return None

    inner_argv = strip_sandbox_args(argv)
    provider = get_provider(cfg)
    return provider.run(cfg=cfg, argv=inner_argv)

