from __future__ import annotations

from netops.compliance import RULES, run_checks

COMPLIANT = """hostname CORE-SW01
service password-encryption
enable secret 9 $9$example$hash$value
no ip http server
banner motd ^C
Authorized access only.
^C
ip ssh version 2
ntp server 10.20.30.10
logging host 10.20.30.30
snmp-server community NetOpsRO RO 99
aaa new-model
line vty 0 15
 transport input ssh
 login local
end
"""


def failed_ids(config: str) -> set[str]:
    return {check.rule_id for check in run_checks(config) if not check.passed}


def test_compliant_config_passes_every_rule() -> None:
    checks = run_checks(COMPLIANT)

    assert len(checks) == len(RULES)
    assert all(check.passed for check in checks)


def test_detects_cleartext_enable_password() -> None:
    config = COMPLIANT.replace(
        "enable secret 9 $9$example$hash$value",
        "enable password Guest123",
    )

    assert "ENABLE-SECRET" in failed_ids(config)


def test_detects_telnet_on_vty_lines() -> None:
    config = COMPLIANT.replace(" transport input ssh", " transport input telnet ssh")

    assert "NO-TELNET" in failed_ids(config)


def test_detects_missing_transport_statement() -> None:
    config = COMPLIANT.replace(" transport input ssh\n", "")

    assert "NO-TELNET" in failed_ids(config)


def test_detects_default_snmp_community() -> None:
    config = COMPLIANT.replace(
        "snmp-server community NetOpsRO RO 99",
        "snmp-server community public RO",
    )

    assert "SNMP-DEFAULTS" in failed_ids(config)


def test_detects_missing_ntp() -> None:
    config = COMPLIANT.replace("ntp server 10.20.30.10\n", "")

    assert "NTP" in failed_ids(config)


def test_detects_missing_ssh_v2() -> None:
    config = COMPLIANT.replace("ip ssh version 2\n", "")

    assert "SSH-V2" in failed_ids(config)


def test_detects_http_server_enabled() -> None:
    config = COMPLIANT.replace("no ip http server\n", "")

    assert "HTTP-DISABLED" in failed_ids(config)


def test_detects_missing_banner() -> None:
    config = COMPLIANT.replace(
        "banner motd ^C\nAuthorized access only.\n^C\n",
        "",
    )

    assert "BANNER" in failed_ids(config)
