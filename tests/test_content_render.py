"""Tests for content loading, adapters, and rendering."""

from __future__ import annotations

from pathlib import Path

import pytest

from agentic.content import ContentRepository, ContentError, parse_frontmatter
from agentic.providers import available_providers, get_adapter
from agentic.render import RenderContext, render

SOURCE_ROOT = Path(__file__).resolve().parent.parent  # repo root = canonical source


def repo() -> ContentRepository:
    return ContentRepository(SOURCE_ROOT)


# -- frontmatter ----------------------------------------------------------
def test_parse_frontmatter_basic():
    meta, body = parse_frontmatter("---\nname: x\ndescription: hi: there\n---\nBODY\n")
    assert meta == {"name": "x", "description": "hi: there"}
    assert body == "BODY\n"


def test_parse_frontmatter_absent():
    meta, body = parse_frontmatter("no header here")
    assert meta == {} and body == "no header here"


# -- content --------------------------------------------------------------
def test_load_generic_profile_and_standards():
    r = repo()
    profile = r.load_profile("generic")
    assert profile.standards == (
        "core", "communication", "conventions", "workflows", "knowledge",
    )
    assert "reproduce-before-fix" in profile.skills
    core = r.assemble_standards(profile)
    assert "Engineering behaviour" in core
    assert "Simple English" in core              # communication rules
    assert "Comments and commit messages" in core  # conventions
    assert "Engineering workflows" in core
    assert "Project knowledge" in core


def test_load_skill_validates_name_and_description():
    skill = repo().load_skill("reproduce-before-fix")
    assert skill.name == "reproduce-before-fix"
    assert skill.description
    assert skill.raw.startswith("---\n")


def test_missing_content_raises():
    with pytest.raises(ContentError):
        repo().load_skill("does-not-exist")


# -- providers ------------------------------------------------------------
def test_both_providers_registered():
    assert set(available_providers()) == {"claude_code", "codex"}


def test_claude_emits_claude_md_and_skill_path():
    skills = [repo().load_skill("reproduce-before-fix")]
    a = get_adapter("claude_code")
    instr = a.instruction_targets()
    assert instr[0].path == "CLAUDE.md" and instr[0].payload == "@AGENTS.md"
    sk = a.skill_targets(skills)
    assert sk[0].path == ".claude/skills/reproduce-before-fix/SKILL.md"
    assert sk[0].kind == "owned"


def test_codex_reads_agents_natively_and_skill_path():
    skills = [repo().load_skill("reproduce-before-fix")]
    a = get_adapter("codex")
    assert a.instruction_targets() == []  # AGENTS.md read natively
    sk = a.skill_targets(skills)
    assert sk[0].path == ".agents/skills/reproduce-before-fix/SKILL.md"


# -- render ---------------------------------------------------------------
def test_render_full_target_set():
    r = repo()
    ctx = RenderContext(repo=r, profile=r.load_profile("generic"),
                        providers=["claude_code", "codex"])
    specs = {s.path: s for s in render(ctx)}
    # shared core + CLAUDE.md + both skill copies
    assert "AGENTS.md" in specs and specs["AGENTS.md"].block_id == "core"
    assert "CLAUDE.md" in specs
    assert ".claude/skills/reproduce-before-fix/SKILL.md" in specs
    assert ".agents/skills/reproduce-before-fix/SKILL.md" in specs
    # the same canonical SKILL.md is copied verbatim to both providers
    assert (
        specs[".claude/skills/reproduce-before-fix/SKILL.md"].payload
        == specs[".agents/skills/reproduce-before-fix/SKILL.md"].payload
    )
