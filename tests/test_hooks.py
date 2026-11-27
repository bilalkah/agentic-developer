"""Tests for native hook installation (agentic.hooks)."""

from __future__ import annotations

import json
from pathlib import Path

from agentic.hooks import SYNC_COMMAND, disable_coauthor, ensure_claude_hook


def _settings(project: Path) -> dict:
    return json.loads((project / ".claude/settings.json").read_text("utf-8"))


def test_installs_hook_into_empty_project(tmp_path: Path):
    assert ensure_claude_hook(tmp_path) is True
    data = _settings(tmp_path)
    groups = data["hooks"]["UserPromptSubmit"]
    commands = [h["command"] for g in groups for h in g["hooks"]]
    assert any(SYNC_COMMAND in c for c in commands)


def test_is_idempotent(tmp_path: Path):
    assert ensure_claude_hook(tmp_path) is True
    before = (tmp_path / ".claude/settings.json").read_bytes()
    assert ensure_claude_hook(tmp_path) is False  # no change
    assert (tmp_path / ".claude/settings.json").read_bytes() == before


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
    commands = [h["command"] for g in data["hooks"]["UserPromptSubmit"]
                for h in g["hooks"]]
    assert "echo other" in commands and any(SYNC_COMMAND in c for c in commands)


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
    commands = [h["command"] for g in data["hooks"]["UserPromptSubmit"]
                for h in g["hooks"]]
    assert any(SYNC_COMMAND in c for c in commands)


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
