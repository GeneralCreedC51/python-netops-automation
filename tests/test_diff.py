from __future__ import annotations

from netops.diff import diff_configs


def test_no_baseline_returns_empty_diff() -> None:
    assert diff_configs(None, "hostname CORE\n") == ""


def test_identical_configs_ignores_line_endings() -> None:
    assert diff_configs("hostname CORE\r\n", "hostname CORE\n") == ""


def test_reports_added_and_removed_lines() -> None:
    previous = "hostname CORE\nntp server 10.0.0.1\n"
    current = "hostname CORE\nlogging host 10.0.0.2\n"

    diff = diff_configs(previous, current, "core-switch")

    assert "--- core-switch/latest" in diff
    assert "+++ core-switch/current" in diff
    assert "-ntp server 10.0.0.1" in diff
    assert "+logging host 10.0.0.2" in diff
