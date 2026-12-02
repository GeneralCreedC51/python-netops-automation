from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from netops.store import BackupStore, safe_device_name


def test_save_writes_timestamped_copy_and_latest(tmp_path: Path) -> None:
    store = BackupStore(tmp_path / "backups")
    timestamp = datetime(2026, 1, 2, 3, 4, 5, tzinfo=timezone.utc)

    path = store.save("core-switch", "hostname CORE\n", timestamp=timestamp)

    assert path.name == "20260102T030405Z.cfg"
    assert path.read_text(encoding="utf-8") == "hostname CORE\n"
    assert store.read_latest("core-switch") == "hostname CORE\n"
    assert store.latest_path("core-switch").name == "latest.cfg"


def test_save_normalizes_line_endings(tmp_path: Path) -> None:
    store = BackupStore(tmp_path)

    store.save("core-switch", "line one\r\nline two\r\n")

    assert store.read_latest("core-switch") == "line one\nline two\n"


def test_same_timestamp_does_not_overwrite(tmp_path: Path) -> None:
    store = BackupStore(tmp_path)
    timestamp = datetime(2026, 1, 2, 3, 4, 5, tzinfo=timezone.utc)

    first = store.save("core-switch", "first\n", timestamp=timestamp)
    second = store.save("core-switch", "second\n", timestamp=timestamp)

    assert first != second
    assert second.name == "20260102T030405Z-1.cfg"
    assert first.read_text(encoding="utf-8") == "first\n"
    assert second.read_text(encoding="utf-8") == "second\n"
    assert store.read_latest("core-switch") == "second\n"


def test_read_latest_returns_none_without_baseline(tmp_path: Path) -> None:
    store = BackupStore(tmp_path)

    assert store.read_latest("core-switch") is None


def test_safe_device_name_removes_path_characters() -> None:
    assert safe_device_name("../CORE SW01") == "CORE-SW01"
    assert safe_device_name("///") == "device"
    assert safe_device_name("core_switch.01") == "core_switch.01"
