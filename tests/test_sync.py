"""Tests for live sync (agentic.sync, sources.content_fingerprint)."""

from __future__ import annotations

import io
import json
from pathlib import Path

import pytest

from agentic import sources, sync
from agentic.cli import _render_specs, main

SOURCE_ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture(autouse=True)
def _source_env(monkeypatch):
    monkeypatch.setenv("AGENTIC_SOURCE_ROOT", str(SOURCE_ROOT))


def _init(project: Path) -> None:
    main(["init", "--path", str(project)], out=io.StringIO())


def _state_file(project: Path) -> Path:
    return project / ".agentic" / sync.SYNC_STATE


# -- fingerprint ----------------------------------------------------------
def test_fingerprint_is_deterministic_and_content_sensitive(tmp_path: Path):
    (tmp_path / "standards").mkdir()
    f = tmp_path / "standards" / "core.md"
    f.write_text("one")
    a = sources.content_fingerprint(tmp_path)
    assert a == sources.content_fingerprint(tmp_path)  # deterministic
    f.write_text("two")
    assert sources.content_fingerprint(tmp_path) != a  # content change seen


# -- sync behaviour -------------------------------------------------------
def test_sync_noop_on_non_agentic_dir(tmp_path: Path):
    result = sync.sync_project(tmp_path, _render_specs)
    assert result.checked is False
    assert not _state_file(tmp_path).exists()


def test_first_sync_records_state_without_writing(tmp_path: Path):
    _init(tmp_path)  # already deploys everything
    result = sync.sync_project(tmp_path, _render_specs)
    assert result.changed is True and result.applied is False
    assert _state_file(tmp_path).exists()


def test_second_sync_is_silent_noop(tmp_path: Path):
    _init(tmp_path)
    sync.sync_project(tmp_path, _render_specs)  # records state
    result = sync.sync_project(tmp_path, _render_specs)
    assert result.changed is False and result.applied is False


def test_sync_reapplies_when_source_key_changed(tmp_path: Path):
    _init(tmp_path)
    sync.sync_project(tmp_path, _render_specs)
    # A deployed skill file goes missing and the fingerprint state is stale.
    missing = next(tmp_path.glob(".claude/skills/*/SKILL.md"))
    missing.unlink()
    _state_file(tmp_path).write_text(json.dumps({"key": "stale"}))
    result = sync.sync_project(tmp_path, _render_specs)
    assert result.changed is True and result.applied is True
    assert missing.exists()  # restored


def test_sync_never_overwrites_hand_edited_managed_block(tmp_path: Path):
    _init(tmp_path)
    sync.sync_project(tmp_path, _render_specs)
    agents = tmp_path / "AGENTS.md"
    from agentic import blocks

    core = blocks.find(agents.read_text(), "core")
    agents.write_text(agents.read_text().replace(core.body, core.body + "\nMINE"))
    _state_file(tmp_path).write_text(json.dumps({"key": "stale"}))
    result = sync.sync_project(tmp_path, _render_specs)
    assert result.conflict is True
    assert "MINE" in agents.read_text()  # preserved


def test_cli_sync_is_quiet_when_unchanged(tmp_path: Path):
    _init(tmp_path)
    buf = io.StringIO()
    main(["sync", "--path", str(tmp_path)], out=buf)  # first: records state
    buf = io.StringIO()
    code = main(["sync", "--path", str(tmp_path)], out=buf)
    assert code == 0 and buf.getvalue() == ""  # silent no-op


def test_cli_sync_recommends_native_reload_for_skills(tmp_path: Path):
    _init(tmp_path)
    main(["sync", "--path", str(tmp_path)], out=io.StringIO())  # record state
    next(tmp_path.glob(".claude/skills/*/SKILL.md")).unlink()
    _state_file(tmp_path).write_text(json.dumps({"key": "stale"}))
    buf = io.StringIO()
    main(["sync", "--path", str(tmp_path)], out=buf)
    assert "/reload-skills" in buf.getvalue()  # native, keeps the conversation


def test_cli_sync_never_raises_on_broken_project(tmp_path: Path):
    (tmp_path / ".agentic").mkdir()
    (tmp_path / ".agentic/config.toml").write_text("this is not : valid toml =")
    code = main(["sync", "--path", str(tmp_path)], out=io.StringIO())
    assert code == 0  # best-effort, never breaks a session
