"""Project-memory scaffolding (ARCHITECTURE AD-11).

The toolkit scaffolds missing memory documents with minimal templates
and validates their presence. It **never** overwrites existing project
knowledge (FR-K6/K7) — these files belong to the developer, not the
toolkit, so they are not tracked in the manifest.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .changeset import PathEscapeError, write_atomic

_TEMPLATES: dict[str, str] = {
    "docs/DECISIONS.md": (
        "# Decisions\n\n"
        "Significant decisions and their rationale. One entry per\n"
        "decision; keep it short.\n\n"
        "<!-- Example:\n"
        "## <date> — <decision>\n"
        "**Context:** …  **Decision:** …  **Why:** …\n"
        "-->\n"
    ),
    "docs/PROGRESS.md": (
        "# Progress\n\n"
        "Current state, what works, and open issues. Reconcile against\n"
        "the actual repository/git state when resuming.\n\n"
        "## Status\n\n- (nothing recorded yet)\n\n"
        "## Open issues\n\n- (none)\n"
    ),
    "docs/ARCHITECTURE.md": (
        "# Architecture\n\n"
        "How the system is structured and why. Keep synchronized with\n"
        "the implementation.\n"
    ),
}


@dataclass
class MemoryReport:
    created: list[str]
    existing: list[str]


class MemoryManager:
    def __init__(self, project_root: Path):
        self.root = Path(project_root)

    def scaffold(self) -> MemoryReport:
        created, existing = [], []
        for rel, template in _TEMPLATES.items():
            path = self.root / rel
            if path.exists():
                existing.append(rel)
                continue
            if not path.resolve().is_relative_to(self.root.resolve()):
                raise PathEscapeError(f"memory file is outside the project: {path}")
            write_atomic(path, template)
            created.append(rel)
        return MemoryReport(created=sorted(created), existing=sorted(existing))

    def validate(self) -> list[str]:
        """Return a list of issues (missing or empty memory documents)."""
        issues: list[str] = []
        for rel in _TEMPLATES:
            path = self.root / rel
            if not path.exists():
                issues.append(f"missing: {rel}")
            elif not path.read_text("utf-8").strip():
                issues.append(f"empty: {rel}")
        return issues
