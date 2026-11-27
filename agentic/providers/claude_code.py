"""Claude Code adapter (ARCHITECTURE AD-3, AD-6).

Claude reads ``CLAUDE.md`` (which imports the shared ``AGENTS.md``) and
discovers skills under ``.claude/skills/<name>/SKILL.md``.
"""

from __future__ import annotations

import json
from pathlib import Path

from ..changeset import WriteSpec
from ..content import Skill
from .base import register


@register
class ClaudeCodeAdapter:
    name = "claude_code"
    label = "Claude Code"
    executable = "claude"
    login_args = ("auth", "login")
    status_args = ("auth", "status")

    def __init__(self, project: Path | None = None) -> None:
        self.project = project

    def instruction_targets(self) -> list[WriteSpec]:
        if self.project is not None:
            instructions = self.project / "CLAUDE.md"
            if (
                not instructions.is_symlink()
                and instructions.is_file()
                and instructions.read_text("utf-8").strip() == "@AGENTS.md"
            ):
                return []

        # CLAUDE.md imports AGENTS.md; the import line is a managed block
        # so a developer can add Claude-only notes around it freely.
        return [
            WriteSpec(
                path="CLAUDE.md",
                kind="block",
                block_id="import",
                payload="@AGENTS.md",
            )
        ]

    def skill_targets(self, skills: list[Skill]) -> list[WriteSpec]:
        return [
            WriteSpec(
                path=f".claude/skills/{s.name}/{rel}",
                kind="owned",
                payload=content,
            )
            for s in skills
            for rel, content in s.files
        ]

    def has_subscription(self, stdout: str, stderr: str) -> bool:
        try:
            status = json.loads(stdout)
        except json.JSONDecodeError:
            return False
        return (
            isinstance(status, dict)
            and status.get("loggedIn") is True
            and status.get("authMethod") in ("claude.ai", "oauth_token")
            and status.get("apiProvider") in (None, "firstParty")
        )
