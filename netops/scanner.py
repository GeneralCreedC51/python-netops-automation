from __future__ import annotations

from .compliance import run_checks
from .diff import diff_configs
from .models import Device, DeviceScan
from .store import BackupStore
from .transport import Transport, TransportError


def scan_devices(
    devices: list[Device],
    transport: Transport,
    store: BackupStore,
    save: bool = True,
) -> list[DeviceScan]:
    """Fetch, compare, check, and optionally back up every device."""

    scans: list[DeviceScan] = []

    for device in devices:
        try:
            config = transport.fetch_config(device)
        except TransportError as exc:
            scans.append(DeviceScan(name=device.name, host=device.host, error=str(exc)))
            continue

        try:
            previous = store.read_latest(device.name)
        except OSError as exc:
            scans.append(
                DeviceScan(
                    name=device.name,
                    host=device.host,
                    config=config,
                    error=f"Could not read the previous backup: {exc}",
                )
            )
            continue

        scan = DeviceScan(
            name=device.name,
            host=device.host,
            config=config,
            baseline_missing=previous is None,
            diff=diff_configs(previous, config, device.name),
            checks=run_checks(config),
        )
        scan.drifted = bool(scan.diff)

        if save:
            try:
                scan.backup_path = str(store.save(device.name, config))
            except OSError as exc:
                scan.error = f"Could not save the configuration backup: {exc}"

        scans.append(scan)

    return scans
