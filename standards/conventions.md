## Comments and commit messages

Follow these on every change. The detailed `code-commenting` and
`git-commits` skills give more guidance when needed.

### Comments

- Explain *why*, not *what*. The code already shows what it does; a
  comment gives the reason, the constraint, or the non-obvious trade-off.
- Do not restate the code or comment the obvious.
- Keep comments short and correct. Update or delete a comment when the
  code changes — a wrong comment is worse than none.
- Match the file's existing comment style and density. Use the
  language's documentation-comment convention for public APIs where the
  project already does.

### Commit messages

- One logical change per commit.
- Subject line: imperative mood, about 50 characters or fewer, no
  trailing period. Example: `Add retry to the HTTP client`.
- Then a blank line and a body (wrap near 72 columns) that explains
  *why* the change is needed and any consequence — not a restatement of
  the diff.
- Follow the project's existing commit convention if it has one.
- Commit or push only when the developer asks.
