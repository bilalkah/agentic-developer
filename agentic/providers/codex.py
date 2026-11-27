"""Codex instructions, skills, and native login status."""

from __future__ import annotations

from pathlib import Path

from ..changeset import WriteSpec
from ..content import Skill
from .base import register


@register
class CodexAdapter:
    name = "codex"
    label = "Codex"
    executable = "codex"
    login_args = ("login",)
    status_args = ("login", "status")

    def __init__(self, project: Path | None = None) -> None:
        self.skill_dir = ".agents/skills"
        # Keep existing installations in place. Codex discovers this
        # path too, and keeping it avoids duplicate skills on update.
        if project is not None and (project / ".codex/skills").is_dir():
            self.skill_dir = ".codex/skills"

    def instruction_targets(self) -> list[WriteSpec]:
        return []  # AGENTS.md (shared) is read natively

    def skill_targets(self, skills: list[Skill]) -> list[WriteSpec]:
        return [
            WriteSpec(
                path=f"{self.skill_dir}/{s.name}/{rel}",
                kind="owned",
                payload=content,
            )
            for s in skills
            for rel, content in s.files
        ]

    def has_subscription(self, stdout: str, stderr: str) -> bool:
        return any(
            line.strip().startswith("Logged in using ChatGPT")
            for line in (*stdout.splitlines(), *stderr.splitlines())
        )
