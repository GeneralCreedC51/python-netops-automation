from __future__ import annotations

from pathlib import Path

import pytest

from netops.models import Device
from netops.transport import (
    FakeTransport,
    NetmikoTransport,
    TransportError,
    build_transport,
)


def test_fake_transport_reads_sample_config(tmp_path: Path) -> None:
    (tmp_path / "core-switch.cfg").write_text("hostname CORE\n", encoding="utf-8")
    transport = FakeTransport(tmp_path)
    device = Device(name="core-switch", host="10.20.99.11")

    assert transport.fetch_config(device) == "hostname CORE\n"


def test_fake_transport_reports_missing_config(tmp_path: Path) -> None:
    transport = FakeTransport(tmp_path)
    device = Device(name="missing", host="10.20.99.11")

    with pytest.raises(TransportError, match="No sample configuration"):
        transport.fetch_config(device)


def test_build_fake_transport_requires_config_directory() -> None:
    with pytest.raises(TransportError, match="config-dir"):
        build_transport("fake")


def test_build_netmiko_transport() -> None:
    assert isinstance(build_transport("netmiko"), NetmikoTransport)


def test_build_transport_rejects_unknown_kind() -> None:
    with pytest.raises(TransportError, match="Unknown transport"):
        build_transport("telnet")
