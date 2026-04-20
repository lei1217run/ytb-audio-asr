from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any


SCHEMA: dict[str, Any] = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "title": "ytb-audio-asr-tool-transcribe",
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "url": {"type": "string", "minLength": 1},
        "output_dir": {"type": "string"},
        "language": {"type": ["string", "null"]},
        "summary": {"type": "boolean", "default": False},
        "resume": {"type": "boolean", "default": False},
        "force": {"type": "boolean", "default": False},
        "keep_audio": {"type": "boolean", "default": False},
        "download_proxy": {"type": ["string", "null"]},
        "download_force_ipv4": {"type": ["boolean", "null"]},
        "download_insecure": {"type": ["boolean", "null"]},
        "log_format": {"type": ["string", "null"], "enum": ["text", "json", None]},
        "config_path": {"type": ["string", "null"]},
        "sandbox": {"type": "boolean", "default": False},
        "sandbox_venv_dir": {"type": ["string", "null"]},
        "sandbox_env_prefixes": {"type": "array", "items": {"type": "string"}, "default": []},
    },
    "required": ["url"],
}


@dataclass(frozen=True)
class ToolMeta:
    command: list[str]
    sandbox: dict[str, Any]
    duration_ms: int


def _tool_error(*, exit_code: int, message: str, suggestion: str | None = None) -> dict[str, Any]:
    return {
        "ok": False,
        "exit_code": exit_code,
        "result": None,
        "error": {
            "error_code": exit_code,
            "error_type": "ToolRunnerError",
            "stage": "tool",
            "message": message,
            "retryable": False,
            "suggestion": suggestion,
        },
        "meta": None,
    }


def _read_stdin_json() -> dict[str, Any]:
    raw = sys.stdin.read()
    if not raw.strip():
        raise ValueError("empty stdin")
    data = json.loads(raw)
    if not isinstance(data, dict):
        raise ValueError("stdin must be a JSON object")
    return data


def _validate_input(payload: dict[str, Any]) -> dict[str, Any]:
    allowed = set(SCHEMA["properties"].keys())
    unknown = [k for k in payload.keys() if k not in allowed]
    if unknown:
        raise ValueError(f"unknown fields: {', '.join(unknown)}")

    if "url" not in payload or not isinstance(payload["url"], str) or not payload["url"].strip():
        raise ValueError("missing required field: url")

    out: dict[str, Any] = {}
    out["url"] = payload["url"]

    def opt_str(key: str) -> None:
        if key in payload and payload[key] is not None:
            if not isinstance(payload[key], str):
                raise ValueError(f"field '{key}' must be string")
            out[key] = payload[key]

    def opt_bool(key: str) -> None:
        if key in payload and payload[key] is not None:
            if not isinstance(payload[key], bool):
                raise ValueError(f"field '{key}' must be boolean")
            out[key] = payload[key]

    def opt_bool_or_none(key: str) -> None:
        if key in payload and payload[key] is not None:
            if not isinstance(payload[key], bool):
                raise ValueError(f"field '{key}' must be boolean or null")
            out[key] = payload[key]

    opt_str("output_dir")
    if "language" in payload and payload["language"] is not None:
        if not isinstance(payload["language"], str):
            raise ValueError("field 'language' must be string or null")
        out["language"] = payload["language"]

    opt_bool("summary")
    opt_bool("resume")
    opt_bool("force")
    opt_bool("keep_audio")

    if "download_proxy" in payload and payload["download_proxy"] is not None:
        if not isinstance(payload["download_proxy"], str):
            raise ValueError("field 'download_proxy' must be string or null")
        out["download_proxy"] = payload["download_proxy"]

    opt_bool_or_none("download_force_ipv4")
    opt_bool_or_none("download_insecure")

    if "log_format" in payload and payload["log_format"] is not None:
        if payload["log_format"] not in ("text", "json"):
            raise ValueError("field 'log_format' must be 'text', 'json' or null")
        out["log_format"] = payload["log_format"]

    if "config_path" in payload and payload["config_path"] is not None:
        if not isinstance(payload["config_path"], str):
            raise ValueError("field 'config_path' must be string or null")
        out["config_path"] = payload["config_path"]

    opt_bool("sandbox")
    if "sandbox_venv_dir" in payload and payload["sandbox_venv_dir"] is not None:
        if not isinstance(payload["sandbox_venv_dir"], str):
            raise ValueError("field 'sandbox_venv_dir' must be string or null")
        out["sandbox_venv_dir"] = payload["sandbox_venv_dir"]

    if "sandbox_env_prefixes" in payload and payload["sandbox_env_prefixes"] is not None:
        if not isinstance(payload["sandbox_env_prefixes"], list) or any(
            not isinstance(x, str) for x in payload["sandbox_env_prefixes"]
        ):
            raise ValueError("field 'sandbox_env_prefixes' must be array of strings")
        out["sandbox_env_prefixes"] = payload["sandbox_env_prefixes"]

    return out


