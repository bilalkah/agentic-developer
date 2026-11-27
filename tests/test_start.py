"""Exercise the launcher with local stand-ins for the provider CLIs."""

from __future__ import annotations

import hashlib
import io
import json
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from agentic import updates
from agentic.cli import main

SOURCE_ROOT = Path(__file__).resolve().parent.parent
CLAUDE_SUBSCRIPTION = '{"loggedIn": true, "authMethod": "claude.ai", "apiProvider": "firstParty"}'
CODEX_SUBSCRIPTION = "Logged in using ChatGPT"


def fake_provider(
    directory: Path, name: str, status: str, *, auth_exit: int = 0, session_exit: int = 0
) -> None:
    command = "'auth status'" if name == "claude" else "'login status'"
    executable = directory / name
    executable.write_text(
        "#!/bin/sh\n"
        f'if [ "$*" = {command} ]; then\n'
        '    printf "checked %s\\n" "$0" >> "$PROBE_LOG"\n'
        f"    printf '%s\\n' {shlex.quote(status)}\n"
        f"    exit {auth_exit}\n"
        "fi\n"
        '[ "$#" = 0 ] || exit 99\n'
        f'printf "%s in %s with %s\\n" {name} "$PWD" "$NATIVE_SESSION_SETTING"\n'
        f"exit {session_exit}\n"
    )
    executable.chmod(0o755)


@pytest.fixture
def launcher(tmp_path, monkeypatch):
    binaries = tmp_path / "bin"
    binaries.mkdir()
    probes = tmp_path / "probes"
    project = tmp_path / "existing project"
    project.mkdir()
    (project / "AGENTS.md").write_text("# Existing project instructions\n")
    monkeypatch.setenv("PATH", str(binaries))
    monkeypatch.setenv("PROBE_LOG", str(probes))
    monkeypatch.setenv("NATIVE_SESSION_SETTING", "inherited setting")
    monkeypatch.setenv("AGENTIC_SOURCE_ROOT", str(SOURCE_ROOT))
    monkeypatch.setenv("AGENTIC_OFFLINE", "1")

    def run(*args, choice=""):
        return subprocess.run(
            [sys.executable, "-m", "agentic.cli", "start", "--path", str(project), *args],
            cwd=SOURCE_ROOT,
            input=choice,
            capture_output=True,
            text=True,
            timeout=5,
        )

    return binaries, project, probes, run


@pytest.mark.parametrize(
    ("executable", "status"), [("claude", CLAUDE_SUBSCRIPTION), ("codex", CODEX_SUBSCRIPTION)]
)
def test_starts_only_installed_provider_and_preserves_exit_code(launcher, executable, status):
    binaries, project, probes, run = launcher
    fake_provider(binaries, executable, status, session_exit=7)
    result = run()
    assert result.returncode == 7
    assert result.stdout.splitlines() == [
        "Initialized Agentic Developer (generic).",
        f"{executable} in {project} with inherited setting",
    ]
    assert probes.read_text().splitlines() == [f"checked {binaries / executable}"]
    assert (project / "AGENTS.md").read_text().startswith("# Existing project instructions\n")
    assert (project / ".agentic/config.toml").is_file()


def test_prompt_selects_one_provider(launcher):
    binaries, project, probes, run = launcher
    fake_provider(binaries, "claude", CLAUDE_SUBSCRIPTION)
    fake_provider(binaries, "codex", CODEX_SUBSCRIPTION)
    result = run(choice="2\n")
    assert result.returncode == 0
    assert "1. Claude Code" in result.stdout
    assert "2. Codex" in result.stdout
    assert f"codex in {project}" in result.stdout
    assert probes.read_text().splitlines() == [f"checked {binaries / 'codex'}"]


def test_explicit_provider_skips_prompt(launcher):
    binaries, project, _, run = launcher
    fake_provider(binaries, "claude", CLAUDE_SUBSCRIPTION)
    fake_provider(binaries, "codex", CODEX_SUBSCRIPTION)
    result = run("--provider", "claude_code")
    assert result.returncode == 0
    assert result.stdout.endswith(f"claude in {project} with inherited setting\n")
    assert "Choose the primary agent" not in result.stdout


def test_no_choice_leaves_both_providers_unstarted(launcher):
    binaries, _, probes, run = launcher
    fake_provider(binaries, "claude", CLAUDE_SUBSCRIPTION)
    fake_provider(binaries, "codex", CODEX_SUBSCRIPTION)
    result = run()
    assert result.returncode == 2 and "--provider" in result.stdout
    assert not probes.exists()


def test_reports_missing_installations(launcher):
    binaries, _, _, run = launcher
    result = run()
    assert result.returncode == 2
    assert "Install `claude` or `codex`" in result.stdout
    fake_provider(binaries, "codex", CODEX_SUBSCRIPTION)
    result = run("--provider", "claude_code")
    assert result.returncode == 2 and "Install `claude`" in result.stdout


@pytest.mark.parametrize(
    ("provider", "executable", "status", "auth_exit", "message"),
    [
        ("claude_code", "claude", '{"loggedIn": false}', 1, "claude auth login"),
        ("claude_code", "claude", '{"loggedIn": true, "authMethod": "api_key"}', 0,
         "subscription login"),
        ("codex", "codex", "Not logged in", 1, "codex login status"),
        ("codex", "codex", "Logged in using an API key", 0, "subscription login"),
    ],
)
def test_auth_failure_never_launches_or_falls_back(
    launcher, provider, executable, status, auth_exit, message
):
    binaries, _, probes, run = launcher
    fake_provider(binaries, "claude", CLAUDE_SUBSCRIPTION)
    fake_provider(binaries, "codex", CODEX_SUBSCRIPTION)
    fake_provider(binaries, executable, status, auth_exit=auth_exit)
    result = run("--provider", provider)
    assert result.returncode == 1 and message in result.stdout
    assert "inherited setting" not in result.stdout
    assert probes.read_text().splitlines() == [f"checked {binaries / executable}"]


