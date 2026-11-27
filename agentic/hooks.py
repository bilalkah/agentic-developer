"""Manage the project's native Claude Code settings.

Two settings are maintained in `.claude/settings.json`:

* **Commit attribution off** — `includeCoAuthoredBy = false` so Claude
  Code does not add AI co-author / "generated with" trailers to commits.
  This matches the shared commit conventions and is applied to every
  managed project.
* **Live-sync hook** — a `UserPromptSubmit` hook that runs `agentic
  sync` between turns (only when live sync is on). It runs before a
  prompt, never during tool execution.

Codex has no comparable per-turn hook we can rely on; for Codex the sync
happens at `agentic start` and on resume, and the commit conventions in
`AGENTS.md` govern attribution.

We merge into the settings file so existing settings are preserved, and
never touch a file we cannot parse or that is a symlink.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Callable

from .changeset import write_atomic

CLAUDE_SETTINGS = ".claude/settings.json"
SYNC_COMMAND = "agentic sync"
_EVENT = "UserPromptSubmit"


def _edit_settings(project: Path, mutate: Callable[[dict], bool]) -> bool:
    """Safely read, mutate, and write Claude settings. Returns True on change.

    Leaves a symlinked or unparseable settings file untouched.
    """
    path = project / CLAUDE_SETTINGS
    if path.is_symlink():
        return False
    data: dict = {}
    if path.is_file():
        try:
            data = json.loads(path.read_text("utf-8"))
        except (ValueError, OSError):
            return False
    if not isinstance(data, dict):
        return False

    before = json.dumps(data, sort_keys=True)
    if not mutate(data):
        return False
    if json.dumps(data, sort_keys=True) == before:
        return False  # already in the desired state
    write_atomic(path, json.dumps(data, indent=2) + "\n")
    return True


def _entry() -> dict:
    return {"hooks": [{"type": "command", "command": SYNC_COMMAND}]}


def _add_hook(data: dict) -> bool:
    hooks = data.setdefault("hooks", {})
    if not isinstance(hooks, dict):
        return False
    events = hooks.setdefault(_EVENT, [])
    if not isinstance(events, list):
        return False
    for group in events:
        if isinstance(group, dict):
            for hook in group.get("hooks", []):
                if isinstance(hook, dict) and SYNC_COMMAND in str(hook.get("command", "")):
                    return True  # already present; no change
    events.append(_entry())
    return True


def ensure_claude_hook(project: Path) -> bool:
    """Idempotently add the live-sync hook to the project's Claude settings."""
    return _edit_settings(project, _add_hook)


def disable_coauthor(project: Path) -> bool:
    """Idempotently turn off Claude Code's commit co-author attribution."""
    def _set(data: dict) -> bool:
        data["includeCoAuthoredBy"] = False
        return True

    return _edit_settings(project, _set)
