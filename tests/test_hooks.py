"""Tests for native hook installation (agentic.hooks)."""

from __future__ import annotations

import json
from pathlib import Path

from agentic.hooks import (
    LEGACY_SYNC_COMMAND,
    _script_path,
    disable_coauthor,
    ensure_claude_hook,
    sync_command,
)


def _settings(project: Path) -> dict:
    return json.loads((project / ".claude/settings.json").read_text("utf-8"))


def _commands(project: Path) -> list[str]:
    data = _settings(project)
    return [h["command"] for g in data["hooks"]["UserPromptSubmit"] for h in g["hooks"]]


def test_installs_hook_into_empty_project(tmp_path: Path):
    assert ensure_claude_hook(tmp_path) is True
    assert sync_command() in _commands(tmp_path)


def test_hook_uses_absolute_launcher_path_not_bare_command(tmp_path: Path):
    # Regression: the hook must not depend on a global `agentic` on PATH.
    assert ensure_claude_hook(tmp_path) is True
    (command,) = _commands(tmp_path)
    assert command != LEGACY_SYNC_COMMAND
    assert command.endswith(" sync")
    script = _script_path()
    assert script.is_absolute() and script.name == "agentic.sh"
    assert str(script) in command


def test_command_quotes_paths_with_spaces(tmp_path: Path):
    spaced = tmp_path / "my project" / "agentic.sh"
    command = sync_command(spaced)
    # The quoted path survives a shell round-trip as a single argument.
    import shlex
    parts = shlex.split(command)
    assert parts == [str(spaced), "sync"]


def test_installs_hook_with_spaced_path(tmp_path: Path):
    spaced = tmp_path / "a b c" / "agentic.sh"
    assert ensure_claude_hook(tmp_path, script=spaced) is True
    assert _commands(tmp_path) == [sync_command(spaced)]


def test_is_idempotent(tmp_path: Path):
    assert ensure_claude_hook(tmp_path) is True
    before = (tmp_path / ".claude/settings.json").read_bytes()
    assert ensure_claude_hook(tmp_path) is False  # no change
    assert (tmp_path / ".claude/settings.json").read_bytes() == before


def test_corrects_legacy_bare_command(tmp_path: Path):
    (tmp_path / ".claude").mkdir()
    (tmp_path / ".claude/settings.json").write_text(json.dumps({
        "hooks": {"UserPromptSubmit": [
            {"hooks": [{"type": "command", "command": LEGACY_SYNC_COMMAND}]}
        ]},
    }))
    assert ensure_claude_hook(tmp_path) is True
    commands = _commands(tmp_path)
    assert LEGACY_SYNC_COMMAND not in commands
    assert commands == [sync_command()]  # replaced in place, no duplicate


def test_corrects_stale_absolute_path(tmp_path: Path):
    old = tmp_path / "old location" / "agentic.sh"
    new = tmp_path / "new location" / "agentic.sh"
    assert ensure_claude_hook(tmp_path, script=old) is True
    assert ensure_claude_hook(tmp_path, script=new) is True  # path changed
    assert _commands(tmp_path) == [sync_command(new)]


def test_preserves_existing_settings_and_hooks(tmp_path: Path):
    (tmp_path / ".claude").mkdir()
    (tmp_path / ".claude/settings.json").write_text(json.dumps({
        "model": "opus",
        "hooks": {"UserPromptSubmit": [
            {"hooks": [{"type": "command", "command": "echo other"}]}
        ]},
    }))
    assert ensure_claude_hook(tmp_path) is True
    data = _settings(tmp_path)
    assert data["model"] == "opus"  # untouched
    commands = _commands(tmp_path)
    assert "echo other" in commands and sync_command() in commands


def test_preserves_unrelated_hook_in_same_group(tmp_path: Path):
    # Our hook shares a group with an unrelated one; the unrelated one stays.
    (tmp_path / ".claude").mkdir()
    (tmp_path / ".claude/settings.json").write_text(json.dumps({
        "hooks": {"UserPromptSubmit": [
            {"hooks": [
                {"type": "command", "command": "echo other"},
                {"type": "command", "command": LEGACY_SYNC_COMMAND},
            ]}
        ]},
    }))
    assert ensure_claude_hook(tmp_path) is True
    commands = _commands(tmp_path)
    assert "echo other" in commands
    assert sync_command() in commands and LEGACY_SYNC_COMMAND not in commands


def test_preserves_other_event_hooks(tmp_path: Path):
    (tmp_path / ".claude").mkdir()
    (tmp_path / ".claude/settings.json").write_text(json.dumps({
        "hooks": {
            "PostToolUse": [{"hooks": [{"type": "command", "command": "echo post"}]}],
        },
    }))
    assert ensure_claude_hook(tmp_path) is True
    data = _settings(tmp_path)
    post = [h["command"] for g in data["hooks"]["PostToolUse"] for h in g["hooks"]]
    assert post == ["echo post"]
    assert sync_command() in _commands(tmp_path)


def test_leaves_unparseable_settings_untouched(tmp_path: Path):
    (tmp_path / ".claude").mkdir()
    bad = tmp_path / ".claude/settings.json"
    bad.write_text("{ not json")
    assert ensure_claude_hook(tmp_path) is False
    assert bad.read_text() == "{ not json"


def test_disable_coauthor_sets_flag_and_is_idempotent(tmp_path: Path):
    assert disable_coauthor(tmp_path) is True
    assert _settings(tmp_path)["includeCoAuthoredBy"] is False
    assert disable_coauthor(tmp_path) is False  # already off


def test_coauthor_and_hook_coexist_and_preserve_settings(tmp_path: Path):
    (tmp_path / ".claude").mkdir()
    (tmp_path / ".claude/settings.json").write_text(json.dumps({"model": "opus"}))
    assert disable_coauthor(tmp_path) is True
    assert ensure_claude_hook(tmp_path) is True
    data = _settings(tmp_path)
    assert data["model"] == "opus"
    assert data["includeCoAuthoredBy"] is False
    assert sync_command() in _commands(tmp_path)


def test_disable_coauthor_leaves_unparseable_untouched(tmp_path: Path):
    (tmp_path / ".claude").mkdir()
    bad = tmp_path / ".claude/settings.json"
    bad.write_text("{ not json")
    assert disable_coauthor(tmp_path) is False
    assert bad.read_text() == "{ not json"


def test_refuses_symlinked_settings(tmp_path: Path):
    (tmp_path / ".claude").mkdir()
    outside = tmp_path / "outside.json"
    outside.write_text("{}")
    link = tmp_path / ".claude/settings.json"
    link.symlink_to(outside)
    assert ensure_claude_hook(tmp_path) is False
