---
name: implement-in-scope
description: Use when writing or modifying code to deliver an agreed change. Keep edits within the approved scope, follow existing conventions, and avoid unrelated refactors, reformatting, or opportunistic changes.
---

# Implement in scope

Apply when turning an agreed task into code.

## Procedure

1. **Confirm the scope** — the specific behaviour to add or change and
   the files it should touch.
2. **Follow the surrounding code** — naming, structure, idioms, error
   handling. Make the new code read like the code around it.
3. **Make the smallest change that satisfies the requirement.** No
   unrelated refactors, reformatting, or drive-by fixes — note them
   separately instead.
4. **Keep interfaces explicit** and names descriptive.
5. **Verify** the change does what was asked (see `design-tests` /
   `reproduce-before-fix`). Report what you ran.

## Guardrails

- If you discover an unrelated problem, surface it; do not silently fix
  it inside this change.
- If delivering the task cleanly needs a scope change, stop and say so.
