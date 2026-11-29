"""Manage the project's native Claude Code settings.

Two settings are maintained in `.claude/settings.json`:

* **Commit attribution off** — `includeCoAuthoredBy = false` so Claude
  Code does not add AI co-author / "generated with" trailers to commits.
  This matches the shared commit conventions and is applied to every
  managed project.
* **Live-sync hook** — a `UserPromptSubmit` hook that runs `agentic
  sync` between turns (only when live sync is on). It runs before a
  prompt, never during tool execution.

The hook calls the launcher `agentic.sh` by its resolved absolute path,
never a bare `agentic`. The toolkit is installation-free: it is not on
`PATH` and has no console entry point a project can rely on, so a bare
command fails with "agentic: not found". The absolute path also lets the
hook work from any project directory. `agentic.sh` sits next to the
`agentic` package, so we locate it relative to this module.

Codex has no comparable per-turn hook we can rely on; for Codex the sync
happens at `agentic start` and on resume, and the commit conventions in
`AGENTS.md` govern attribution.

We merge into the settings file so existing settings are preserved, and
never touch a file we cannot parse or that is a symlink.
"""

from __future__ import annotations

import json
import shlex
from pathlib import Path
from typing import Callable

from .changeset import write_atomic

CLAUDE_SETTINGS = ".claude/settings.json"
# The pre-fix hook that assumed a global `agentic` on PATH. Recognized so
# startup and sync can replace it with the absolute-path form.
LEGACY_SYNC_COMMAND = "agentic sync"
_EVENT = "UserPromptSubmit"


def _script_path() -> Path:
    """Absolute path to the `agentic.sh` launcher.

    It is a sibling of the `agentic` package, which is how `agentic.sh`
    itself loads this code, so resolving relative to this module is
    correct no matter the current directory or how the tool was started.
    """
    return Path(__file__).resolve().parent.parent / "agentic.sh"


def sync_command(script: Path | None = None) -> str:
    """The live-sync hook command: the quoted launcher path plus `sync`.

    `shlex.quote` keeps the command correct when the path contains spaces
    or other shell metacharacters.
    """
    return f"{shlex.quote(str(script or _script_path()))} sync"


def _is_managed(command: str) -> bool:
    """True if `command` is a live-sync hook this toolkit installed.

    Matches the legacy bare form and any `agentic.sh … sync` invocation,
    so a moved or renamed checkout (a different absolute path) is still
    recognized and corrected. Unrelated hooks are left alone.
    """
    text = command.strip()
    if text == LEGACY_SYNC_COMMAND:
        return True
    parts = shlex.split(text) if text else []
    return len(parts) >= 2 and parts[-1] == "sync" and Path(parts[0]).name == "agentic.sh"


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


def _install_hook(data: dict, command: str) -> bool:
    """Normalize the live-sync hook to `command`, preserving other hooks.

    Removes any managed hook (stale or correct), then appends exactly one
    entry with the desired command. Re-running produces identical JSON, so
    `_edit_settings` reports no change — the operation is idempotent and
    also corrects an out-of-date command. Returns False only when the
    settings structure is not the shape we can safely edit.
    """
    hooks = data.setdefault("hooks", {})
    if not isinstance(hooks, dict):
        return False
    events = hooks.setdefault(_EVENT, [])
    if not isinstance(events, list):
        return False

    cleaned: list = []
    for group in events:
        if not isinstance(group, dict) or not isinstance(group.get("hooks"), list):
            cleaned.append(group)  # not our shape; leave untouched
            continue
        kept = [
            hook for hook in group["hooks"]
            if not (isinstance(hook, dict) and _is_managed(str(hook.get("command", ""))))
        ]
        if len(kept) == len(group["hooks"]):
            cleaned.append(group)  # nothing of ours here
        elif kept:
            group["hooks"] = kept
            cleaned.append(group)  # kept this group's unrelated hooks
        # else: the group held only our hook(s); drop the now-empty group

    cleaned.append({"hooks": [{"type": "command", "command": command}]})
    hooks[_EVENT] = cleaned
    return True


def ensure_claude_hook(project: Path, script: Path | None = None) -> bool:
    """Idempotently install or correct the live-sync hook.

    Writes the hook with the absolute launcher path and replaces any
    earlier form (including the legacy bare `agentic sync`).
    """
    command = sync_command(script)
    return _edit_settings(project, lambda data: _install_hook(data, command))


def disable_coauthor(project: Path) -> bool:
    """Idempotently turn off Claude Code's commit co-author attribution."""
    def _set(data: dict) -> bool:
        data["includeCoAuthoredBy"] = False
        return True

    return _edit_settings(project, _set)
