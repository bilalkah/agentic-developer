---
name: code-commenting
description: Use when writing or revising code comments or documentation comments. Write comments that explain why, keep them short and correct, and avoid restating the code. The shared conventions already require this; load this skill for the fuller guidance.
---

# Code commenting

Apply when adding or changing comments.

## What to comment

- **The why.** Reasons, constraints, trade-offs, and non-obvious
  decisions. Record what the code cannot show by itself.
- **Surprises.** A workaround, a performance-critical path, a subtle
  invariant, a reference to an issue or spec.
- **Public interfaces.** Use the project's documentation-comment style
  (for example docstrings, Javadoc, Doxygen) to describe purpose,
  parameters, return values, and errors.

## What not to comment

- The obvious. Do not restate what the code plainly does.
- Dead code or commented-out code — delete it; git keeps the history.
- Noise that will drift out of date.

## Keep comments correct

- Update or remove a comment when the code changes. A wrong comment is
  worse than none.
- Match the file's existing comment style and density.
- Keep each comment short and specific.

## Example

```c
// Retry twice: the device NAKs the first read after wake-up (errata §4.2).
for (int i = 0; i < 3; i++) { ... }
```
