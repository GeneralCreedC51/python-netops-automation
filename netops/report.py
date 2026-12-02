from __future__ import annotations

import html
import json
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path

from .models import DeviceScan


def _generated_at(moment: datetime | None = None) -> str:
    value = moment or datetime.now(timezone.utc)
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def summarize(scans: list[DeviceScan]) -> dict[str, int]:
    return {
        "devices": len(scans),
        "errors": sum(1 for scan in scans if scan.error),
        "drifted": sum(1 for scan in scans if scan.drifted),
        "baselineMissing": sum(1 for scan in scans if scan.baseline_missing and scan.error is None),
        "checks": sum(len(scan.checks) for scan in scans),
        "failedChecks": sum(len(scan.failed_checks) for scan in scans),
    }


def build_payload(scans: list[DeviceScan], generated_at: datetime | None = None) -> dict:
    return {
        "generatedAt": _generated_at(generated_at),
        "summary": summarize(scans),
        "devices": [
            {
                "name": scan.name,
                "host": scan.host,
                "error": scan.error,
                "backupPath": scan.backup_path,
                "baselineMissing": scan.baseline_missing,
                "drifted": scan.drifted,
                "diff": scan.diff,
                "checks": [asdict(check) for check in scan.checks],
            }
            for scan in scans
        ],
    }


def render_table(scans: list[DeviceScan]) -> str:
    headers = ("DEVICE", "HOST", "RESULT", "DRIFT", "CHECKS", "BASELINE")
    rows: list[tuple[str, ...]] = []

    for scan in scans:
        if scan.error:
            rows.append((scan.name, scan.host, "ERROR", "-", "-", "-"))
            continue

        failed = len(scan.failed_checks)
        result = "PASS" if failed == 0 else f"FAIL ({failed})"
        drift = "yes" if scan.drifted else "no"
        checks = f"{len(scan.checks) - failed}/{len(scan.checks)}"
        baseline = "new" if scan.baseline_missing else "exists"
        rows.append((scan.name, scan.host, result, drift, checks, baseline))

    widths = [
        max(len(headers[index]), *(len(row[index]) for row in rows))
        for index in range(len(headers))
    ]

    def format_row(row: tuple[str, ...]) -> str:
        return "  ".join(value.ljust(widths[index]) for index, value in enumerate(row)).rstrip()

    lines = [format_row(headers)]
    lines.append("  ".join("-" * width for width in widths))
    lines.extend(format_row(row) for row in rows)

    summary = summarize(scans)
    lines.append("")
    lines.append(
        f"{summary['devices']} device(s), {summary['errors']} error(s), "
        f"{summary['drifted']} drifted, {summary['failedChecks']} failed check(s)"
    )
    return "\n".join(lines)


def _status_class(scan: DeviceScan) -> str:
    if scan.error:
        return "error"
    if scan.failed_checks:
        return "fail"
    return "pass"


def render_html(scans: list[DeviceScan], generated_at: datetime | None = None) -> str:
    stamp = _generated_at(generated_at)
    summary = summarize(scans)

    device_rows = []
    for scan in scans:
        status = _status_class(scan)
        label = "ERROR" if scan.error else ("FAIL" if scan.failed_checks else "PASS")
        device_rows.append(
            "<tr>"
            f"<td>{html.escape(scan.name)}</td>"
            f"<td>{html.escape(scan.host)}</td>"
            f'<td><span class="badge {status}">{label}</span></td>'
            f"<td>{'yes' if scan.drifted else 'no'}</td>"
            f"<td>{len(scan.checks) - len(scan.failed_checks)}/{len(scan.checks)}</td>"
            f"<td>{'new' if scan.baseline_missing else 'exists'}</td>"
            "</tr>"
        )

    sections = []
    for scan in scans:
        parts = [
            '<section class="device">',
            f"<h2>{html.escape(scan.name)} <span>{html.escape(scan.host)}</span></h2>",
        ]

        if scan.error:
            parts.append(f'<p class="alert">{html.escape(scan.error)}</p>')

        if scan.checks:
            check_rows = []
            for check in scan.checks:
                status = "pass" if check.passed else "fail"
                label = "PASS" if check.passed else "FAIL"
                check_rows.append(
                    "<tr>"
                    f"<td>{html.escape(check.rule_id)}</td>"
                    f"<td>{html.escape(check.title)}</td>"
                    f"<td>{html.escape(check.severity)}</td>"
                    f'<td><span class="badge {status}">{label}</span></td>'
                    f"<td>{html.escape(check.detail)}</td>"
                    "</tr>"
                )
            parts.append(
                "<table><thead><tr><th>Rule</th><th>Check</th><th>Severity</th>"
                "<th>Status</th><th>Detail</th></tr></thead><tbody>"
                + "".join(check_rows)
                + "</tbody></table>"
            )

        if scan.diff:
            parts.append(
                "<details><summary>Configuration diff</summary>"
                f"<pre>{html.escape(scan.diff)}</pre></details>"
            )

        parts.append("</section>")
        sections.append("".join(parts))

    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Network operations report</title>
