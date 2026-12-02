from __future__ import annotations

import difflib

from .config import normalize_config


def diff_configs(previous: str | None, current: str, device_name: str = "device") -> str:
    """Return a unified diff, or an empty string when there is no baseline or no change."""

    if previous is None:
        return ""

    before = normalize_config(previous).splitlines()
    after = normalize_config(current).splitlines()

    if before == after:
        return ""

    return "\n".join(
        difflib.unified_diff(
            before,
            after,
            fromfile=f"{device_name}/latest",
            tofile=f"{device_name}/current",
            lineterm="",
        )
    )
