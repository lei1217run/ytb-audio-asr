from __future__ import annotations

from collections.abc import Sequence


_SANDBOX_FLAG_OPTS = {
    "--sandbox",
    "--no-sandbox",
}

_SANDBOX_VALUE_OPTS = {
    "--sandbox-provider",
    "--sandbox-venv-dir",
    "--sandbox-env-prefix",
}


def strip_sandbox_args(argv: Sequence[str]) -> list[str]:
    out: list[str] = []
    i = 0
    while i < len(argv):
        a = argv[i]
        if a in _SANDBOX_FLAG_OPTS:
            i += 1
            continue

        matched_value_opt = None
        for opt in _SANDBOX_VALUE_OPTS:
            if a == opt:
                matched_value_opt = opt
                break
            if a.startswith(opt + "="):
                matched_value_opt = opt
                break

        if matched_value_opt is not None:
            if a == matched_value_opt:
                i += 2
                continue
            i += 1
            continue

        out.append(a)
        i += 1

    return out

