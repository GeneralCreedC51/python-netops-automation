from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .inventory import InventoryError, load_inventory
from .models import DeviceScan
from .report import render_table, write_html, write_json
from .scanner import scan_devices
from .store import BackupStore
from .transport import TransportError, build_transport


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="netops",
        description="Back up network configurations, detect drift, and run compliance checks.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    scan = subparsers.add_parser("scan", help="fetch configurations and evaluate every device")
    scan.add_argument("--inventory", required=True, help="path to the JSON inventory")
    scan.add_argument(
        "--backup-dir", default="backups", help="where to store configuration snapshots"
    )
    scan.add_argument(
        "--transport",
        choices=("netmiko", "fake"),
        default="netmiko",
        help="netmiko for live devices, fake for local sample configs",
    )
    scan.add_argument(
        "--config-dir",
        help="directory of <device>.cfg files used by the fake transport",
    )
    scan.add_argument("--json", help="write a JSON report to this path")
    scan.add_argument("--html", help="write an HTML report to this path")
    scan.add_argument("--no-save", action="store_true", help="do not write configuration backups")
    scan.add_argument(
        "--fail-on",
        choices=("none", "compliance", "drift", "any"),
        default="none",
        help="return exit code 1 when the selected condition is present",
    )

    return parser


def _exit_code(scans: list[DeviceScan], fail_on: str) -> int:
    if any(scan.error for scan in scans):
        return 1
    if fail_on == "none":
        return 0

    compliance_failed = any(scan.failed_checks for scan in scans)
    drifted = any(scan.drifted for scan in scans)

    if fail_on == "compliance" and compliance_failed:
        return 1
    if fail_on == "drift" and drifted:
        return 1
    if fail_on == "any" and (compliance_failed or drifted):
        return 1
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)

    try:
        devices = load_inventory(args.inventory)
        transport = build_transport(args.transport, config_dir=args.config_dir)
        store = BackupStore(args.backup_dir)
        scans = scan_devices(devices, transport, store, save=not args.no_save)
    except (InventoryError, TransportError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    except OSError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    print(render_table(scans))

    if args.json:
        write_json(Path(args.json), scans)
        print(f"JSON report written to {args.json}")
    if args.html:
        write_html(Path(args.html), scans)
        print(f"HTML report written to {args.html}")

    return _exit_code(scans, args.fail_on)


if __name__ == "__main__":
    raise SystemExit(main())
