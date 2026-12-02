from __future__ import annotations


def normalize_config(config: str) -> str:
    """Normalize line endings and ensure a single trailing newline."""

    text = config.replace("\r\n", "\n").replace("\r", "\n")
    return text.rstrip("\n") + "\n"


def config_lines(config: str) -> list[str]:
    """Return normalized configuration lines without line endings."""

    return normalize_config(config).splitlines()
