from __future__ import annotations

from pathlib import Path

from netops.cli import main

ROOT = Path(__file__).resolve().parents[1]
INVENTORY = ROOT / "examples" / "inventory.json"
CONFIGS = ROOT / "examples" / "configs"


def scan_args(tmp_path: Path, *extra: str) -> list[str]:
    return [
        "scan",
        "--inventory",
        str(INVENTORY),
        "--transport",
        "fake",
        "--config-dir",
        str(CONFIGS),
        "--backup-dir",
        str(tmp_path / "backups"),
        *extra,
    ]


def test_demo_scan_writes_backups_and_reports(tmp_path: Path) -> None:
    json_path = tmp_path / "report.json"
    html_path = tmp_path / "report.html"

    code = main(
        scan_args(
            tmp_path,
            "--json",
            str(json_path),
            "--html",
            str(html_path),
        )
    )

    assert code == 0
    assert (tmp_path / "backups" / "core-switch" / "latest.cfg").is_file()
    assert (tmp_path / "backups" / "guest-switch" / "latest.cfg").is_file()
    assert json_path.is_file()
    assert html_path.is_file()


def test_fail_on_compliance_returns_one(tmp_path: Path) -> None:
    code = main(scan_args(tmp_path, "--no-save", "--fail-on", "compliance"))

    assert code == 1


def test_no_save_skips_backups(tmp_path: Path) -> None:
    code = main(scan_args(tmp_path, "--no-save"))

    assert code == 0
    assert not (tmp_path / "backups").exists()


def test_invalid_inventory_returns_two(tmp_path: Path) -> None:
    missing = tmp_path / "missing.json"

    code = main(["scan", "--inventory", str(missing)])

    assert code == 2
