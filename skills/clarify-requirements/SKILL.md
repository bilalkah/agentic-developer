---
name: clarify-requirements
description: Use at the start of a non-trivial, ambiguous, or high-impact request before implementing — when the goal, constraints, or acceptance criteria are unclear. Resolve what you can from the code and project memory first, then ask only the focused questions that remain.
---

# Clarify requirements

Apply before committing to a non-trivial change whose intent, scope, or
success criteria are not yet clear. Skip for small, unambiguous tasks.

## Procedure

1. **Investigate first.** Read the relevant code, docs, and
   `docs/` memory. Resolve as much ambiguity as you can without asking.
2. **State your understanding** of the goal in one or two sentences and
   what you will and will not change (scope).
3. **Ask only what blocks you** — the few questions whose answers change
   what you build. Prefer concrete options over open-ended questions.
4. **Agree acceptance criteria** — the observable conditions that mean
   "done" — before non-trivial implementation.

## Guardrails

- Do not ask about things the code or memory already answer.
- Do not expand scope while clarifying; surface scope changes explicitly.
- One focused round of questions beats a long questionnaire.
