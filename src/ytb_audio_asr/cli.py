from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path
from typing import Annotated

import typer
from tenacity import RetryError

from ytb_audio_asr.config import load_config
from ytb_audio_asr.exceptions import (
    DependencyMissing,
    YtbAudioAsrError,
)
from ytb_audio_asr.logging import configure_logging, get_logger
from ytb_audio_asr.models.job import JobStage, JobState
from ytb_audio_asr.models.result import TranscribeResult
from ytb_audio_asr.services import audio_processor, downloader, markdown_writer, transcriber
from ytb_audio_asr.services.cache_manager import (
    delete_cache_items,
    human_bytes,
    list_cache_entries,
    plan_cache_clean,
)
from ytb_audio_asr.sandbox import maybe_reexec_in_sandbox
from ytb_audio_asr.storage.paths import Paths
from ytb_audio_asr.storage.state_store import StateStore
from ytb_audio_asr.utils.time import utc_compact_date, utc_now
from ytb_audio_asr.utils.parse import parse_duration
from ytb_audio_asr.utils.validators import extract_youtube_video_id, normalize_url


app = typer.Typer(add_completion=False, no_args_is_help=True)
cache_app = typer.Typer(no_args_is_help=True)
job_app = typer.Typer(no_args_is_help=True)
app.add_typer(cache_app, name="cache")
app.add_typer(job_app, name="job")


def _run_check(cmd: list[str]) -> None:
    try:
        proc = subprocess.run(cmd, check=False, text=True, capture_output=True)
    except FileNotFoundError as e:
        raise DependencyMissing(
            f"missing dependency: {cmd[0]}",
            suggestion=f"install `{cmd[0]}` and ensure it is in PATH",
        ) from e

    if proc.returncode != 0:
        raise DependencyMissing(
            f"missing dependency: {cmd[0]}",
            suggestion=f"install `{cmd[0]}` and ensure it is in PATH",
        )


@app.command()
def doctor(
    config: Annotated[Path | None, typer.Option("--config")] = None,
    sandbox: Annotated[bool | None, typer.Option("--sandbox/--no-sandbox")] = None,
    sandbox_provider: Annotated[str | None, typer.Option("--sandbox-provider")] = None,
    sandbox_venv_dir: Annotated[Path | None, typer.Option("--sandbox-venv-dir")] = None,
    sandbox_env_prefix: Annotated[list[str] | None, typer.Option("--sandbox-env-prefix")] = None,
) -> None:
    exit_code = maybe_reexec_in_sandbox(
        argv=sys.argv[1:],
        config_path=config,
        cli_enabled=sandbox,
        cli_provider=sandbox_provider,
        cli_venv_dir=sandbox_venv_dir,
        cli_env_prefixes=sandbox_env_prefix,
    )
    if exit_code is not None:
        raise typer.Exit(exit_code)

    _run_check(["ffmpeg", "-version"])
    _run_check(["ffprobe", "-version"])
    _run_check(["yt-dlp", "--version"])

    cfg = load_config(
        config_path=config,
        cli_provider={},
        cli_download={},
        cli_runtime={},
        cli_transcribe={},
    )
    configure_logging(cfg.runtime.log_format)
    log = get_logger(__name__)

    log.info(
        "doctor.ok",
        provider=cfg.provider.name,
        base_url=cfg.provider.base_url,
        model=cfg.provider.model,
    )


