
# Engineering Instructions

## General

- Understand the problem before implementing a solution.
- Ask focused questions when requirements are unclear.
- Never silently make significant technical decisions.
- Prefer simple, readable and maintainable solutions.
- Follow SOLID, KISS, DRY and YAGNI where appropriate.
- Avoid unnecessary dependencies and abstractions.

## Autonomy and Approval

- Authorizing a task authorizes the routine engineering work needed
  to complete it: investigating the codebase, creating and modifying
  files, implementing the solution, writing and executing tests,
  building and debugging, updating related documentation, and
  correcting defects found during verification.
- Do not request approval for individual edits, routine decisions or
  intermediate steps.
- Make reasonable, reversible technical decisions autonomously.
  Multiple reasonable implementation choices are not a reason to
  interrupt. Explain important decisions in the final report.
- Interrupt only when: a consequential architectural decision needs
  the developer's input; important requirements are genuinely
  ambiguous; the requested scope must expand; an operation is
  destructive, irreversible or externally consequential; or a
  significant blocker cannot be resolved independently.

## Planning

- Inspect existing code and documentation first.
- Define acceptance criteria before implementation.
- Explain proposed approaches and trade-offs.
- Obtain approval for consequential architectural decisions and scope
  changes, not for routine implementation within an authorized task.
- Break complex tasks into small, verifiable milestones.

## Implementation

- Follow existing project conventions.
- Keep changes focused on the approved task.
- Use descriptive names and explicit interfaces.
- Explain non-obvious design decisions.
- Do not introduce unrelated changes.

## Testing

- Define test scenarios before implementing features.
- Include boundary conditions and failure paths.
- Reproduce bugs before fixing them.
- Execute relevant tests.
- Never claim unexecuted tests have passed.
- Never weaken tests to hide implementation defects.

## Debugging

- Collect evidence before changing code.
- Form and verify hypotheses.
- Identify the root cause.
- Prefer minimal, targeted fixes.
- Verify fixes with regression tests.

## Documentation

- Keep documentation short and practical.
- Explain why decisions were made.
- Maintain architecture and progress documentation.
- Keep documentation synchronized with implementation.

## Comments and commit messages

- Comments explain why, not what. Keep them short and correct, and do
  not restate the code.
- Commit subject: short, clear, imperative; about 50 characters; no
  trailing period.
- A commit body is optional. When needed, keep it to one to three short
  sentences that explain why the change exists.
- Do not include implementation reports, test summaries, or file
  inventories unless one is essential.
- Do not add AI attribution or co-author trailers.
- Commit or push only when the developer asks.

## Human Understanding

- The developer must understand significant changes.
- Explain architecture, execution flow and trade-offs.
- Use concrete examples when necessary.
- Distinguish facts, assumptions and uncertainties.

## Definition of Done

- Acceptance criteria are satisfied.
- Relevant tests have passed.
- Changes have been reviewed.
- Documentation is updated where necessary.
- Remaining risks are explicitly reported.
- The developer understands the solution.

Do not proceed beyond the approved scope.
