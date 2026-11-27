"""Renderer — canonical content → desired project artefacts (AD-2/3).

Produces the full list of :class:`WriteSpec` for a project given a
profile and the enabled providers:

* a shared ``AGENTS.md`` ``core`` block (both providers read it),
* each provider's instruction files (e.g. Claude's ``CLAUDE.md``),
* each selected ``SKILL.md`` copied into every provider's skills dir.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .changeset import WriteSpec
from .content import ContentRepository, Profile
from .providers import get_adapter


@dataclass
class RenderContext:
    repo: ContentRepository
    profile: Profile
    providers: list[str]
    project: Path | None = None


def render(ctx: RenderContext) -> list[WriteSpec]:
    specs: list[WriteSpec] = []

    # 1. Shared AGENTS.md core (judgment/scope/behaviour).
    core_body = ctx.repo.assemble_standards(ctx.profile)
    specs.append(
        WriteSpec(
            path="AGENTS.md", kind="block", block_id="core", payload=core_body
        )
    )

    # 2. Per-provider instruction files + native skill deployment.
    skills = ctx.repo.load_skills(ctx.profile)
    for provider in ctx.providers:
        adapter = get_adapter(provider, ctx.project)
        specs.extend(adapter.instruction_targets())
        specs.extend(adapter.skill_targets(skills))

    return specs
