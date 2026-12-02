from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Device:
    """A network device from the inventory."""

    name: str
    host: str
    platform: str = "cisco_ios"
    username: str = "netadmin"
    port: int = 22
    password_env: str = "NETOPS_PASSWORD"
    secret_env: str | None = None
    timeout: int = 15
    command: str = "show running-config"


@dataclass(frozen=True)
class Check:
    """The result of one compliance rule."""

    rule_id: str
    title: str
    severity: str
    passed: bool
    detail: str


@dataclass
class DeviceScan:
    """Everything collected for one device."""

    name: str
    host: str
    config: str = ""
    error: str | None = None
    backup_path: str | None = None
    baseline_missing: bool = False
    drifted: bool = False
    diff: str = ""
    checks: list[Check] = field(default_factory=list)

    @property
    def failed_checks(self) -> list[Check]:
        return [check for check in self.checks if not check.passed]

    @property
    def passed(self) -> bool:
        return self.error is None and not self.failed_checks
