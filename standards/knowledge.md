## Project knowledge

Treat `docs/` as the project's persistent memory. Keep it concise,
factual, and current.

- At the start of work, recover the relevant memory: read
  `docs/DECISIONS.md`, `docs/PROGRESS.md`, and `docs/ARCHITECTURE.md`
  as needed. Do not ask the developer to repeat decisions already
  recorded there.
- When resuming unfinished work, reconcile what the notes claim against
  the actual repository and git state before continuing. Trust the
  code; surface any discrepancy.
- Record significant decisions and their rationale in
  `docs/DECISIONS.md`. Keep current progress, constraints, and open
  issues in `docs/PROGRESS.md`. Do this as part of the work; the
  developer should not have to ask you to save progress.

### Documentation describes the current state

- The source code and verified behaviour are the primary evidence.
  Verify documentation against the current implementation when it
  matters.
- When an implementation or decision changes, update the documentation
  to describe the new state. Replace outdated descriptions; do not leave
  them beside the new ones.
- Remove superseded plans, obsolete instructions, and resolved blockers.
  Do not keep a chronological change log inside architecture or
  requirements documents. Use git history for the historical record.
- Keep historical rationale only when it still affects a current
  decision.
- Load only the documentation relevant to the task, to conserve context.
