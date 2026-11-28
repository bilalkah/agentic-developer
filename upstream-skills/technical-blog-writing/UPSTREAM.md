---
name: technical-blog-writing
description: Plan, draft, revise, and verify developer-focused technical articles. Use for engineering tutorials, deep dives, architecture write-ups, benchmark reports, comparisons, postmortems, migration stories, and documentation-style posts that need accurate claims, runnable code, clear trade-offs, and a defined technical audience. Do not use for generic marketing copy.
---

# Technical Blog Writing

Produce useful technical writing that a developer can verify and act on. Optimize for accuracy and clarity before reach or search performance.

## Establish the Brief

1. Identify the intended reader and assumed experience level.
2. Define the reader's desired outcome in one sentence.
3. Choose the article type, publishing surface, approximate depth, and voice.
4. Gather source material: code, command output, measurements, diagrams, issue history, and authoritative references.
5. Mark unknowns explicitly. Do not invent results, timelines, citations, implementation details, or personal experience.

When the request is underspecified, make reversible assumptions and list them briefly before drafting.

## Choose the Article Shape

### Tutorial

Use: outcome → prerequisites → working baseline → incremental implementation → verification → extensions.

Require every essential step to be reproducible. Show the expected output and common failure modes.

### Deep Dive

Use: motivation → mental model → internal mechanics → concrete example → trade-offs → when not to use it.

Separate simplified explanations from implementation-level detail.

### Architecture or Migration Story

Use: problem → constraints → options considered → decision → implementation → rollout → measured result → lessons.

Explain rejected alternatives fairly. Distinguish facts from retrospective judgment.

### Benchmark or Comparison

Use: question → hypotheses → environment → methodology → raw results → analysis → limitations → recommendation.

Keep configuration, dataset, warm-up, repetitions, statistical treatment, and source code reproducible. Label illustrative numbers as examples rather than measurements.

### Postmortem

Use: summary → impact → detection → timeline → contributing conditions → root cause → recovery → corrective actions.

Use blameless language. Separate causal evidence from speculation and assign owners or dates only when supplied.

## Build an Evidence Ledger

Before drafting substantial claims, record:

- Claim
- Supporting source or artifact
- Verification status
- Scope and caveats

Prefer primary sources for APIs, language behavior, standards, and product capabilities. Check whether version-sensitive facts are current. Cite the page that directly supports the claim.

For measurements:

1. Preserve the raw data and environment details.
2. State the baseline and comparison conditions.
3. Report units, sample counts, and relevant distribution metrics.
4. Avoid causal claims when the experiment establishes only correlation.

## Write the Draft

1. Lead with the concrete problem and outcome.
2. Give the reader a map of the article without a long preamble.
3. Introduce terminology before using abbreviations or domain shorthand.
4. Explain why each major implementation choice exists.
5. Keep paragraphs focused on one idea.
6. State trade-offs and failure modes near the decision they qualify.
7. End with a specific takeaway or next action.

Use direct language. Remove filler openings, unsupported superlatives, and phrases such as “simply,” “obviously,” or “as everyone knows.”

## Treat Code as a Tested Artifact

1. Use realistic names and complete imports.
2. Pin dependency or tool versions when reproducibility depends on them.
3. Include error handling appropriate to the teaching goal.
4. Run code and commands when the environment permits.
5. Show representative output after executable examples.
6. If code cannot be run, label it unverified and explain what remains to validate.
7. Link to a complete example repository when one exists; do not imply that it exists when it does not.

Use elisions only when they do not hide behavior the reader must understand.

## Use Visuals Deliberately

Add a visual when it materially clarifies:

- Request or event sequences
- System boundaries and ownership
- State transitions or decision logic
- Data models
- Measured comparisons
- Before-and-after architecture

Give every visual a purpose in the surrounding prose. Include text alternatives or a prose explanation for accessibility.

## Edit in Passes

1. **Technical pass:** Verify claims, code, commands, links, versions, and numbers.
2. **Structural pass:** Check that each section advances the reader toward the promised outcome.
3. **Clarity pass:** Shorten sentences, define jargon, and remove repetition.
4. **Trust pass:** Surface limitations, uncertainty, security implications, and operational costs.
5. **Publication pass:** Check title, summary, headings, formatting, alt text, and platform conventions.

## Default Article Skeleton

```markdown
# Outcome-oriented title

**Summary:** What the reader will learn, the main result, and the most important caveat.

## The problem

## Constraints and assumptions

## Approach

## Implementation

## Verification or results

## Trade-offs and limitations

## Conclusion

## References
```

Adapt the skeleton to the article type. Do not force empty sections into a short post.

## Completion Check

- The title and opening promise match the delivered content.
- The intended reader can reproduce the important steps.
- Code and commands are tested or clearly marked unverified.
- Measurements include enough methodology to interpret them.
- Citations directly support version-sensitive or non-obvious claims.
- Trade-offs, limitations, and alternatives are visible.
- No confidential information, credentials, private identifiers, or employer-owned material leaks into the draft.
