from __future__ import annotations

import json
from pathlib import Path

import pytest

from netops.inventory import InventoryError, load_inventory


def write_inventory(tmp_path: Path, devices: list[dict]) -> Path:
    path = tmp_path / "inventory.json"
    path.write_text(json.dumps({"devices": devices}), encoding="utf-8")
    return path


def test_loads_devices_and_applies_defaults(tmp_path: Path) -> None:
    path = write_inventory(
        tmp_path,
        [{"name": "core-switch", "host": "10.20.99.11"}],
    )

    devices = load_inventory(path)

    assert len(devices) == 1
    assert devices[0].name == "core-switch"
    assert devices[0].host == "10.20.99.11"
    assert devices[0].platform == "cisco_ios"
    assert devices[0].port == 22
    assert devices[0].password_env == "NETOPS_PASSWORD"
    assert devices[0].command == "show running-config"


def test_loads_optional_fields(tmp_path: Path) -> None:
    path = write_inventory(
        tmp_path,
        [
            {
                "name": "core-switch",
                "host": "10.20.99.11",
                "platform": "arista_eos",
                "username": "automation",
                "port": 2222,
                "password_env": "CORE_PASSWORD",
                "secret_env": "CORE_ENABLE",
                "timeout": 30,
                "command": "show run",
            }
        ],
    )

    device = load_inventory(path)[0]

    assert device.platform == "arista_eos"
    assert device.username == "automation"
    assert device.port == 2222
    assert device.password_env == "CORE_PASSWORD"
    assert device.secret_env == "CORE_ENABLE"
    assert device.timeout == 30
    assert device.command == "show run"


def test_rejects_duplicate_names(tmp_path: Path) -> None:
    path = write_inventory(
        tmp_path,
        [
            {"name": "core-switch", "host": "10.20.99.11"},
            {"name": "core-switch", "host": "10.20.99.12"},
        ],
    )

    with pytest.raises(InventoryError, match="duplicate"):
        load_inventory(path)


def test_rejects_missing_host(tmp_path: Path) -> None:
    path = write_inventory(tmp_path, [{"name": "core-switch"}])

    with pytest.raises(InventoryError, match="host"):
        load_inventory(path)


def test_rejects_invalid_port(tmp_path: Path) -> None:
    path = write_inventory(
        tmp_path,
        [{"name": "core-switch", "host": "10.20.99.11", "port": 70000}],
    )

    with pytest.raises(InventoryError, match="port"):
        load_inventory(path)


def test_rejects_unsafe_device_name(tmp_path: Path) -> None:
    path = write_inventory(
        tmp_path,
        [{"name": "../core", "host": "10.20.99.11"}],
    )

    with pytest.raises(InventoryError, match="may only use"):
        load_inventory(path)


def test_rejects_empty_device_list(tmp_path: Path) -> None:
    path = write_inventory(tmp_path, [])

    with pytest.raises(InventoryError, match="non-empty"):
        load_inventory(path)


def test_rejects_missing_file(tmp_path: Path) -> None:
    with pytest.raises(InventoryError, match="not found"):
        load_inventory(tmp_path / "missing.json")


def test_rejects_invalid_json(tmp_path: Path) -> None:
    path = tmp_path / "inventory.json"
    path.write_text("{not json", encoding="utf-8")

    with pytest.raises(InventoryError, match="Invalid JSON"):
        load_inventory(path)
