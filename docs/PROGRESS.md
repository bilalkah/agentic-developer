# Progress

- `agentic install` refreshes central content. `agentic init` and
  `agentic update` sync instructions and skills while preserving conflicts
  and project memory.
- The `generic`, `systems`, `cpp`, `postgresql`, and `web` profiles deploy local skills
  and selected upstream skills to Claude Code and Codex's native directories.
  See `SKILLS.md` for sources and the update workflow.
- All profiles include skills for progressive technical explanation,
  evidence-led engineering reports, and maintained developer and release docs.
- `agentic.sh start` runs directly from the checkout. It detects the repository and profile, initializes or
  refreshes approved project content, checks upstream revisions in the
  background, and opens the native provider session. Optional update
  failures and local sync conflicts leave the current session usable.
- `agentic verify` runs the checks configured in `.agentic/config.toml`.
- `agentic sync` is a quiet, change-detected form of `update` for live
  sessions. With `[sync] live = true`, `start`/`update` install a native
  Claude Code `UserPromptSubmit` hook that runs it between turns. It
  no-ops when the checkout is unchanged, keeps conflicts, never writes
  over edits, and never restarts a session. Its notice points to
  `/reload-skills` for changed skills; changed `AGENTS.md`/`CLAUDE.md`
  reach the model through the hook context. Codex syncs at start/resume
  (no per-turn hook).

See `README.md` for daily usage. Run the software checks for these commands
with `python -m pytest -q --ignore=tests/test_evaluate.py`.

Automatic cross-provider collaboration is deferred pending verification
of its permission boundaries.