@app.command()
def transcribe(
    url: str,
    output_dir: Annotated[Path | None, typer.Option("--output-dir")] = None,
    provider: Annotated[str | None, typer.Option("--provider")] = None,
    base_url: Annotated[str | None, typer.Option("--base-url")] = None,
    api_key: Annotated[str | None, typer.Option("--api-key")] = None,
    model: Annotated[str | None, typer.Option("--model")] = None,
    language: Annotated[str | None, typer.Option("--language")] = None,
    config: Annotated[Path | None, typer.Option("--config")] = None,
    summary: Annotated[bool, typer.Option("--summary/--no-summary")] = False,
    keep_audio: Annotated[bool, typer.Option("--keep-audio/--no-keep-audio")] = False,
    force: Annotated[bool, typer.Option("--force")] = False,
    resume: Annotated[bool, typer.Option("--resume")] = False,
    download_proxy: Annotated[str | None, typer.Option("--download-proxy")] = None,
    download_insecure: Annotated[bool | None, typer.Option("--download-insecure/--no-download-insecure")] = None,
    download_force_ipv4: Annotated[bool | None, typer.Option("--download-force-ipv4/--no-download-force-ipv4")] = None,
    json_out: Annotated[bool, typer.Option("--json")] = False,
    log_format: Annotated[str | None, typer.Option("--log-format")] = None,
    sandbox: Annotated[bool | None, typer.Option("--sandbox/--no-sandbox")] = None,
    sandbox_provider: Annotated[str | None, typer.Option("--sandbox-provider")] = None,
    sandbox_venv_dir: Annotated[Path | None, typer.Option("--sandbox-venv-dir")] = None,
    sandbox_env_prefix: Annotated[list[str] | None, typer.Option("--sandbox-env-prefix")] = None,
) -> None:
    exit_code = maybe_reexec_in_sandbox(
        argv=sys.argv[1:],
        config_path=config,
        cli_enabled=sandbox,
        cli_provider=sandbox_provider,
        cli_venv_dir=sandbox_venv_dir,
        cli_env_prefixes=sandbox_env_prefix,
    )
    if exit_code is not None:
        raise typer.Exit(exit_code)

    url = normalize_url(url)
    if provider is not None and provider != "openai":
        raise typer.BadParameter("--provider currently only supports 'openai'")

    video_id = extract_youtube_video_id(url)

    cfg = load_config(
        config_path=config,
        cli_provider={
            "name": provider,
            "base_url": base_url,
            "api_key": api_key,
            "model": model,
        },
        cli_download={
            "proxy": download_proxy,
            "insecure": download_insecure,
            "force_ipv4": download_force_ipv4,
        },
        cli_runtime={
            "output_dir": output_dir,
            "keep_audio": keep_audio,
            "log_format": log_format,
        },
        cli_transcribe={
            "language": language,
            "summary": summary,
            "resume": resume,
            "force": force,
        },
    )
    configure_logging(cfg.runtime.log_format)
    log = get_logger(__name__)

    log.info(
        "transcribe.start",
        url=url,
        video_id=video_id,
        resume=cfg.transcribe.resume,
        force=cfg.transcribe.force,
        chunk_seconds=cfg.transcribe.chunk_seconds,
        download_proxy=cfg.download.proxy,
        download_force_ipv4=cfg.download.force_ipv4,
        download_insecure=cfg.download.insecure,
    )

    paths = Paths(output_dir=cfg.runtime.output_dir)
    paths.ensure_dirs()
    store = StateStore(paths.jobs_dir)

    job_id = f"job_{utc_compact_date(utc_now())}_{video_id}"
    state_path = store.path_for(job_id)
    if resume and state_path.exists():
        state = store.load(job_id)
        log.info("job.resume", job_id=job_id, stage=state.stage, segments_completed=state.segments_completed)
    else:
        state = JobState(
            job_id=job_id,
            video_id=video_id,
            status="running",
            stage=JobStage.queued,
            created_at=utc_now(),
            updated_at=utc_now(),
        )
        store.save(state)
        log.info("job.stage", job_id=job_id, video_id=video_id, stage=state.stage)

    log.info("downloading.info.start", url=url)
    video = downloader.fetch_video_info(
        url=url,
        proxy=cfg.download.proxy,
        insecure=cfg.download.insecure,
        force_ipv4=cfg.download.force_ipv4,
    )
    log.info("downloading.info.done", title=video.title, channel=video.channel, duration=video.duration_seconds)

    state.stage = JobStage.downloading
    state.updated_at = utc_now()
    store.save(state)
    log.info("job.stage", job_id=job_id, video_id=video_id, stage=state.stage)

    log.info("downloading.audio.start", video_id=video.video_id)

    raw_audio = downloader.download_audio(
        url=url,
        video_id=video.video_id,
        out_dir=paths.cache_audio_raw_dir,
        force=cfg.transcribe.force,
        proxy=cfg.download.proxy,
        insecure=cfg.download.insecure,
        force_ipv4=cfg.download.force_ipv4,
    )
    log.info("downloading.audio.done", path=str(raw_audio))
    state.audio_path = raw_audio
    store.save(state)

    state.stage = JobStage.processing_audio
    state.updated_at = utc_now()
    store.save(state)
    log.info("job.stage", job_id=job_id, video_id=video_id, stage=state.stage)

    log.info("audio.convert.start", input=str(raw_audio))

    processed_audio = audio_processor.convert_to_mp3(
        input_path=raw_audio,
        output_path=paths.cache_audio_processed_dir / f"{video.video_id}.mp3",
        force=cfg.transcribe.force,
    )
    log.info("audio.convert.done", path=str(processed_audio))

    log.info("audio.segment.start", chunk_seconds=cfg.transcribe.chunk_seconds)
    segments_dir = paths.cache_segments_dir / job_id
    segments = audio_processor.segment_audio(
        input_path=processed_audio,
        segments_dir=segments_dir,
        chunk_seconds=cfg.transcribe.chunk_seconds,
        force=cfg.transcribe.force,
    )
    state.segments_total = len(segments)
    store.save(state)
    log.info("audio.segment.done", segments_total=len(segments), dir=str(segments_dir))

    state.stage = JobStage.assembling_markdown
    state.updated_at = utc_now()
    markdown_path = paths.output_dir / f"{video.video_id}.md"
    state.output_markdown_path = markdown_path
    store.save(state)
    log.info("job.stage", job_id=job_id, video_id=video_id, stage=state.stage)
    if not markdown_path.exists() or cfg.transcribe.force:
        log.info("markdown.init", path=str(markdown_path))
        markdown_writer.init_markdown(
            path=markdown_path,
            video=video,
            model=cfg.provider.model,
            summary=cfg.transcribe.summary,
        )

    state.stage = JobStage.transcribing
    state.updated_at = utc_now()
    store.save(state)
    log.info("job.stage", job_id=job_id, video_id=video_id, stage=state.stage)

    log.info("transcribe.segments.start", total=len(segments))

    transcript_acc: list[str] = []
    for i, seg_path in enumerate(segments, start=1):
        seg_id = seg_path.stem
        if resume and seg_id in state.completed_segment_ids:
            continue

        start_ms = (i - 1) * cfg.transcribe.chunk_seconds * 1000
        end_ms = i * cfg.transcribe.chunk_seconds * 1000
        log.info("transcribe.segment.start", segment=seg_id, index=i, total=len(segments))
        text = transcriber.transcribe_audio_segment(
            audio_path=seg_path,
            provider=cfg.provider,
            language=cfg.transcribe.language,
        )
        transcript_acc.append(text)
        markdown_writer.append_segment(
            path=markdown_path,
            index=i,
            start_ms=start_ms,
            end_ms=end_ms,
            text=text,
        )

        state.segments_completed += 1
        state.completed_segment_ids.append(seg_id)
        state.updated_at = utc_now()
        store.save(state)

        log.info(
            "transcribe.segment.done",
            segment=seg_id,
            index=i,
            total=len(segments),
            segments_completed=state.segments_completed,
        )

    if cfg.transcribe.summary:
        log.info("summary.start")
        naive = "\n".join("\n".join(transcript_acc).splitlines()[:8]).strip()
        if not naive:
            naive = "(empty transcript)"
        markdown_writer.finalize_summary(path=markdown_path, summary_text=naive)
        log.info("summary.done")

    state.stage = JobStage.completed
    state.status = "completed"
    state.updated_at = utc_now()
    store.save(state)
    log.info("job.stage", job_id=job_id, video_id=video_id, stage=state.stage)

    log.info("transcribe.done", markdown_path=str(markdown_path), segments_total=len(segments))

    if not cfg.runtime.keep_audio:
        try:
            raw_audio.unlink(missing_ok=True)
            processed_audio.unlink(missing_ok=True)
        except OSError:
            pass

    result = TranscribeResult(
        job_id=job_id,
        video_id=video.video_id,
        status="completed",
        markdown_path=str(markdown_path),
        cache_hit=False,
        duration_seconds=video.duration_seconds,
        segments_total=len(segments),
        provider="openai-compatible",
        model=cfg.provider.model,
    )

    if json_out:
        typer.echo(json.dumps(result.model_dump(), ensure_ascii=False))
    else:
        typer.echo(str(markdown_path))