def build_transcribe_command(payload: dict[str, Any]) -> tuple[list[str], dict[str, Any]]:
    cmd: list[str] = ["ytb-audio-asr", "transcribe", payload["url"]]

    if "output_dir" in payload:
        cmd += ["--output-dir", payload["output_dir"]]
    if "language" in payload:
        cmd += ["--language", payload["language"]]
    if payload.get("summary") is True:
        cmd.append("--summary")
    if payload.get("resume") is True:
        cmd.append("--resume")
    if payload.get("force") is True:
        cmd.append("--force")
    if payload.get("keep_audio") is True:
        cmd.append("--keep-audio")

    if "download_proxy" in payload:
        cmd += ["--download-proxy", payload["download_proxy"]]
    if "download_force_ipv4" in payload:
        cmd.append("--download-force-ipv4" if payload["download_force_ipv4"] else "--no-download-force-ipv4")
    if "download_insecure" in payload:
        cmd.append("--download-insecure" if payload["download_insecure"] else "--no-download-insecure")

    if "log_format" in payload:
        cmd += ["--log-format", payload["log_format"]]
    if "config_path" in payload:
        cmd += ["--config", payload["config_path"]]

    sandbox_enabled = payload.get("sandbox") is True
    sandbox_meta = {"enabled": sandbox_enabled, "provider": "local", "venv_dir": None}
    if sandbox_enabled:
        cmd.append("--sandbox")
        if "sandbox_venv_dir" in payload:
            cmd += ["--sandbox-venv-dir", payload["sandbox_venv_dir"]]
            sandbox_meta["venv_dir"] = payload["sandbox_venv_dir"]
        for prefix in payload.get("sandbox_env_prefixes") or []:
            cmd += ["--sandbox-env-prefix", prefix]

    cmd.append("--json")
    return cmd, sandbox_meta


def _extract_error_json(stderr_text: str) -> dict[str, Any] | None:
    for line in reversed(stderr_text.splitlines()):
        line = line.strip()
        if not line.startswith("{") or not line.endswith("}"):
            continue
        try:
            obj = json.loads(line)
        except Exception:
            continue
        if isinstance(obj, dict) and "error_code" in obj and "error_type" in obj and "stage" in obj and "message" in obj:
            return obj
    return None


def _run_command(cmd: list[str], *, verbose: bool) -> subprocess.CompletedProcess[str]:
    try:
        proc = subprocess.run(cmd, text=True, capture_output=True, check=False)
        if proc.returncode != 127:
            if verbose and proc.stderr:
                sys.stderr.write(proc.stderr)
                if not proc.stderr.endswith("\n"):
                    sys.stderr.write("\n")
            return proc
    except FileNotFoundError:
        proc = None  # type: ignore[assignment]

    uv_cmd = ["uv", "run", *cmd]
    proc2 = subprocess.run(uv_cmd, text=True, capture_output=True, check=False)
    if verbose and proc2.stderr:
        sys.stderr.write(proc2.stderr)
        if not proc2.stderr.endswith("\n"):
            sys.stderr.write("\n")
    return proc2


def run(payload: dict[str, Any], *, verbose: bool) -> tuple[int, dict[str, Any]]:
    cmd, sandbox_meta = build_transcribe_command(payload)
    started = time.time()
    proc = _run_command(cmd, verbose=verbose)
    duration_ms = int((time.time() - started) * 1000)

    meta = ToolMeta(command=cmd, sandbox=sandbox_meta, duration_ms=duration_ms)

    if proc.returncode == 0:
        try:
            result = json.loads(proc.stdout) if proc.stdout.strip() else {}
        except Exception:
            out = _tool_error(
                exit_code=1,
                message="failed to parse CLI stdout as JSON",
                suggestion="ensure ytb-audio-asr transcribe is invoked with --json and does not print extra text",
            )
            out["meta"] = {"command": meta.command, "sandbox": meta.sandbox, "duration_ms": meta.duration_ms}
            return 1, out

        out = {
            "ok": True,
            "exit_code": 0,
            "result": result,
            "error": None,
            "meta": {"command": meta.command, "sandbox": meta.sandbox, "duration_ms": meta.duration_ms},
        }
        return 0, out

    err = _extract_error_json(proc.stderr or "")
    if err is None:
        err = {
            "error_code": proc.returncode,
            "error_type": "UnknownCliError",
            "stage": "unknown",
            "message": (proc.stderr or "").strip() or "command failed with no stderr",
            "retryable": False,
            "suggestion": None,
        }

    out = {
        "ok": False,
        "exit_code": proc.returncode,
        "result": None,
        "error": err,
        "meta": {"command": meta.command, "sandbox": meta.sandbox, "duration_ms": meta.duration_ms},
    }
    return proc.returncode, out


def _build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="ytb-audio-asr-tool-transcribe", add_help=False)
    p.add_argument("--schema", action="store_true")
    p.add_argument("--verbose", action="store_true")
    p.add_argument("-h", "--help", action="store_true")
    return p


def main(argv: list[str] | None = None) -> None:
    parser = _build_parser()
    ns, unknown = parser.parse_known_args(argv if argv is not None else sys.argv[1:])
    if unknown:
        out = _tool_error(exit_code=2, message=f"unknown CLI args: {' '.join(unknown)}")
        sys.stdout.write(json.dumps(out, ensure_ascii=False) + "\n")
        raise SystemExit(2)

    if ns.help:
        parser.print_help(file=sys.stderr)
        raise SystemExit(0)

    if ns.schema:
        sys.stdout.write(json.dumps(SCHEMA, ensure_ascii=False, indent=2) + "\n")
        raise SystemExit(0)

    try:
        payload = _read_stdin_json()
        payload2 = _validate_input(payload)
    except json.JSONDecodeError:
        out = _tool_error(exit_code=2, message="invalid JSON on stdin")
        sys.stdout.write(json.dumps(out, ensure_ascii=False) + "\n")
        raise SystemExit(2)
    except ValueError as e:
        out = _tool_error(exit_code=2, message=str(e))
        sys.stdout.write(json.dumps(out, ensure_ascii=False) + "\n")
        raise SystemExit(2)

    exit_code, out = run(payload2, verbose=bool(ns.verbose))

    sys.stdout.write(json.dumps(out, ensure_ascii=False) + "\n")
    raise SystemExit(exit_code)

