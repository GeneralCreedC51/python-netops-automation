from __future__ import annotations

import os
import re
import tempfile
from datetime import datetime, timezone
from pathlib import Path

from .config import normalize_config

_UNSAFE = re.compile(r"[^A-Za-z0-9._-]+")


def safe_device_name(name: str) -> str:
    """Make a device name safe to use as a directory name."""

    cleaned = _UNSAFE.sub("-", name.strip()).strip(".-")
    return cleaned or "device"


def _write_atomic(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary = tempfile.mkstemp(
        dir=path.parent, prefix=f".{path.name}.", suffix=".tmp"
    )
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(content)
        os.replace(temporary, path)
    except BaseException:
        try:
            os.unlink(temporary)
        except OSError:
            pass
        raise


class BackupStore:
    """Store timestamped configurations plus a latest baseline per device."""

    def __init__(self, root: str | Path) -> None:
        self.root = Path(root)

    def device_dir(self, device_name: str) -> Path:
        return self.root / safe_device_name(device_name)

    def latest_path(self, device_name: str) -> Path:
        return self.device_dir(device_name) / "latest.cfg"

    def read_latest(self, device_name: str) -> str | None:
        path = self.latest_path(device_name)
        if not path.is_file():
            return None
        return path.read_text(encoding="utf-8")

    def save(
        self,
        device_name: str,
        config: str,
        timestamp: datetime | None = None,
    ) -> Path:
        """Save a timestamped copy and update the latest baseline."""

        moment = timestamp or datetime.now(timezone.utc)
        if moment.tzinfo is None:
            moment = moment.replace(tzinfo=timezone.utc)
        moment = moment.astimezone(timezone.utc)

        device_dir = self.device_dir(device_name)
        stamp = moment.strftime("%Y%m%dT%H%M%SZ")

        target = device_dir / f"{stamp}.cfg"
        counter = 1
        while target.exists():
            target = device_dir / f"{stamp}-{counter}.cfg"
            counter += 1

        normalized = normalize_config(config)
        _write_atomic(target, normalized)
        _write_atomic(self.latest_path(device_name), normalized)
        return target
