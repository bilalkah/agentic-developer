"""Integration tests for the CLI (init/update) — AC-1, AC-3, AC-21."""

from __future__ import annotations

import io
from pathlib import Path

import pytest

from agentic import blocks
from agentic.cli import main

SOURCE_ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture(autouse=True)
def _source_env(monkeypatch):
    monkeypatch.setenv("AGENTIC_SOURCE_ROOT", str(SOURCE_ROOT))


def run(*argv: str) -> tuple[int, str]:
    buf = io.StringIO()
    code = main(list(argv), out=buf)
    return code, buf.getvalue()


def test_init_creates_all_provider_files(tmp_path: Path):
    code, out = run("init", "--path", str(tmp_path))
    assert code == 0, out
    for rel in [
        "AGENTS.md",
        "CLAUDE.md",
        ".claude/skills/reproduce-before-fix/SKILL.md",
        ".agents/skills/reproduce-before-fix/SKILL.md",
        ".agentic/config.toml",
        ".agentic/manifest.json",
        "docs/DECISIONS.md",
        "docs/PROGRESS.md",
    ]:
        assert (tmp_path / rel).exists(), f"missing {rel}\n{out}"
    # AGENTS core block present and valid
    assert blocks.find((tmp_path / "AGENTS.md").read_text(), "core") is not None
    # the same SKILL.md deployed to both providers
    assert (
        (tmp_path / ".claude/skills/reproduce-before-fix/SKILL.md").read_text()
        == (tmp_path / ".agents/skills/reproduce-before-fix/SKILL.md").read_text()
    )


def test_init_preserves_preexisting_instructions(tmp_path: Path):
    (tmp_path / "AGENTS.md").write_text("# My own AGENTS\n\nHand-written rules.\n")
    code, out = run("init", "--path", str(tmp_path))
    assert code == 0, out
    text = (tmp_path / "AGENTS.md").read_text()
    assert "# My own AGENTS" in text and "Hand-written rules." in text
    assert blocks.find(text, "core") is not None  # block appended, nothing lost


def test_init_preserves_existing_native_import(tmp_path: Path):
    instructions = tmp_path / "CLAUDE.md"
    instructions.write_text("@AGENTS.md\n")
    code, out = run("init", "--path", str(tmp_path))
    assert code == 0, out
    assert instructions.read_text() == "@AGENTS.md\n"


def test_init_invalid_profile_can_be_retried(tmp_path: Path):
    code, out = run("init", "--path", str(tmp_path), "--profile", "unknown")
    assert code == 2 and "profile not found" in out
    assert not (tmp_path / ".agentic").exists()
    code, out = run("init", "--path", str(tmp_path), "--profile", "cpp")
    assert code == 0, out


def test_init_rejects_symlinked_config_directory(tmp_path: Path):
    project = tmp_path / "work"
    project.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    (project / ".agentic").symlink_to(outside)
    code, out = run("init", "--path", str(project))
    assert code == 2 and "Could not init" in out
    assert list(outside.iterdir()) == []
    assert not (project / "AGENTS.md").exists()


def test_install_refreshes_central_content(tmp_path: Path, monkeypatch):
    monkeypatch.delenv("AGENTIC_SOURCE_ROOT")
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "data"))
    central = tmp_path / "data/agentic-developer"
    relative_skill = "postgresql-development/references/extension-conventions.md"
    reference = central / "upstream-skills" / relative_skill
    reference.parent.mkdir(parents=True)
    reference.write_text("previous canonical content")
    code, out = run("install")
    assert code == 0, out
    assert reference.read_bytes() == (SOURCE_ROOT / reference.relative_to(central)).read_bytes()
    project = tmp_path / "project"
    code, out = run("init", "--path", str(project), "--profile", "postgresql")
    assert code == 0, out
    for provider in (".claude", ".agents"):
        assert (project / provider / "skills" / relative_skill).read_bytes() == reference.read_bytes()


