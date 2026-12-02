from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from .models import Device

_SAFE_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")


class InventoryError(ValueError):
    """Raised when the inventory file is missing or invalid."""


def _required_string(entry: dict[str, Any], field: str, index: int) -> str:
    value = entry.get(field)
    if not isinstance(value, str) or not value.strip():
        raise InventoryError(f"Device {index}: '{field}' must be a non-empty string.")
    return value.strip()


def _optional_string(entry: dict[str, Any], field: str, default: str, index: int) -> str:
    value = entry.get(field, default)
    if not isinstance(value, str) or not value.strip():
        raise InventoryError(f"Device {index}: '{field}' must be a non-empty string.")
    return value.strip()


def _optional_int(entry: dict[str, Any], field: str, default: int, index: int) -> int:
    value = entry.get(field, default)
    if isinstance(value, bool) or not isinstance(value, int):
        raise InventoryError(f"Device {index}: '{field}' must be an integer.")
    return value


def load_inventory(path: str | Path) -> list[Device]:
    """Load and validate a JSON inventory."""

    inventory_path = Path(path)
    if not inventory_path.is_file():
        raise InventoryError(f"Inventory file not found: {inventory_path}")

    try:
        raw = json.loads(inventory_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise InventoryError(f"Invalid JSON in {inventory_path}: {exc}") from exc

    if not isinstance(raw, dict):
        raise InventoryError("Inventory must be a JSON object with a 'devices' list.")

    entries = raw.get("devices")
    if not isinstance(entries, list) or not entries:
        raise InventoryError("Inventory must contain a non-empty 'devices' list.")

    devices: list[Device] = []
    seen: set[str] = set()

    for index, entry in enumerate(entries, start=1):
        if not isinstance(entry, dict):
            raise InventoryError(f"Device {index}: entry must be an object.")

        name = _required_string(entry, "name", index)
        if not _SAFE_NAME.fullmatch(name):
            raise InventoryError(
                f"Device {index}: name '{name}' may only use letters, numbers, dot, dash, and underscore."
            )
        if name in seen:
            raise InventoryError(f"Device {index}: duplicate device name '{name}'.")
        seen.add(name)

        host = _required_string(entry, "host", index)
        port = _optional_int(entry, "port", 22, index)
        if not 1 <= port <= 65535:
            raise InventoryError(f"Device {index}: port must be between 1 and 65535.")

        timeout = _optional_int(entry, "timeout", 15, index)
        if not 1 <= timeout <= 300:
            raise InventoryError(f"Device {index}: timeout must be between 1 and 300 seconds.")

        secret_env = entry.get("secret_env")
        if secret_env is not None:
            if not isinstance(secret_env, str) or not secret_env.strip():
                raise InventoryError(f"Device {index}: 'secret_env' must be a non-empty string.")
            secret_env = secret_env.strip()

        devices.append(
            Device(
                name=name,
                host=host,
                platform=_optional_string(entry, "platform", "cisco_ios", index),
                username=_optional_string(entry, "username", "netadmin", index),
                port=port,
                password_env=_optional_string(entry, "password_env", "NETOPS_PASSWORD", index),
                secret_env=secret_env,
                timeout=timeout,
                command=_optional_string(entry, "command", "show running-config", index),
            )
        )

    return devices
