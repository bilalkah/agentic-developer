"""Tests for ProjectConfig and MemoryManager."""

from __future__ import annotations

from pathlib import Path

import pytest

from agentic.config import ConfigError, ProjectConfig, default_template
from agentic.memory import MemoryManager


def test_config_template_roundtrips(tmp_path: Path):
    p = tmp_path / "config.toml"
    p.write_text(default_template())
    cfg = ProjectConfig.load(p)
    assert cfg.profile == "generic"
    assert cfg.providers == ["claude_code", "codex"]
    assert cfg.collaboration_enabled is False
    # Live sync is on by default; the template leaves `live` commented.
    assert cfg.sync_live is True


def test_sync_live_defaults_on_without_preference(tmp_path: Path):
    p = tmp_path / "config.toml"
    p.write_text('profile = "generic"\nproviders = ["codex"]\n')  # no [sync]
    assert ProjectConfig.load(p).sync_live is True


def test_explicit_sync_opt_out_is_preserved(tmp_path: Path):
    p = tmp_path / "config.toml"
    p.write_text('profile = "generic"\nproviders = ["codex"]\n'
                 "[sync]\nlive = false\n")
    assert ProjectConfig.load(p).sync_live is False


def test_explicit_sync_opt_in(tmp_path: Path):
    p = tmp_path / "config.toml"
    p.write_text('profile = "generic"\nproviders = ["codex"]\n'
                 "[sync]\nlive = true\n")
    assert ProjectConfig.load(p).sync_live is True


def test_config_rejects_bad_providers(tmp_path: Path):
    p = tmp_path / "config.toml"
    p.write_text('profile = "generic"\nproviders = []\n')
    with pytest.raises(ConfigError):
        ProjectConfig.load(p)


def test_config_missing_file(tmp_path: Path):
    with pytest.raises(ConfigError):
        ProjectConfig.load(tmp_path / "nope.toml")


def test_memory_scaffolds_missing_only(tmp_path: Path):
    mm = MemoryManager(tmp_path)
    report = mm.scaffold()
    assert "docs/DECISIONS.md" in report.created
    assert (tmp_path / "docs/PROGRESS.md").exists()
    assert mm.validate() == []


def test_memory_never_overwrites_existing(tmp_path: Path):
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs/DECISIONS.md").write_text("MY OWN DECISIONS")
    report = MemoryManager(tmp_path).scaffold()
    assert "docs/DECISIONS.md" in report.existing
    assert (tmp_path / "docs/DECISIONS.md").read_text() == "MY OWN DECISIONS"


def test_memory_validate_flags_empty(tmp_path: Path):
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs/DECISIONS.md").write_text("   ")
    issues = MemoryManager(tmp_path).validate()
    assert any("empty: docs/DECISIONS.md" in i for i in issues)
    assert any("missing: docs/PROGRESS.md" in i for i in issues)
