from __future__ import annotations

import os
import subprocess
import sys
import sysconfig
from pathlib import Path
from shutil import copy2
from venv import EnvBuilder

from ytb_audio_asr.exceptions import DependencyMissing, ValidationError, YtbAudioAsrError
from ytb_audio_asr.sandbox.config import SandboxConfig


def _abs_no_resolve(path: Path) -> Path:
    if path.is_absolute():
        return path
    return (Path.cwd() / path).absolute()


def _ensure_no_symlink(path: Path) -> None:
    p = _abs_no_resolve(path)
    for parent in [p, *p.parents]:
        if parent.exists() and parent.is_symlink():
            raise ValidationError(
                f"sandbox path must not be a symlink: {parent}",
                suggestion="replace the symlink with a real directory/file",
            )


def _venv_python(venv_dir: Path) -> Path:
    return venv_dir / "bin" / "python"


def _ensure_libpython_available(*, venv_dir: Path) -> None:
    ldlibrary = sysconfig.get_config_var("LDLIBRARY")
    if not ldlibrary or not str(ldlibrary).endswith(".dylib"):
        return

    target = venv_dir / "lib" / str(ldlibrary)
    if target.exists():
        return

    libdir = sysconfig.get_config_var("LIBDIR")
    candidates: list[Path] = []
    if libdir:
        candidates.append(Path(str(libdir)) / str(ldlibrary))
    candidates.append(Path(sys.base_prefix) / "lib" / str(ldlibrary))

    found: Path | None = None
    for c in candidates:
        if c.exists():
            found = c
            break

    if found is None:
        for p in Path(sys.base_prefix).rglob(str(ldlibrary)):
            if p.is_file():
                found = p
                break

    if found is None:
        raise DependencyMissing(
            f"missing {ldlibrary} required by sandbox python on macOS",
            suggestion="reinstall Python 3.12 (ensure it includes libpython) then recreate the sandbox venv",
        )

    target.parent.mkdir(parents=True, exist_ok=True)
    copy2(found, target)


def _ensure_project_installed(*, venv_python: Path, project_root: Path) -> None:
    probe = subprocess.run(
        [str(venv_python), "-c", "import ytb_audio_asr; print(ytb_audio_asr.__name__)"],
        check=False,
        cwd=str(project_root),
        text=True,
        capture_output=True,
    )
    if probe.returncode == 0:
        return

    try:
        proc = subprocess.run(
            ["uv", "pip", "install", "-p", str(venv_python), "-e", "."],
            cwd=str(project_root),
            check=True,
            text=True,
            capture_output=True,
        )
    except subprocess.CalledProcessError as e:
        raise DependencyMissing(
            "failed to install ytb-audio-asr into sandbox venv",
            suggestion="check network access and Python build tools; retry after fixing",
        ) from e

    if proc.stdout:
        sys.stderr.write(proc.stdout)
        if not proc.stdout.endswith("\n"):
            sys.stderr.write("\n")
    if proc.stderr:
        sys.stderr.write(proc.stderr)
        if not proc.stderr.endswith("\n"):
            sys.stderr.write("\n")


def ensure_venv_ready(*, venv_dir: Path, project_root: Path) -> Path:
    _ensure_no_symlink(venv_dir)
    venv_dir_abs = _abs_no_resolve(venv_dir)
    py = _venv_python(venv_dir_abs)
    if py.exists():
        _ensure_libpython_available(venv_dir=venv_dir_abs)
        _ensure_project_installed(venv_python=py, project_root=project_root)
        return py

    try:
        venv_dir_abs.parent.mkdir(parents=True, exist_ok=True)
        EnvBuilder(with_pip=True, symlinks=False).create(venv_dir_abs)
    except Exception as e:  # noqa: BLE001
        raise DependencyMissing(
            f"failed to create sandbox venv at {venv_dir_abs}",
            suggestion="ensure python venv is available and the directory is writable",
        ) from e

    py = _venv_python(venv_dir_abs)
    if not py.exists():
        raise DependencyMissing(
            f"sandbox venv python not found at {py}",
            suggestion="remove the venv directory and retry",
        )

    _ensure_libpython_available(venv_dir=venv_dir_abs)
    _ensure_project_installed(venv_python=py, project_root=project_root)

    return py


def _filter_env(*, prefixes: list[str], venv_python: Path) -> dict[str, str]:
    base_allow = {
        "HOME",
        "USER",
        "LOGNAME",
        "LANG",
        "LC_ALL",
        "LC_CTYPE",
        "TERM",
        "TMPDIR",
        "SHELL",
    }

    env: dict[str, str] = {}
    for k, v in os.environ.items():
        if k in base_allow:
            env[k] = v
            continue
        if any(k.startswith(p) for p in prefixes):
            env[k] = v

    env.pop("PYTHONPATH", None)
    env.pop("PYTHONHOME", None)

    venv_bin = str(venv_python.parent)
    env["PATH"] = venv_bin + (":" + os.environ.get("PATH", "") if os.environ.get("PATH") else "")
    env["VIRTUAL_ENV"] = str(venv_python.parent.parent)
    env["YTB_AUDIO_ASR_IN_SANDBOX"] = "1"
    env["PIP_DISABLE_PIP_VERSION_CHECK"] = "1"
    env["PIP_NO_INPUT"] = "1"
    return env


def run_in_local_sandbox(*, cfg: SandboxConfig, argv: list[str]) -> int:
    if cfg.provider != "local":
        raise ValidationError(
            f"sandbox.provider '{cfg.provider}' is not supported in this version",
            suggestion="use --sandbox-provider local (docker is planned but not implemented)",
        )

    project_root = Path(__file__).resolve().parents[3]
    venv_python = ensure_venv_ready(venv_dir=cfg.venv_dir, project_root=project_root)
    env = _filter_env(prefixes=cfg.passthrough_prefixes, venv_python=venv_python)

    try:
        proc = subprocess.run(
            [str(venv_python), "-m", "ytb_audio_asr", *argv],
            check=False,
            cwd=str(Path.cwd()),
            env=env,
        )
    except FileNotFoundError as e:
        raise DependencyMissing(
            "failed to execute sandbox python",
            suggestion="recreate sandbox venv and retry",
        ) from e
    except YtbAudioAsrError:
        raise
    except Exception as e:  # noqa: BLE001
        raise ValidationError(
            f"failed to execute sandbox command: {e}",
            suggestion="retry with --no-sandbox to confirm the baseline, then inspect sandbox setup",
        ) from e

    return proc.returncode
