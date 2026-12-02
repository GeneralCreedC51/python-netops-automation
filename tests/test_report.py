from __future__ import annotations

from netops.models import Check, DeviceScan
from netops.report import build_payload, render_html, render_table, summarize


def make_scan(
    name: str = "core-switch",
    passed: bool = True,
    drifted: bool = False,
    error: str | None = None,
) -> DeviceScan:
    checks = [
        Check("SSH-V2", "SSH version 2 enforced", "high", passed, "detail"),
        Check("NTP", "NTP server configured", "medium", True, "detail"),
    ]
    return DeviceScan(
        name=name,
        host="10.20.99.11",
        config="hostname CORE\n",
        error=error,
        baseline_missing=False,
        drifted=drifted,
        diff="--- latest\n+++ current\n" if drifted else "",
        checks=checks,
    )


def test_summary_counts_failures_and_drift() -> None:
    scans = [
        make_scan("core-switch", passed=True),
        make_scan("guest-switch", passed=False, drifted=True),
        make_scan("broken-switch", error="connection failed"),
    ]

    summary = summarize(scans)

    assert summary["devices"] == 3
    assert summary["errors"] == 1
    assert summary["drifted"] == 1
    assert summary["checks"] == 6
    assert summary["failedChecks"] == 1


def test_table_contains_status_and_summary() -> None:
    table = render_table([make_scan(passed=False)])

    assert "core-switch" in table
    assert "FAIL (1)" in table
    assert "failed check(s)" in table


def test_payload_is_serializable_and_contains_checks() -> None:
    payload = build_payload([make_scan()])

    assert payload["summary"]["devices"] == 1
    assert payload["devices"][0]["checks"][0]["rule_id"] == "SSH-V2"
    assert "config" not in payload["devices"][0]


def test_html_escapes_device_names() -> None:
    html = render_html([make_scan(name="<script>alert(1)</script>")])

    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in html
    assert "<script>alert(1)</script>" not in html
