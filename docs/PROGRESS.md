# Progress

- `agentic install` refreshes central content. `agentic init` and
  `agentic update` sync instructions and skills while preserving conflicts
  and project memory.
- The `generic`, `systems`, `cpp`, and `postgresql` profiles deploy local skills
  and selected upstream skills to Claude Code and Codex's native directories.
  See `SKILLS.md` for sources and the update workflow.
- `agentic.sh start` runs directly from the checkout. It detects the repository and profile, initializes or
  refreshes approved project content, checks upstream revisions in the
  background, and opens the native provider session. Optional update
  failures and local sync conflicts leave the current session usable.
- `agentic verify` runs the checks configured in `.agentic/config.toml`.

See `README.md` for daily usage. Run the software checks for these commands
with `python -m pytest -q --ignore=tests/test_evaluate.py`.

Automatic cross-provider collaboration is deferred pending verification
of its permission boundaries.
