"""Start a native provider session in the selected project."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

from .providers import available_providers, get_adapter

AUTH_TIMEOUT = 10


def start(project: Path, provider: str | None, out) -> int:
    if not project.is_dir():
        print(f"Project directory does not exist: {project}", file=out)
        return 2

    requested = [provider] if provider else available_providers()
    adapters = [get_adapter(name) for name in requested]
    installed = {
        adapter.name: Path(executable).absolute()
        for adapter in adapters
        if (executable := shutil.which(adapter.executable)) is not None
    }
    choices = [adapter for adapter in adapters if adapter.name in installed]
    if not choices:
        missing = " or ".join(f"`{adapter.executable}`" for adapter in adapters)
        print(f"Provider unavailable. Install {missing} and put it on PATH.", file=out)
        return 2

    if len(choices) == 1:
        selected = choices[0]
    else:
        print("Choose the primary agent:", file=out)
        options = {str(number): adapter for number, adapter in enumerate(choices, start=1)}
        for number, adapter in options.items():
            print(f"  {number}. {adapter.label}", file=out)
        print(f"Enter {' or '.join(options)}: ", end="", file=out, flush=True)
        choice = sys.stdin.readline().strip()
        if choice not in options:
            print("\nChoose a listed number or run `agentic start --provider` "
                  "with claude_code or codex.", file=out)
            return 2
        selected = options[choice]

    executable = installed[selected.name]
    login = " ".join((selected.executable, *selected.login_args))
    status_command = " ".join((selected.executable, *selected.status_args))
    try:
        status = subprocess.run(
            [str(executable), *selected.status_args],
            cwd=project, stdin=subprocess.DEVNULL,
            capture_output=True, text=True, errors="replace", timeout=AUTH_TIMEOUT,
        )
    except subprocess.TimeoutExpired:
        print(f"{selected.label} login check timed out. Run `{status_command}` "
              "to check your login.", file=out)
        return 1
    except OSError as exc:
        print(f"Could not run {selected.label}: {exc}", file=out)
        return 1

    if status.returncode != 0:
        print(f"{selected.label} login check failed. Run `{status_command}` "
              f"for details and sign in with `{login}`.", file=out)
        return 1
    if not selected.has_subscription(status.stdout, status.stderr):
        print(f"{selected.label} did not report a subscription login. "
              f"Sign in with `{login}`.", file=out)
        return 1

    # Let the provider own the terminal, signals, and session from here.
    previous = Path.cwd()
    try:
        os.chdir(project)
        os.execv(executable, [str(executable)])
    except OSError as exc:
        os.chdir(previous)
        print(f"Could not start {selected.label}: {exc}", file=out)
        return 1
