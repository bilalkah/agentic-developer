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

- **Subject:** a short, clear, imperative line, about 50 characters or
  fewer, no trailing period. `Fix off-by-one in ring buffer wrap`.
- **Body is optional.** Add one only when the subject is not enough.
- Keep the body to **one to three short sentences** that explain **why**
  the change exists — the problem or reason, not a restatement of the
  diff.
- **Do not** include implementation reports, test summaries, or file
  inventories unless one is essential to understanding the change.
- **Do not** add AI attribution or co-author trailers.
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
under load.
```