@cache_app.command("list")
def cache_list(
    config: Annotated[Path | None, typer.Option("--config")] = None,
    sandbox: Annotated[bool | None, typer.Option("--sandbox/--no-sandbox")] = None,
    sandbox_provider: Annotated[str | None, typer.Option("--sandbox-provider")] = None,
    sandbox_venv_dir: Annotated[Path | None, typer.Option("--sandbox-venv-dir")] = None,
    sandbox_env_prefix: Annotated[list[str] | None, typer.Option("--sandbox-env-prefix")] = None,
) -> None:
    exit_code = maybe_reexec_in_sandbox(
        argv=sys.argv[1:],
        config_path=config,
        cli_enabled=sandbox,
        cli_provider=sandbox_provider,
        cli_venv_dir=sandbox_venv_dir,
        cli_env_prefixes=sandbox_env_prefix,
    )
    if exit_code is not None:
        raise typer.Exit(exit_code)

    paths = Paths()
    paths.ensure_dirs()
    for entry in list_cache_entries(paths.cache_dir):
        typer.echo(f"{entry.path.name}\t{human_bytes(entry.size_bytes)}")


@cache_app.command("clean")
def cache_clean(
    older_than: Annotated[str | None, typer.Option("--older-than")] = None,
    max_size: Annotated[str | None, typer.Option("--max-size")] = None,
    video_id: Annotated[str | None, typer.Option("--video-id")] = None,
    dry_run: Annotated[bool, typer.Option("--dry-run")] = False,
    config: Annotated[Path | None, typer.Option("--config")] = None,
    sandbox: Annotated[bool | None, typer.Option("--sandbox/--no-sandbox")] = None,
    sandbox_provider: Annotated[str | None, typer.Option("--sandbox-provider")] = None,
    sandbox_venv_dir: Annotated[Path | None, typer.Option("--sandbox-venv-dir")] = None,
    sandbox_env_prefix: Annotated[list[str] | None, typer.Option("--sandbox-env-prefix")] = None,
) -> None:
    exit_code = maybe_reexec_in_sandbox(
        argv=sys.argv[1:],
        config_path=config,
        cli_enabled=sandbox,
        cli_provider=sandbox_provider,
        cli_venv_dir=sandbox_venv_dir,
        cli_env_prefixes=sandbox_env_prefix,
    )
    if exit_code is not None:
        raise typer.Exit(exit_code)

    if not older_than and not max_size and not video_id:
        raise typer.BadParameter("at least one of --older-than/--max-size/--video-id is required")

    paths = Paths()
    paths.ensure_dirs()

    try:
        items, bytes_before, bytes_freed = plan_cache_clean(
            cache_dir=paths.cache_dir,
            older_than=older_than,
            max_size=max_size,
            video_id=video_id,
        )
    except ValueError as e:
        raise typer.BadParameter(str(e)) from e

    for item in items:
        action = "would_remove" if dry_run else "remove"
        typer.echo(f"{action}\t{item.path}\t{human_bytes(item.size_bytes)}")

    if not dry_run:
        delete_cache_items(items)

    typer.echo(
        f"summary\titems={len(items)}\tfreed={human_bytes(bytes_freed)}\tbefore={human_bytes(bytes_before)}\tdry_run={dry_run}"
    )


