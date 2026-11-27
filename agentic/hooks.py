"""Install native provider hooks that run `agentic sync` between turns.

Only Claude Code exposes a documented, verifiable prompt hook
(`UserPromptSubmit` in `.claude/settings.json`), so that is the one we
install. The hook runs before each prompt — never during tool execution
— keeping the project's instructions and skills current and surfacing a
short notice when they change.

Codex has no comparable per-turn hook we can rely on; for Codex the sync
happens at `agentic start` and when the session is resumed.

We merge into the settings file so existing settings are preserved, and
never touch a file we cannot parse.
"""

from __future__ import annotations

import json
from pathlib import Path

from .changeset import write_atomic

CLAUDE_SETTINGS = ".claude/settings.json"
SYNC_COMMAND = "agentic sync"
_EVENT = "UserPromptSubmit"


def _entry() -> dict:
    return {"hooks": [{"type": "command", "command": SYNC_COMMAND}]}


def _already_present(events: list) -> bool:
    for group in events:
        if not isinstance(group, dict):
            continue
        for hook in group.get("hooks", []):
            if isinstance(hook, dict) and SYNC_COMMAND in str(hook.get("command", "")):
                return True
    return False


def ensure_claude_hook(project: Path) -> bool:
    """Idempotently add the sync hook to the project's Claude settings.

    Returns True when the settings file was changed. Leaves a settings
    file we cannot parse untouched (returns False).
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

    hooks = data.setdefault("hooks", {})
    if not isinstance(hooks, dict):
        return False
    events = hooks.setdefault(_EVENT, [])
    if not isinstance(events, list):
        return False
    if _already_present(events):
        return False

    events.append(_entry())
    write_atomic(path, json.dumps(data, indent=2) + "\n")
    return True
