from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import yaml


def _fail(msg: str) -> None:
    sys.stderr.write(msg + "\n")
    raise SystemExit(1)


def main() -> None:
    repo_root = Path(__file__).resolve().parents[1]
    manifest_path = repo_root / "skills" / "manifest.yaml"
    if not manifest_path.exists():
        _fail("missing skills/manifest.yaml")

    try:
        manifest = yaml.safe_load(manifest_path.read_text(encoding="utf-8"))
    except Exception as e:  # noqa: BLE001
        _fail(f"failed to parse manifest.yaml: {e}")

    if not isinstance(manifest, dict):
        _fail("manifest.yaml must be a YAML mapping")

    tool = manifest.get("tool")
    if not isinstance(tool, dict):
        _fail("manifest.yaml missing 'tool' mapping")

    entrypoint = tool.get("entrypoint")
    if not isinstance(entrypoint, dict):
        _fail("manifest.yaml missing 'tool.entrypoint' mapping")

    command = entrypoint.get("command")
    if not isinstance(command, list) or not all(isinstance(x, str) and x for x in command):
        _fail("manifest.yaml 'tool.entrypoint.command' must be a non-empty list of strings")

    schema_rel = None
    contract = tool.get("contract")
    if isinstance(contract, dict):
        schema_rel = contract.get("schema")
    if not isinstance(schema_rel, str) or not schema_rel:
        _fail("manifest.yaml 'tool.contract.schema' must be a non-empty string")

    schema_path = (manifest_path.parent / schema_rel).resolve()
    if not schema_path.exists():
        _fail(f"schema not found: {schema_rel}")

    try:
        schema_file = json.loads(schema_path.read_text(encoding="utf-8"))
    except Exception as e:  # noqa: BLE001
        _fail(f"failed to parse schema json: {schema_rel}: {e}")

    proc = subprocess.run(
        [*command, "--schema"],
        cwd=str(repo_root),
        text=True,
        capture_output=True,
        check=False,
    )
    if proc.returncode != 0:
        stderr = (proc.stderr or "").strip()
        _fail(f"entrypoint schema command failed: exit={proc.returncode}; stderr={stderr}")

    try:
        schema_cmd = json.loads(proc.stdout)
    except Exception as e:  # noqa: BLE001
        _fail(f"failed to parse entrypoint --schema output as json: {e}")

    if schema_cmd != schema_file:
        _fail("schema drift detected: skills/*.schema.json differs from entrypoint --schema output")

    security = tool.get("security")
    if isinstance(security, dict):
        forbid = security.get("forbid_input_fields")
        if isinstance(forbid, list):
            missing = [x for x in ["api_key", "base_url", "model"] if x not in forbid]
            if missing:
                _fail(f"manifest security.forbid_input_fields missing: {missing}")

    examples = manifest.get("examples")
    if not isinstance(examples, list) or not examples:
        _fail("manifest.yaml must include non-empty 'examples' list")

    for ex in examples:
        if not isinstance(ex, dict) or "url" not in ex:
            _fail("each example must be a mapping that includes 'url'")

    sys.stdout.write("ok\n")


if __name__ == "__main__":
    main()