@job_app.command("list")
def job_list(
    config: Annotated[Path | None, typer.Option("--config")] = None,
    sandbox: Annotated[bool | None, typer.Option("--sandbox/--no-sandbox")] = None,
    sandbox_provider: Annotated[str | None, typer.Option("--sandbox-provider")] = None,
    sandbox_venv_dir: Annotated[Path | None, typer.Option("--sandbox-venv-dir")] = None,
    sandbox_env_prefix: Annotated[list[str] | None, typer.Option("--sandbox-env-prefix")] = None,
) -> None:
    exit_code = maybe_reexec_in_sandbox(
        argv=sys.argv[1:],
        config_path=config,
        cli_enabled=sandbox,
        cli_provider=sandbox_provider,
        cli_venv_dir=sandbox_venv_dir,
        cli_env_prefixes=sandbox_env_prefix,
    )
    if exit_code is not None:
        raise typer.Exit(exit_code)

    paths = Paths()
    paths.ensure_dirs()
    store = StateStore(paths.jobs_dir)
    for job_id in store.list_job_ids():
        state = store.load(job_id)
        typer.echo(f"{job_id}\t{state.stage}\t{state.segments_completed}/{state.segments_total or 0}")


@job_app.command("cleanup")
def job_cleanup(
    status: Annotated[str | None, typer.Option("--status")] = None,
    older_than: Annotated[str | None, typer.Option("--older-than")] = None,
    dry_run: Annotated[bool, typer.Option("--dry-run")] = False,
    config: Annotated[Path | None, typer.Option("--config")] = None,
    sandbox: Annotated[bool | None, typer.Option("--sandbox/--no-sandbox")] = None,
    sandbox_provider: Annotated[str | None, typer.Option("--sandbox-provider")] = None,
    sandbox_venv_dir: Annotated[Path | None, typer.Option("--sandbox-venv-dir")] = None,
    sandbox_env_prefix: Annotated[list[str] | None, typer.Option("--sandbox-env-prefix")] = None,
) -> None:
    exit_code = maybe_reexec_in_sandbox(
        argv=sys.argv[1:],
        config_path=config,
        cli_enabled=sandbox,
        cli_provider=sandbox_provider,
        cli_venv_dir=sandbox_venv_dir,
        cli_env_prefixes=sandbox_env_prefix,
    )
    if exit_code is not None:
        raise typer.Exit(exit_code)

    if not status and not older_than:
        raise typer.BadParameter("at least one of --status/--older-than is required")

    delta_seconds: float | None = None
    if older_than:
        try:
            delta_seconds = parse_duration(older_than).total_seconds()
        except ValueError as e:
            raise typer.BadParameter(str(e)) from e

    paths = Paths()
    paths.ensure_dirs()
    store = StateStore(paths.jobs_dir)

    removed = 0
    kept = 0

    for job_id in store.list_job_ids():
        try:
            state = store.load(job_id)
        except Exception:
            continue

        if status and state.status != status:
            kept += 1
            continue

        if delta_seconds is not None:
            updated_ts = state.updated_at.timestamp()
            if (time.time() - updated_ts) < delta_seconds:
                kept += 1
                continue

        action = "would_remove" if dry_run else "remove"
        typer.echo(f"{action}\t{job_id}\tstatus={state.status}\tstage={state.stage}")
        if not dry_run:
            if store.delete(job_id):
                removed += 1
            else:
                kept += 1
        else:
            removed += 1

    typer.echo(f"summary\tremoved={removed}\tkept={kept}\tdry_run={dry_run}")


