"""Lightweight live synchronization for active sessions.

`agentic sync` is a cheap, change-detected form of `agentic update`,
meant to run between turns (for example from a provider hook). It reuses
the same render + ChangeSet path, so there is no new sync engine:

* It fingerprints the canonical source. When nothing changed since the
  last sync it returns immediately — no render, no writes, no output.
* When the source changed it applies the update, refusing to overwrite
  files the developer edited (``abort_on_conflict``).
* It is best-effort: callers run it inside a session and must never let
  it fail the turn.

It never restarts or interrupts a session. New skills are discovered by
the provider at start; resume the conversation natively to pick them up.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from . import sources
from .changeset import ChangeSet, write_atomic
from .config import CONFIG_NAME, ProjectConfig

SYNC_STATE = "sync-state.json"

# A callable (project, source_root, cfg) -> (profile_label, specs).
RenderSpecs = Callable[[Path, Path, ProjectConfig], tuple[str, list]]


@dataclass(frozen=True)
class SyncResult:
    checked: bool  # the project is an Agentic project and was examined
    changed: bool  # the source fingerprint differed, so work was done
    applied: bool  # files were written or removed
    conflict: bool  # a managed file was hand-edited; nothing overwritten
    profile: str
    count: int
    skills_changed: bool = False  # a skill file changed (→ /reload-skills)
    instructions_changed: bool = False  # AGENTS.md/CLAUDE.md changed (→ re-read)


def _classify_paths(paths: list[str]) -> tuple[bool, bool]:
    skills = any("skills/" in p for p in paths)
    instructions = any(
        Path(p).name in ("AGENTS.md", "CLAUDE.md") for p in paths
    )
    return skills, instructions


def _state_path(project: Path) -> Path:
    return project / ".agentic" / SYNC_STATE


def _read_state(project: Path) -> str | None:
    path = _state_path(project)
    if not path.is_file() or path.is_symlink():
        return None
    try:
        return json.loads(path.read_text("utf-8")).get("key")
    except (ValueError, OSError):
        return None


def _write_state(project: Path, key: str) -> None:
    write_atomic(_state_path(project), json.dumps({"key": key}) + "\n")


def _key(fingerprint: str, cfg: ProjectConfig) -> str:
    return f"{fingerprint}:{cfg.profile}:{','.join(cfg.providers)}"


def sync_project(
    project: Path, render_specs: RenderSpecs, *, source_root: Path | None = None
) -> SyncResult:
    """Sync one project if its canonical source changed."""
    cfg_path = project / ".agentic" / CONFIG_NAME
    if not cfg_path.is_file():
        return SyncResult(False, False, False, False, "", 0)

    root = source_root or sources.start_source_root()
    cfg = ProjectConfig.load(cfg_path)
    key = _key(sources.content_fingerprint(root), cfg)
    if _read_state(project) == key:
        return SyncResult(True, False, False, False, cfg.profile, 0)

    label, specs = render_specs(project, root, cfg)
    cs = ChangeSet(project, source_version=sources.source_version(root))
    report = cs.apply(specs, abort_on_conflict=True)
    _write_state(project, key)

    touched = report.written_paths + report.removed_paths
    skills_changed, instructions_changed = _classify_paths(touched)
    return SyncResult(
        checked=True,
        changed=True,
        applied=len(touched) > 0,
        conflict=bool(report.conflicts),
        profile=label,
        count=len(touched),
        skills_changed=skills_changed,
        instructions_changed=instructions_changed,
    )
