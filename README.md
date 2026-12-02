# Python NetOps Automation

[![ci](https://github.com/GeneralCreedC51/python-netops-automation/actions/workflows/ci.yml/badge.svg)](https://github.com/GeneralCreedC51/python-netops-automation/actions/workflows/ci.yml)

Configuration backups, drift detection, and compliance checks for network devices — with a fake transport so the project runs end-to-end without hardware.

> **Author:** Cole Scott

## Why this project exists

Network configuration drifts. A switch gets a temporary ACL, an NTP server is removed, or Telnet is enabled during troubleshooting and never turned off. This project shows a small, testable workflow for catching that:

1. Read a JSON inventory.
2. Fetch each device's running configuration.
3. Compare it with the last known-good baseline.
4. Run a set of compliance rules.
5. Save a timestamped backup and write JSON/HTML reports.

The core has no third-party dependencies. Netmiko is optional and only imported when live devices are used.

## Features

- JSON inventory with validation and clear errors
- Pluggable transports: `fake` for local demos/tests, `netmiko` for live devices
- Atomic configuration backups with timestamp collision handling
- Unified diffs against the latest baseline
- Ten Cisco IOS-oriented compliance checks
- Text table output plus JSON and HTML reports
- Configurable exit codes for CI (`--fail-on compliance|drift|any`)
- Credentials read from environment variables, never stored in the inventory
- 39 tests, including CLI and HTML-escaping coverage
- GitHub Actions CI across Python 3.10, 3.11, and 3.12

## Quick start

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
python -m pytest
```

Run the demo against the included sample configurations:

```powershell
python -m netops scan `
  --inventory examples/inventory.json `
  --transport fake `
  --config-dir examples/configs `
  --backup-dir backups `
  --json report.json `
  --html report.html
```

Example output:

```text
DEVICE         HOST         RESULT    DRIFT  CHECKS  BASELINE
-------------  -----------  --------  -----  ------  --------
core-switch    10.20.99.11  PASS      no     10/10   new
access-switch  10.20.99.12  PASS      no     10/10   new
guest-switch   10.20.99.13  FAIL (9)  no     1/10    new

3 device(s), 0 error(s), 0 drifted, 9 failed check(s)
JSON report written to report.json
HTML report written to report.html
```

`guest-switch` is intentionally misconfigured to demonstrate the checks.

## Drift detection

The first scan creates the baseline. Later scans compare the current configuration with `backups/<device>/latest.cfg`.

```text
DEVICE         HOST         RESULT    DRIFT  CHECKS  BASELINE
-------------  -----------  --------  -----  ------  --------
core-switch    10.20.99.11  PASS      yes    10/10   exists
access-switch  10.20.99.12  PASS      no     10/10   exists
guest-switch   10.20.99.13  FAIL (9)  no     1/10    exists

3 device(s), 0 error(s), 1 drifted, 9 failed check(s)
```

The unified diff is included in the JSON and HTML reports:

```diff
--- core-switch/latest
+++ core-switch/current
@@ -27,3 +27,4 @@
  login local
 !
 end
+ntp server 10.20.30.12
```

Use `--fail-on drift` to make drift fail a CI job.

A generated report is included at [`examples/sample-report.html`](examples/sample-report.html).

## Live devices

Install the optional Netmiko dependency:

```powershell
python -m pip install -e ".[live]"
```

Set the password environment variable referenced by the inventory:

```powershell
$env:NETOPS_PASSWORD = "use-a-secret-store-in-real-life"
```

Then switch to the live transport:

```powershell
python -m netops scan `
  --inventory examples/inventory.json `
  --transport netmiko `
  --json netops-report.json `
  --html netops-report.html
```

The inventory points to environment variable names, not passwords:

```json
{
  "devices": [
    {
      "name": "core-switch",
      "host": "10.20.99.11",
      "platform": "cisco_ios",
      "username": "netadmin",
      "password_env": "NETOPS_PASSWORD",
      "secret_env": "NETOPS_ENABLE_SECRET"
    }
  ]
}
```

Supported fields: `name`, `host`, `platform`, `username`, `port`, `password_env`, `secret_env`, `timeout`, and `command`.

## Compliance rules

| ID | Check | Severity |
|---|---|---|
| `SSH-V2` | `ip ssh version 2` is configured | High |
| `NO-TELNET` | VTY transports allow SSH only | High |
| `NTP` | At least one NTP server is configured | Medium |
| `LOGGING` | A remote syslog host is configured | Medium |
| `SNMP-DEFAULTS` | No `public` or `private` SNMP community | High |
| `ENABLE-SECRET` | `enable secret` is used, not `enable password` | High |
| `PASSWORD-ENCRYPTION` | `service password-encryption` is enabled | Low |
| `LOGIN-CONTROL` | AAA or `login local` controls VTY access | Medium |
| `HTTP-DISABLED` | `no ip http server` is configured | Low |
| `BANNER` | A login banner is configured | Low |

These are intentionally simple, text-based checks for Cisco IOS-style configurations. They are a starting point, not a replacement for a vendor hardening benchmark.

## How it works

```text
inventory.json
      |
      v
  Transport  ---> fake files or Netmiko SSH
      |
      v
  BackupStore  ---> backups/<device>/<timestamp>.cfg
      |              backups/<device>/latest.cfg
      v
  Diff + compliance checks
      |
      v
  table + JSON + HTML
```

Key modules:

| Module | Responsibility |
|---|---|
| `netops/inventory.py` | Load and validate device records |
| `netops/transport.py` | Fake and Netmiko transports |
| `netops/store.py` | Timestamped, atomic backups |
| `netops/diff.py` | Unified diffs against the baseline |
| `netops/compliance.py` | Rule definitions and evaluation |
| `netops/scanner.py` | Orchestrates one scan |
| `netops/report.py` | Table, JSON, and HTML output |
| `netops/cli.py` | Argument parsing and exit codes |

## Project layout

```text
examples/
  inventory.json
  sample-report.html
  configs/
    core-switch.cfg
    access-switch.cfg
    guest-switch.cfg
netops/
  ...
tests/
  test_inventory.py
  test_store.py
  test_diff.py
  test_compliance.py
  test_transport.py
  test_report.py
  test_cli.py
```

## Exit codes

| Code | Meaning |
|---|---|
| `0` | Scan completed and no selected failure condition was met |
| `1` | A transport error occurred, or `--fail-on` matched |
| `2` | Invalid arguments or inventory |

`--fail-on` accepts `none` (default), `compliance`, `drift`, or `any`.

## Design decisions

- **Transport abstraction.** The scanner does not know whether configurations come from files or SSH. That makes the whole pipeline testable without hardware.
- **No credentials in files.** The inventory stores environment variable names; real secrets stay in the environment or a secret manager.
- **Baseline semantics.** The first scan is a baseline, not drift. Drift means the current config differs from the previous `latest.cfg`.
- **Atomic writes.** Backups are written to a temporary file and replaced, so an interrupted scan does not leave a partial baseline.
- **Safe reporting.** Device names and configuration diffs are HTML-escaped before being written to the report.
- **Small dependencies.** The core uses only the standard library. Netmiko is an optional extra for live devices.

## Tests

```powershell
python -m pytest
```

```text
39 passed
```

The suite covers inventory validation, backup collisions, line-ending normalization, diff behavior, every compliance rule, transport errors, report escaping, and CLI exit codes.

## Limitations and next steps

- Rules are Cisco IOS-oriented and should be adapted per platform.
- Scans run sequentially; add bounded concurrency for larger inventories.
- There is no remediation or configuration push.
- Inventory is JSON only; YAML and NSSH-style inventory are natural additions.
- A production version should add structured logging, retries, and a secret manager.
- A scheduled run could commit baselines to Git and open a pull request when drift appears.

## License

MIT. See [`LICENSE`](LICENSE).

---

**Cole Scott**
