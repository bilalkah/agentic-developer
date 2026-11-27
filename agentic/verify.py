"""Deterministic verification (no AI).

`agentic verify` runs the quality checks configured in the project's
`.agentic/config.toml`. Each check is a shell command with an optional
timeout. A missing tool or a timeout is reported, never counted as a
pass. The command exits non-zero if any required check fails.

Example config::

    [[checks]]
    name = "tests"
    command = ".venv/bin/pytest -q"
    timeout = 600

    [[checks]]
    name = "lint"
    command = "ruff check ."
    optional = true
"""

from __future__ import annotations

import subprocess
from dataclasses import dataclass
from pathlib import Path

PASS = "pass"
FAIL = "fail"
TIMEOUT = "timeout"
MISSING = "missing-tool"

_DEFAULT_TIMEOUT = 600


@dataclass(frozen=True)
class Check:
    name: str
    command: str
    optional: bool = False
    timeout: int = _DEFAULT_TIMEOUT


@dataclass
class CheckResult:
    check: Check
    status: str
    exit_code: int | None
    duration_s: float

    @property
    def ok(self) -> bool:
        return self.status == PASS or self.check.optional


def load_checks(raw: list[dict]) -> list[Check]:
    checks: list[Check] = []
    for item in raw:
        if "name" not in item or "command" not in item:
            raise ValueError("each check needs 'name' and 'command'")
        checks.append(
            Check(
                name=item["name"],
                command=item["command"],
                optional=bool(item.get("optional", False)),
                timeout=int(item.get("timeout", _DEFAULT_TIMEOUT)),
            )
        )
    return checks


def run_check(check: Check, cwd: Path, clock) -> CheckResult:
    start = clock()
    try:
        proc = subprocess.run(
            check.command, shell=True, cwd=cwd,
            capture_output=True, text=True, timeout=check.timeout,
        )
    except subprocess.TimeoutExpired:
        return CheckResult(check, TIMEOUT, None, clock() - start)
    except FileNotFoundError:
        return CheckResult(check, MISSING, None, clock() - start)
    duration = clock() - start
    if proc.returncode == 127:  # shell: command not found
        return CheckResult(check, MISSING, 127, duration)
    status = PASS if proc.returncode == 0 else FAIL
    return CheckResult(check, status, proc.returncode, duration)


def run_checks(checks: list[Check], cwd: Path, clock=None) -> list[CheckResult]:
    import time

    clock = clock or time.monotonic
    return [run_check(c, cwd, clock) for c in checks]


def all_required_passed(results: list[CheckResult]) -> bool:
    return all(r.ok for r in results)