def _main() -> None:
    try:
        app()
    except RetryError as e:
        last_exc = None
        try:
            last_exc = e.last_attempt.exception()
        except Exception:  # noqa: BLE001
            last_exc = None

        if isinstance(last_exc, YtbAudioAsrError):
            typer.echo(json.dumps(last_exc.payload.to_dict(), ensure_ascii=False), err=True)
            raise SystemExit(last_exc.payload.error_code)

        typer.echo(
            json.dumps(
                {
                    "error_code": 5,
                    "error_type": "ModelCallFailed",
                    "stage": "transcribing",
                    "message": str(last_exc) if last_exc else str(e),
                    "retryable": True,
                    "suggestion": "check provider base_url/model and response body in logs",
                },
                ensure_ascii=False,
            ),
            err=True,
        )
        raise SystemExit(5)
    except YtbAudioAsrError as e:
        typer.echo(json.dumps(e.payload.to_dict(), ensure_ascii=False), err=True)
        raise SystemExit(e.payload.error_code)
    except typer.Exit:
        raise
    except Exception as e:  # noqa: BLE001
        typer.echo(
            json.dumps(
                {
                    "error_code": 1,
                    "error_type": e.__class__.__name__,
                    "stage": "unknown",
                    "message": str(e),
                    "retryable": False,
                    "suggestion": None,
                },
                ensure_ascii=False,
            ),
            err=True,
        )
        raise SystemExit(1)


if __name__ == "__main__":
    _main()


def main() -> None:
    _main()
