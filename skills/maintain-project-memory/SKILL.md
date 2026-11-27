---
name: maintain-project-memory
description: Use when resuming work or after completing a meaningful unit of work — to recover prior context from docs/ at the start, reconcile it against the actual repository and git state, and record significant decisions and progress without being asked.
---

# Maintain project memory

Apply at the boundaries of work: when picking it up and when putting it
down. Complements the always-on project-knowledge standard.

## On resuming

1. **Recover context** — read the relevant `docs/DECISIONS.md`,
   `docs/PROGRESS.md`, `docs/ARCHITECTURE.md`.
2. **Reconcile against reality** — compare what the notes claim to the
   actual code and `git` state. Trust the repository; surface any
   discrepancy before continuing.

## On finishing meaningful work

3. **Record decisions** and their rationale in `docs/DECISIONS.md`.
4. **Update progress and open issues** in `docs/PROGRESS.md`.
5. Do this as part of the work — the developer should not have to ask
   you to save progress.

## Guardrails

- Keep entries concise and factual; do not log every step.
- Never overwrite the developer's own notes; add to them.
