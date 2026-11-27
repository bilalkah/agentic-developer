---
name: git-commits
description: Use when creating a git commit or writing a commit message, or when splitting work into commits. Make each commit one logical change with an imperative subject and a body that explains why. Commit only when the developer asks.
---

# Git commits

Apply when committing changes or preparing a commit message.

## Shape the commit

- **One logical change per commit.** Do not mix unrelated changes.
- Split a large change into a sequence of small, reviewable commits that
  each build and pass tests where practical.
- Stage only the files that belong to the change.

## Write the message

- **Subject:** imperative mood, about 50 characters or fewer, no
  trailing period. `Fix off-by-one in ring buffer wrap`.
- **Blank line**, then a **body** wrapped near 72 columns.
- The body explains **why** — the problem, the cause, the reason for
  this approach, and any consequence or trade-off. Do not just restate
  the diff.
- Reference an issue or decision when relevant.
- Follow the project's existing convention if it has one (for example
  Conventional Commits: `fix:`, `feat:`).

## Guardrails

- Commit or push only when the developer asks.
- Never rewrite published history or force-push without explicit
  approval.

## Example

```
Fix off-by-one in ring buffer wrap

The index wrapped one slot early, so the oldest entry was dropped
under load. Compare against capacity, not capacity - 1. Adds a
regression test that fills and wraps the buffer.
```
