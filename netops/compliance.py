from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass

from .config import config_lines
from .models import Check

Lines = list[str]
Evaluator = Callable[[Lines], tuple[bool, str]]


@dataclass(frozen=True)
class Rule:
    rule_id: str
    title: str
    severity: str
    evaluate: Evaluator


def _matching(lines: Lines, pattern: str) -> list[str]:
    regex = re.compile(pattern, re.IGNORECASE)
    return [line for line in lines if regex.search(line)]


def _ssh_v2(lines: Lines) -> tuple[bool, str]:
    if _matching(lines, r"^\s*ip ssh version 2\s*$"):
        return True, "SSH version 2 is explicitly configured."
    return False, "Add 'ip ssh version 2'."


def _no_telnet(lines: Lines) -> tuple[bool, str]:
    transports = [
        line.strip() for line in lines if line.strip().lower().startswith("transport input")
    ]
    if not transports:
        return False, "No VTY 'transport input' statement was found."

    lowered = [line.lower() for line in transports]
    if any("telnet" in line or re.search(r"\ball\b", line) for line in lowered):
        return False, f"Telnet or all transports were found: {'; '.join(transports)}"
    if not all("ssh" in line for line in lowered):
        return False, "Not every VTY transport statement restricts access to SSH."
    return True, "VTY lines accept SSH only."


def _ntp(lines: Lines) -> tuple[bool, str]:
    if _matching(lines, r"^\s*ntp server\s+\S+"):
        return True, "At least one NTP server is configured."
    return False, "Add at least one 'ntp server' entry."


def _logging(lines: Lines) -> tuple[bool, str]:
    if _matching(lines, r"^\s*logging (host\s+)?\d{1,3}(\.\d{1,3}){3}"):
        return True, "Logs are sent to a remote collector."
    return False, "Configure a remote syslog host."


def _snmp_defaults(lines: Lines) -> tuple[bool, str]:
    weak = _matching(lines, r"^\s*snmp-server community\s+(public|private)\b")
    if weak:
        return False, f"Default SNMP community found: {'; '.join(weak)}"
    return True, "No default SNMP community is configured."


def _enable_secret(lines: Lines) -> tuple[bool, str]:
    if _matching(lines, r"^\s*enable password\s+"):
        return False, "A clear-text 'enable password' is configured."
    if _matching(lines, r"^\s*enable secret\s+\S+"):
        return True, "An enable secret is configured."
    return False, "Configure 'enable secret' instead of 'enable password'."


def _password_encryption(lines: Lines) -> tuple[bool, str]:
    if _matching(lines, r"^\s*service password-encryption\s*$"):
        return True, "Service password encryption is enabled."
    return False, "Add 'service password-encryption'."


def _login_control(lines: Lines) -> tuple[bool, str]:
    if _matching(lines, r"^\s*aaa new-model\s*$"):
        return True, "AAA is enabled."
    if _matching(lines, r"^\s*login local\s*$"):
        return True, "Local login is configured."
    return False, "Enable AAA or configure 'login local' on the VTY lines."


def _http_disabled(lines: Lines) -> tuple[bool, str]:
    if _matching(lines, r"^\s*no ip http server\s*$"):
        return True, "The HTTP server is disabled."
    return False, "Disable the HTTP server with 'no ip http server'."


def _banner(lines: Lines) -> tuple[bool, str]:
    if _matching(lines, r"^\s*banner (motd|login|exec)\s+"):
        return True, "A login banner is configured."
    return False, "Add a login banner."


RULES: tuple[Rule, ...] = (
    Rule("SSH-V2", "SSH version 2 enforced", "high", _ssh_v2),
    Rule("NO-TELNET", "Telnet disabled on VTY lines", "high", _no_telnet),
    Rule("NTP", "NTP server configured", "medium", _ntp),
    Rule("LOGGING", "Remote logging configured", "medium", _logging),
    Rule("SNMP-DEFAULTS", "No default SNMP community", "high", _snmp_defaults),
    Rule("ENABLE-SECRET", "Enable secret used", "high", _enable_secret),
    Rule("PASSWORD-ENCRYPTION", "Service password encryption enabled", "low", _password_encryption),
    Rule("LOGIN-CONTROL", "VTY login is controlled", "medium", _login_control),
    Rule("HTTP-DISABLED", "HTTP server disabled", "low", _http_disabled),
    Rule("BANNER", "Login banner configured", "low", _banner),
)


def run_checks(config: str) -> list[Check]:
    """Evaluate every compliance rule against a device configuration."""

    lines = config_lines(config)
    results: list[Check] = []

    for rule in RULES:
        passed, detail = rule.evaluate(lines)
        results.append(
            Check(
                rule_id=rule.rule_id,
                title=rule.title,
                severity=rule.severity,
                passed=passed,
                detail=detail,
            )
        )

    return results