<style>
  :root {{ color-scheme: light; }}
  body {{ font-family: system-ui, -apple-system, Segoe UI, sans-serif; margin: 0; background: #f6f7f9; color: #1f2933; }}
  main {{ max-width: 1100px; margin: 0 auto; padding: 32px 20px 60px; }}
  h1 {{ margin: 0 0 4px; }}
  .muted {{ color: #616e7c; margin: 0 0 24px; }}
  .summary {{ display: flex; flex-wrap: wrap; gap: 12px; margin-bottom: 24px; }}
  .metric {{ background: #fff; border: 1px solid #d9e2ec; border-radius: 10px; padding: 14px 18px; min-width: 130px; }}
  .metric strong {{ display: block; font-size: 24px; }}
  table {{ width: 100%; border-collapse: collapse; background: #fff; border: 1px solid #d9e2ec; border-radius: 10px; overflow: hidden; margin-bottom: 24px; }}
  th, td {{ text-align: left; padding: 10px 12px; border-bottom: 1px solid #e4ebf2; vertical-align: top; }}
  th {{ background: #eef2f7; font-size: 12px; text-transform: uppercase; letter-spacing: .04em; }}
  tr:last-child td {{ border-bottom: none; }}
  .badge {{ display: inline-block; padding: 2px 8px; border-radius: 999px; font-size: 12px; font-weight: 600; }}
  .badge.pass {{ background: #d7f5e3; color: #0a6b3d; }}
  .badge.fail {{ background: #fde2e1; color: #a61b1b; }}
  .badge.error {{ background: #fff1c2; color: #7a4b00; }}
  .device {{ background: #fff; border: 1px solid #d9e2ec; border-radius: 10px; padding: 20px; margin-bottom: 20px; }}
  .device h2 {{ margin: 0 0 14px; font-size: 20px; }}
  .device h2 span {{ color: #616e7c; font-size: 14px; font-weight: 400; }}
  .alert {{ background: #fff1c2; border-left: 4px solid #d99a00; padding: 10px 12px; }}
  details {{ margin-top: 12px; }}
  summary {{ cursor: pointer; color: #1d4ed8; font-weight: 600; }}
  pre {{ background: #0f172a; color: #e2e8f0; padding: 16px; border-radius: 8px; overflow-x: auto; }}
</style>
</head>
<body>
<main>
<h1>Network operations report</h1>
<p class="muted">Generated {html.escape(stamp)}</p>
<div class="summary">
  <div class="metric"><strong>{summary["devices"]}</strong>devices</div>
  <div class="metric"><strong>{summary["errors"]}</strong>errors</div>
  <div class="metric"><strong>{summary["drifted"]}</strong>drifted</div>
  <div class="metric"><strong>{summary["failedChecks"]}</strong>failed checks</div>
</div>
<table>
<thead><tr><th>Device</th><th>Host</th><th>Status</th><th>Drift</th><th>Checks</th><th>Baseline</th></tr></thead>
<tbody>{"".join(device_rows)}</tbody>
</table>
{"".join(sections)}
</main>
</body>
</html>
"""


def write_json(
    path: str | Path, scans: list[DeviceScan], generated_at: datetime | None = None
) -> None:
    output = Path(path)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(build_payload(scans, generated_at), indent=2) + "\n",
        encoding="utf-8",
    )


def write_html(
    path: str | Path, scans: list[DeviceScan], generated_at: datetime | None = None
) -> None:
    output = Path(path)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(render_html(scans, generated_at), encoding="utf-8")