def test_update_keeps_existing_codex_skill_location(tmp_path: Path):
    skills = tmp_path / ".codex/skills"
    skills.mkdir(parents=True)
    code, out = run("init", "--path", str(tmp_path))
    assert code == 0, out
    other_skill = tmp_path / ".agents/skills/custom/SKILL.md"
    other_skill.parent.mkdir(parents=True)
    other_skill.write_text("custom skill")
    skill = skills / "git-commits/SKILL.md"
    skill.write_text("user changes")
    code, out = run("update", "--path", str(tmp_path))
    assert code == 1 and "conflict" in out
    assert skill.read_text() == "user changes"
    assert other_skill.read_text() == "custom skill"
    assert not (tmp_path / ".agents/skills/git-commits").exists()


def test_update_is_idempotent(tmp_path: Path):
    run("init", "--path", str(tmp_path))
    manifest_before = (tmp_path / ".agentic/manifest.json").read_bytes()
    agents_before = (tmp_path / "AGENTS.md").read_bytes()
    code, out = run("update", "--path", str(tmp_path))
    assert code == 0, out
    assert "unchanged" in out
    assert (tmp_path / ".agentic/manifest.json").read_bytes() == manifest_before
    assert (tmp_path / "AGENTS.md").read_bytes() == agents_before


def test_update_detects_in_block_conflict(tmp_path: Path):
    run("init", "--path", str(tmp_path))
    agents = tmp_path / "AGENTS.md"
    block = blocks.find(agents.read_text(), "core")
    agents.write_text(agents.read_text().replace(block.body, block.body + "\nHAND EDIT"))
    code, out = run("update", "--path", str(tmp_path))
    assert code == 1, out  # unresolved conflict signalled
    assert "CONFLICT" in out
    assert "HAND EDIT" in agents.read_text()  # preserved


def test_update_requires_init(tmp_path: Path):
    code, out = run("update", "--path", str(tmp_path))
    assert code == 2 and "init" in out


def test_unknown_provider_fails_cleanly(tmp_path: Path):
    (tmp_path / ".agentic").mkdir()
    (tmp_path / ".agentic/config.toml").write_text(
        'profile = "generic"\nproviders = ["bogus"]\n'
    )
    code, out = run("update", "--path", str(tmp_path))
    assert code == 2 and "Configuration error" in out  # no traceback


def test_update_dry_run_writes_nothing(tmp_path: Path):
    run("init", "--path", str(tmp_path))
    agents_before = (tmp_path / "AGENTS.md").read_bytes()
    code, out = run("update", "--path", str(tmp_path), "--dry-run")
    assert code == 0 and "nothing written" in out
    assert (tmp_path / "AGENTS.md").read_bytes() == agents_before


def test_init_dry_run_writes_nothing(tmp_path: Path):
    code, out = run("init", "--path", str(tmp_path), "--dry-run")
    assert code == 0, out
    # a dry-run init on a fresh project must not create anything
    assert not (tmp_path / ".agentic").exists()
    assert not (tmp_path / "AGENTS.md").exists()
    assert "Would create" in out


def test_verify_reports_and_exit_codes(tmp_path: Path):
    run("init", "--path", str(tmp_path))
    cfg = tmp_path / ".agentic/config.toml"
    cfg.write_text(
        cfg.read_text()
        + '\n[[checks]]\nname = "ok"\ncommand = "true"\n'
        + '\n[[checks]]\nname = "bad"\ncommand = "false"\n'
    )
    code, out = run("verify", "--path", str(tmp_path))
    assert "pass" in out and "fail" in out
    assert code == 1  # a required check failed


def test_verify_optional_failure_does_not_fail(tmp_path: Path):
    run("init", "--path", str(tmp_path))
    cfg = tmp_path / ".agentic/config.toml"
    cfg.write_text(
        cfg.read_text()
        + '\n[[checks]]\nname = "opt"\ncommand = "false"\noptional = true\n'
    )
    code, out = run("verify", "--path", str(tmp_path))
    assert code == 0 and "passed" in out
