"""Manage the project's native Claude Code settings.

Two settings are maintained:

* **Commit attribution off** — `includeCoAuthoredBy = false` in the
  shared `.claude/settings.json`, so Claude Code does not add AI
  co-author / "generated with" trailers to commits. This matches the
  shared commit conventions and is applied to every managed project.
* **Live-sync hook** — a `UserPromptSubmit` hook that runs `agentic
  sync` between turns (only when live sync is on). It runs before a
  prompt, never during tool execution. The hook holds this machine's
  launcher path, so it goes in `.claude/settings.local.json`, which is
  kept out of git. A hook in the shared file breaks on every other
  machine that checks out the project, so startup removes it from there.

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
import subprocess
from pathlib import Path
from typing import Callable

from .changeset import write_atomic

CLAUDE_SETTINGS = ".claude/settings.json"
CLAUDE_LOCAL_SETTINGS = ".claude/settings.local.json"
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


def _edit_settings(
    project: Path, mutate: Callable[[dict], bool], name: str = CLAUDE_SETTINGS,
    *, create: bool = True,
) -> bool:
    """Safely read, mutate, and write Claude settings. Returns True on change.

    Leaves a symlinked or unparseable settings file untouched. With
    `create=False`, a missing file stays missing.
    """
    path = project / name
    if path.is_symlink() or (not create and not path.is_file()):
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


def _remove_managed(data: dict) -> bool:
    """Drop every managed live-sync hook, and any group or event it empties."""
    hooks = data.get("hooks")
    if not isinstance(hooks, dict) or not isinstance(hooks.get(_EVENT), list):
        return False
    _install_hook(data, None)
    if not hooks[_EVENT]:
        del hooks[_EVENT]
    if not hooks:
        del data["hooks"]
    return True


def _ignore_locally(project: Path, name: str) -> None:
    """Keep `name` out of git through `.git/info/exclude` if nothing ignores it.

    Claude Code ignores `settings.local.json` only when it creates the file
    itself. The exclude file is local, so this changes no tracked file.
    """
    def git(*args: str) -> subprocess.CompletedProcess:
        return subprocess.run(["git", "-C", str(project), *args],
                              capture_output=True, text=True, timeout=10)
    try:
        if git("check-ignore", "-q", "--no-index", name).returncode != 1:
            return  # already ignored, or not a git repository
        exclude = git("rev-parse", "--git-path", "info/exclude")
        if exclude.returncode != 0:
            return
        path = Path(exclude.stdout.strip())
        path = path if path.is_absolute() else project / path
        path.parent.mkdir(parents=True, exist_ok=True)
        text = path.read_text("utf-8") if path.is_file() else ""
        separator = "" if not text or text.endswith("\n") else "\n"
        path.write_text(f"{text}{separator}/{name}\n", "utf-8")
    except (OSError, subprocess.SubprocessError):
        return


def _install_hook(data: dict, command: str | None) -> bool:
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

    if command is not None:
        cleaned.append({"hooks": [{"type": "command", "command": command}]})
    hooks[_EVENT] = cleaned
    return True


def ensure_claude_hook(project: Path, script: Path | None = None) -> bool:
    """Idempotently install or correct the live-sync hook.

    Writes the hook with this machine's absolute launcher path to the
    local settings file and replaces any earlier form there (including
    the legacy bare `agentic sync`). Removes managed hooks from the
    shared settings file, where another machine's path breaks the turn.
    """
    command = sync_command(script)
    moved = _edit_settings(project, _remove_managed, create=False)
    installed = _edit_settings(
        project, lambda data: _install_hook(data, command), CLAUDE_LOCAL_SETTINGS,
    )
    _ignore_locally(project, CLAUDE_LOCAL_SETTINGS)
    return moved or installed


def disable_coauthor(project: Path) -> bool:
    """Idempotently turn off Claude Code's commit co-author attribution."""
    def _set(data: dict) -> bool:
        data["includeCoAuthoredBy"] = False
        return True

    return _edit_settings(project, _set)