def test_reports_native_login_timeout(launcher, monkeypatch, capsys):
    binaries, project, _, _ = launcher
    fake_provider(binaries, "codex", CODEX_SUBSCRIPTION)

    def time_out(*args, **kwargs):
        raise subprocess.TimeoutExpired(args[0], kwargs["timeout"])

    monkeypatch.setattr("agentic.start.subprocess.run", time_out)
    assert main(["start", "--path", str(project)]) == 1
    assert "login check timed out" in capsys.readouterr().out


def test_checkout_launcher_detects_worktree_and_keeps_the_callers_directory(
    launcher, tmp_path, monkeypatch,
):
    binaries, project, _, _ = launcher
    fake_provider(binaries, "codex", CODEX_SUBSCRIPTION)
    (project / ".git").write_text("gitdir: /some/worktree\n")
    nested = project / "module"
    nested.mkdir()
    (nested / "extension.cc").touch()
    (nested / "Makefile").write_text("include $(shell pg_config --pgxs)\n")
    (project / "docs").mkdir()
    decisions = project / "docs/DECISIONS.md"
    decisions.write_text("Project knowledge\n")

    (binaries / "python3").symlink_to(Path(sys.executable).resolve())
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "unused-central-data"))
    monkeypatch.setenv("AGENTIC_SOURCE_ROOT", "/borrowed/source/must-not-win")
    monkeypatch.setenv("PYTHONPATH", str(nested))
    (nested / "agentic.py").write_text("raise RuntimeError('must not import from the project')\n")

    def launch():
        return subprocess.run(
            [str(SOURCE_ROOT / "agentic.sh"), "start"],
            cwd=nested, capture_output=True, text=True, timeout=5,
        )

    first = launch()
    assert first.returncode == 0, first.stderr
    assert "Initialized Agentic Developer (postgresql + C++)" in first.stdout
    assert f"codex in {nested}" in first.stdout
    assert not (nested / ".agentic").exists()
    assert 'profile = "auto"' in (project / ".agentic/config.toml").read_text()
    for provider in (".claude", ".agents"):
        for skill in ("postgresql-development", "modern-cpp"):
            assert (project / provider / "skills" / skill / "SKILL.md").is_file()
    assert decisions.read_text() == "Project knowledge\n"
    assert not (tmp_path / "unused-central-data").exists()
    second = launch()
    assert second.stdout == f"codex in {nested} with inherited setting\n"


def test_start_keeps_previous_project_files_on_a_conflict(launcher):
    binaries, project, _, run = launcher
    fake_provider(binaries, "codex", CODEX_SUBSCRIPTION)
    assert run().returncode == 0
    agents = project / "AGENTS.md"
    edited = agents.read_text().replace("Understand intent", "Local rule: understand intent")
    agents.write_text(edited)
    (project / "main.cpp").touch()

    result = run()
    assert result.returncode == 0
    assert "Project sync paused" in result.stdout and f"codex in {project}" in result.stdout
    assert agents.read_text() == edited
    assert not (project / ".agents/skills/modern-cpp").exists()


def test_start_syncs_approved_checkout_changes_and_keeps_last_project_copy(
    launcher, tmp_path, monkeypatch,
):
    binaries, project, _, run = launcher
    fake_provider(binaries, "codex", CODEX_SUBSCRIPTION)
    checkout = tmp_path / "checkout"
    for name in ("standards", "skills", "profiles", "upstream-skills"):
        shutil.copytree(SOURCE_ROOT / name, checkout / name)
    relative = "docker-compose-patterns/scripts/verify-compose.sh"
    script = checkout / "upstream-skills" / relative
    catalog = checkout / "upstream-skills/approved.json"
    original = script.read_bytes()
    installed = project / ".agents/skills" / relative
    monkeypatch.setenv("AGENTIC_SOURCE_ROOT", str(checkout))
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "data"))

    assert run().returncode == 0
    assert installed.read_bytes() == original
    reviewed = original + b"# reviewed update\n"
    script.write_bytes(reviewed)
    approval = json.loads(catalog.read_text())
    approval["files"][relative] = hashlib.sha256(reviewed).hexdigest()
    catalog.write_text(json.dumps(approval))
    result = run()
    assert result.returncode == 0 and "Updated project instructions and skills" in result.stdout
    assert installed.read_bytes() == reviewed
    assert not (tmp_path / "data").exists()

    script.write_bytes(b"unreviewed")
    result = run()
    assert result.returncode == 0 and "differ from the approved snapshot" in result.stdout
    assert installed.read_bytes() == reviewed


def test_start_caches_background_check_and_reports_once(tmp_path, monkeypatch):
    monkeypatch.delenv("AGENTIC_OFFLINE", raising=False)
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path))
    launched = []
    monkeypatch.setattr(updates.subprocess, "Popen", lambda args, **kw: launched.append(args))
    out = io.StringIO()
    updates.check_for_start(SOURCE_ROOT, out)
    assert len(launched) == 1 and not out.getvalue()

    Path(launched[0][-1]).write_text(json.dumps({"docker": "a" * 40}))
    updates.check_for_start(SOURCE_ROOT, out)
    updates.check_for_start(SOURCE_ROOT, out)
    assert len(launched) == 1
    assert out.getvalue().count("docker") == 1
