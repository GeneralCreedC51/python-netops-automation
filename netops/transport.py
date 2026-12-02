from __future__ import annotations

import os
from pathlib import Path
from typing import Protocol

from .models import Device


class TransportError(RuntimeError):
    """Raised when a device configuration cannot be retrieved."""


class Transport(Protocol):
    def fetch_config(self, device: Device) -> str:
        """Return the current running configuration for a device."""


class FakeTransport:
    """Read configurations from local files, for demos and tests."""

    def __init__(self, config_dir: str | Path) -> None:
        self.config_dir = Path(config_dir)

    def fetch_config(self, device: Device) -> str:
        path = self.config_dir / f"{device.name}.cfg"
        if not path.is_file():
            raise TransportError(f"No sample configuration found for {device.name}: {path}")
        return path.read_text(encoding="utf-8")


class NetmikoTransport:
    """Retrieve configurations from real devices through Netmiko."""

    def fetch_config(self, device: Device) -> str:
        try:
            from netmiko import ConnectHandler
        except ImportError as exc:
            raise TransportError(
                "Netmiko is not installed. Install the live extras: pip install -e '.[live]'"
            ) from exc

        password = os.environ.get(device.password_env)
        if not password:
            raise TransportError(
                f"Set the {device.password_env} environment variable before connecting to {device.name}."
            )

        parameters = {
            "device_type": device.platform,
            "host": device.host,
            "username": device.username,
            "password": password,
            "port": device.port,
            "timeout": device.timeout,
        }

        if device.secret_env:
            secret = os.environ.get(device.secret_env)
            if secret:
                parameters["secret"] = secret

        try:
            connection = ConnectHandler(**parameters)
        except Exception as exc:
            raise TransportError(f"{device.name}: connection failed: {exc}") from exc

        try:
            if parameters.get("secret"):
                connection.enable()
            return connection.send_command(device.command)
        except Exception as exc:
            raise TransportError(f"{device.name}: command failed: {exc}") from exc
        finally:
            connection.disconnect()


def build_transport(kind: str, config_dir: str | Path | None = None) -> Transport:
    """Build a transport implementation by name."""

    if kind == "fake":
        if config_dir is None:
            raise TransportError("--config-dir is required when using the fake transport.")
        return FakeTransport(config_dir)

    if kind == "netmiko":
        return NetmikoTransport()

    raise TransportError(f"Unknown transport: {kind}")
