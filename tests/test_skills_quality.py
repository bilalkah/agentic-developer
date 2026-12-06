"""Quality gates for canonical skills and profiles.

Ensures every capability skill is well-formed and discriminating enough
for native automatic selection (FR-P5), and that all deploy to both
providers.
"""

from __future__ import annotations

import re
import tomllib
from pathlib import Path

import pytest

from agentic.content import ContentRepository
from agentic.render import RenderContext, render

SOURCE_ROOT = Path(__file__).resolve().parent.parent

# The eleven engineering capabilities (REQUIREMENTS §6.2 CAP-1..11).
EXPECTED_CAPABILITY_SKILLS = {
    "clarify-requirements",
    "design-architecture",
    "implement-in-scope",
    "explore-codebase",
    "research-technical",
    "explain-for-understanding",
    "reproduce-before-fix",
    "design-tests",
    "review-code",
    "write-concise-docs",
    "maintain-project-memory",
}

GENERIC_SKILLS = EXPECTED_CAPABILITY_SKILLS | {
    "brainstorming",
    "technical-blog-writing",
    "simple-english", "code-commenting", "git-commits", "docker-dev-environments",
    "docker-compose-patterns", "implementation-planning", "codebase-design",
    "programming-principles", "verification-before-completion", "property-based-testing",
    "secure-software-engineering", "c4-diagramming", "git-worktrees", "benchmark",
}
SYSTEMS_SKILLS = GENERIC_SKILLS | {
    "c-systems-programming", "gdb-debugging", "cmake", "make", "meson",
    "sanitizers", "valgrind", "strace-ltrace", "linux-perf", "elf-inspection",
    "abi-and-calling-conventions", "memory-model", "concurrency-debugging",
}
PROFILE_SKILLS = {
    "generic": GENERIC_SKILLS,
    "systems": SYSTEMS_SKILLS,
    "cpp": SYSTEMS_SKILLS | {"modern-cpp"},
    "postgresql": SYSTEMS_SKILLS | {"postgresql-development"},
    "web": GENERIC_SKILLS | {
        "frontend-design", "shadcn", "supabase", "supabase-postgres-best-practices",
    },
}


def repo() -> ContentRepository:
    return ContentRepository(SOURCE_ROOT)


@pytest.mark.parametrize("name", PROFILE_SKILLS)
def test_profile_covers_its_capabilities(name):
    assert set(repo().load_profile(name).skills) == PROFILE_SKILLS[name]


@pytest.mark.parametrize("name", PROFILE_SKILLS)
def test_every_profile_skill_loads_and_is_discriminating(name):
    r = repo()
    for skill in r.load_skills(r.load_profile(name)):
        # name matches directory (validated in loader) and kebab-case
        assert re.fullmatch(r"[a-z][a-z0-9-]+", skill.name), skill.name
        # a discriminating description with an explicit trigger: our
        # convention is to open with "Use ..." and state *when* it applies
        desc = skill.description
        assert len(desc) >= 60, f"{skill.name}: description too thin"
        assert desc.startswith("Use "), f"{skill.name}: no 'Use ...' trigger"
        cues = ("when", "before", "after", "at the start", "during")
        assert any(c in desc.lower() for c in cues), f"{skill.name}: no trigger cue"


def test_skill_descriptions_are_distinct():
    r = repo()
    descs = [s.description for s in r.load_skills(r.load_profile("generic"))]
    assert len(descs) == len(set(descs))  # no copy-paste duplicates


def test_only_selected_upstream_skills_are_exposed():
    selection = tomllib.loads((SOURCE_ROOT / "upstream/selection.toml").read_text())["skills"]
    exported = (SOURCE_ROOT / "upstream-skills")
    files = list(exported.rglob("SKILL.md"))
    assert {path.relative_to(exported).parts for path in files} == {
        (name, "SKILL.md") for name in selection
    }
    deployed = set().union(*PROFILE_SKILLS.values())
    local = {path.parent.name for path in (SOURCE_ROOT / "skills").glob("*/SKILL.md")}
    assert local.isdisjoint(selection)
    assert deployed == local | selection.keys()


@pytest.mark.parametrize("name", PROFILE_SKILLS)
def test_all_skills_and_references_deploy_to_both_providers(name):
    r = repo()
    profile = r.load_profile(name)
    ctx = RenderContext(repo=r, profile=profile,
                        providers=["claude_code", "codex"])
    files = {spec.path: spec.payload for spec in render(ctx)}
    for skill in r.load_skills(profile):
        for source in skill.source_dir.rglob("*.md"):
            relative = source.relative_to(skill.source_dir)
            for provider in (".claude", ".agents"):
                assert files[f"{provider}/skills/{skill.name}/{relative}"] == source.read_text()
