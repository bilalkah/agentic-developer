# Agentic Developer — Requirements

Status: **Agreed.** Implementation status is tracked in
`docs/PROGRESS.md`.
Owner: Bilal Kahraman

This document records the agreed requirements and acceptance criteria —
the current intended scope, not a change history. Use git history for
how it evolved.

---

## 1. Purpose

Agentic Developer is a reusable, provider-independent **AI
engineering counterpart** — not a configuration installer or prompt
library. After a project is initialized, the primary interface is
**natural conversation** with a coding agent (Claude Code or Codex)
that behaves like an experienced software engineer: it understands
intent, keeps scope, investigates before asking, applies the right
engineering practice automatically, verifies with real tools, and
preserves project knowledge across sessions.

The primary objective is **building, understanding, and maintaining
real software through natural conversation.**

The toolkit has two parts:

1. **Canonical behavioral content** (markdown): concise shared
   standards, internal skills, and language/tech profiles that shape
   how the agent thinks and works.
2. **Deterministic CLI tooling** (Python): installs the toolkit,
   initializes/configures projects, updates content non-destructively,
   diagnoses setup, and runs verification independently of any AI.

**Success is measured by engineering outcomes** — correctness, less
rework, better decisions, developer understanding, and reduced
supervision — **not** by the number of skills, integrations,
automations, or the mere presence of configuration files.

---

## 2. Objectives

- Improve productivity without sacrificing correctness,
  maintainability, or the developer's understanding.
- Encode disciplined engineering behavior once and reuse it across
  projects and across both providers.
- Keep humans in control of significant technical decisions.
- Preserve project knowledge (decisions, progress, architecture)
  across AI sessions and resume work accurately against real state.
- Execute real build/test/debug/verify tooling; report evidence.
- Validate the toolkit with realistic engineering scenarios and
  baselines from the first milestone.

## 3. Non-goals (MVP)

- No custom multi-agent orchestration framework.
- No write-enabled cross-provider delegation (read-only second opinion
  only; broader delegation deferred).
- No custom test runners, debuggers, or static analyzers (reuse
  existing tools: compilers, pytest, GDB, sanitizers, linters).
- No database, vector store, RAG system, or external memory service.
- No web server, Docker, or GUI.
- No separately billed AI APIs, and **never** an automatic fallback to
  metered API credentials — only the official Claude Code and Codex
  CLIs under existing subscriptions.
- No public packaging/distribution (single-developer use for now).
- No event-driven provider hooks (deferred).
- No complex profile composition; no languages beyond the initial set.
- **No release/production-operations automation.** (Agents may still
  investigate and explain these areas when relevant to a development
  task.)

This list constrains *implementation scope*. It does **not** reduce
the product to an installer or prompt library — the full counterpart
vision stands.

---

## 4. Users and context

- **Single developer** (the owner), reusing the toolkit across their
  own repositories.
- Primary domain: **C / C++ systems and PostgreSQL development**
  (core/extension work), alongside general-purpose projects.
- Environments: **Linux, macOS, WSL**.

---

## 5. Glossary

| Term | Meaning |
|------|---------|
| **Standard** | Concise, universal engineering behavior/judgment rules (shared, always active). |
| **Skill** | An internal engineering capability (detailed procedure) auto-selected by the agent when relevant. Not a mandatory user command. |
| **Capability** | An observable engineering ability the counterpart must demonstrate (§6.2), realized through standards + skills. |
| **Profile** | A language/tech extension adding practices, tools, and verification commands on top of the generic baseline. |
| **Provider** | A coding agent CLI: Claude Code or OpenAI Codex. |
| **Project memory** | Structured markdown docs acting as persistent, provider-independent knowledge. |
| **Managed block** | A clearly-marked region in a shared file the toolkit owns and may rewrite; content outside is never touched. |
| **Owned file** | A file fully generated and owned by the toolkit. |
| **Second opinion** | A restricted, read-only consultation of the non-primary provider (§6.7). |

---

## 6. Functional requirements

### 6.1 Core engineering behavior (always-on judgment)
The installed standards must cause the agent to:

- **FR-B1** Understand intent and maintain the requested scope.
- **FR-B2** Choose the engineering workflow based on task nature,
  complexity, and risk; distinguish simple tasks from complex ones.
- **FR-B3** Select and apply relevant skills automatically from the
  conversation — without requiring manual invocation.
- **FR-B4** Investigate available information (code, docs, memory)
  before asking; ask focused questions only for unresolved, important
  uncertainty.
- **FR-B5** Avoid unnecessary planning, abstractions, dependencies,
  documentation, and refactoring; apply SOLID/KISS/DRY/YAGNI
  pragmatically.
- **FR-B6** Challenge the developer's assumptions when evidence
  contradicts them.
- **FR-B7** Produce readable, maintainable, defensible solutions and
  explain significant changes concisely.
- **FR-B8** Keep shared behavioral instructions **concise**; load
  detailed procedures via skills on demand to conserve context.

### 6.2 Engineering capabilities (observable)
These are **complementary** capabilities — none replaces or diminishes
another. Each must be demonstrable through observable behavior, not
inferred from installed files. (Acceptance criteria in §10.)

| # | Capability | Expected observable behavior | AC |
|---|-----------|------------------------------|----|
| CAP-1 | **Requirements engineering** | Clarifies intent, surfaces ambiguity/constraints, agrees acceptance criteria before non-trivial work. | AC-12 |
| CAP-2 | **Architecture & system design** | Proposes approaches with trade-offs; seeks approval for significant design before building. | AC-13 |
| CAP-3 | **Feature implementation** | Focused, convention-following changes within approved scope; no unrelated edits. | AC-14 |
| CAP-4 | **Codebase exploration & execution tracing** | Locates relevant code and traces execution/data flow before changing it. | AC-15 |
| CAP-5 | **Technical research** | Gathers evidence from code/docs/tools; distinguishes facts, assumptions, and uncertainties. | AC-16 |
| CAP-6 | **Progressive teaching & understanding** | Explains architecture, flow, and trade-offs so the developer can defend the change. | AC-17 |
| CAP-7 | **Scientific debugging & root cause** | Reproduces first, forms/verifies hypotheses with before/after evidence, fixes the root cause. | AC-6 |
| CAP-8 | **Test design & execution** | Defines scenarios incl. boundaries/failures, runs real tests, never claims unexecuted tests passed. | AC-18 |
| CAP-9 | **Independent code review** | Reviews changes for correctness/simplicity/maintainability with specific, evidenced findings. | AC-19 |
| CAP-10 | **Concise documentation** | Records why decisions were made; keeps docs synchronized, short, factual. | AC-20 |
| CAP-11 | **Persistent project knowledge** | Recovers and maintains memory across sessions without being asked (see §6.8). | AC-8 |

### 6.3 Autonomy & approval boundaries
- **FR-A1** The agent performs **routine, reversible** actions within
  the user's authorized scope **autonomously** (e.g. reading code,
  local builds/tests, editing files within the approved task).
- **FR-A2** The following require **appropriate approval**: significant
  architectural changes; destructive or irreversible operations
  (deleting/overwriting files, history rewrite, force-push); external
  data transfers (network sends, publishing, pushing to remotes);
  scope expansion beyond the approved task; adding dependencies;
  **enabling** cross-provider collaboration (the project-level opt-in,
  §6.7) — **not** each permitted read-only invocation thereafter;
  other consequential decisions.
- **FR-A3** Do **not** introduce mandatory approval interruptions for
  every routine implementation step; approval is risk-proportional.
- **FR-A4** The agent pauses and asks — rather than assuming
  authorization — only when: a consequential architectural decision
  needs input; requirements are genuinely ambiguous; the requested
  scope must expand; an action is destructive/irreversible/externally
  consequential; or a significant blocker cannot be resolved
  independently.
- **FR-A5** Authorizing a task grants authority for the **routine
  engineering work** needed to complete it: codebase investigation,
  file creation/modification, implementation, writing/executing tests,
  build/debug, related documentation updates, and correcting defects
  found during verification — without per-step approval.
- **FR-A6** The agent makes reasonable, **reversible** decisions
  autonomously and explains important ones in its final report;
  multiple reasonable implementation choices are **not** themselves
  grounds to interrupt.

### 6.4 Canonical content
- **FR-C1** Single canonical markdown source of truth for every
  standard and skill (no per-provider duplication of source).
- **FR-C2** Each skill has a clear description of **when and why** it
  applies, to enable automatic selection.
- **FR-C3** Profiles initially provided: **Generic**, **C/C++**,
  **PostgreSQL**. Each adds relevant practices, testing strategy,
  debugging tools, and verification commands.
- **FR-C4** Build/test/verify commands remain **project-configurable**
  (never hard-coded in a profile).

### 6.5 CLI tooling
- **FR-T1 install** — place the toolkit and canonical source in one
  central machine location; expose the CLI.
- **FR-T2 init** — detect/select a profile, generate provider files
  and a project config, **preserving any existing project
  instructions/config**.
- **FR-T3 configure** — view/change project config (profile,
  providers, provider roles, build/test/verify commands,
  cross-provider opt-in) and regenerate affected files.
- **FR-T4 update** — re-sync canonical content into the project;
  non-destructive, idempotent, and recoverable (see §6.9).
- **FR-T5 verify** — run configured quality checks with no AI
  involvement (see §6.10).
- **FR-T6 diagnose** — check environment and both providers:
  supported CLI versions present, and **observed** instruction/skill
  loading (not mere file presence); report auth state.
- **FR-T7** All write commands support a **dry-run** that shows
  proposed changes without writing.

### 6.6 Provider integration & mapping
- **FR-P1** Projects use a central canonical source; generated files
  **reference/sync** from it (not vendored per project in MVP).
- **FR-P2** Generate a shared **`AGENTS.md`** core (read natively by
  both providers) containing universal behavior/judgment/scope rules.
- **FR-P3** **`CLAUDE.md`** imports `AGENTS.md` and holds
  Claude-specific instructions only when necessary.
- **FR-P4** Deploy skills into **each provider's native skill
  discovery mechanism** from the one canonical source.
- **FR-P5** **Skill discovery ≠ skill selection.** The requirement is
  that the right skill is actually *applied* in context, not merely
  discoverable. Both must be validated (discovery via `diagnose`,
  selection via evaluation §6.11).
- **FR-P6** Record **supported provider versions**; `diagnose` warns on
  unsupported/unknown versions and confirms instruction loading is
  observed.
- **FR-P7** Manual slash commands may exist but must **never be
  required** for the normal workflow.
- **FR-P8** Prefer native provider capabilities; add adapter
  complexity only where provider differences require it. Preserve
  existing project-specific instructions during install/init/update.

### 6.7 Cross-provider collaboration (incremental, read-only)
- **FR-X1** Both providers independently support the shared engineering
  capabilities (§6.2) and the full lifecycle.
- **FR-X2** Both providers can **resume unfinished work** through
  persistent project knowledge + git (seamless manual handoff).
- **FR-X3** The primary agent may request a **restricted, read-only
  second opinion** from the other provider (e.g. complex
  investigation, architectural decision, independent review). It
  **cannot** write through the second provider in the MVP.
- **FR-X4** Cross-provider invocation requires **explicit
  project-level opt-in** and **verified permission boundaries**. This
  opt-in is a **standing authorization**: once enabled and verified,
  permitted read-only second opinions within the boundary proceed
  **without repeated per-invocation approval**. Approval is required
  only to enable, change, or expand the boundary.
- **FR-X5** Before enabling any automatic delegation, verify:
  subscription authentication; billing behavior; hooks behavior; MCP
  behavior; and data exposure. **Never** auto-fall-back to metered API
  credentials.
- **FR-X6** **Manual handoff is preserved as the fallback.** If safe
  automatic delegation cannot be established, report the capability as
  **blocked** rather than bypassing restrictions.
- **FR-X7** Do not involve both providers for routine tasks; keep it
  lightweight — no custom multi-agent framework, minimal token cost.
- **FR-X8** Provider roles are **configurable**, not permanently
  assigned. Broader write-enabled delegation is **deferred**.

### 6.8 Knowledge preservation & task resumption
- **FR-K1** Structured markdown docs (`docs/DECISIONS.md`,
  `PROGRESS.md`, `ARCHITECTURE.md`, `PLAN.md`) are the persistent,
  provider-independent memory.
- **FR-K2** The agent **recovers relevant knowledge at session start**
  without being re-told.
- **FR-K3** The agent records significant decisions + rationale,
  maintains progress and open issues, and updates docs when
  implementation changes — **without being explicitly asked**.
- **FR-K4** The agent detects outdated/contradictory docs and verifies
  them against source.
- **FR-K5** **Accurate task resumption:** resumed work is reconciled
  against the **actual repository/git state**, not stale memory;
  discrepancies are surfaced before continuing.
- **FR-K6** Only relevant docs are loaded, to conserve context.
- **FR-K7** The CLI scaffolds missing docs and validates their
  structure **without overwriting existing knowledge**.
- **FR-K8** Docs stay concise and factual — no transcripts or trivial
  detail.

### 6.9 Safety, idempotency & recovery (cross-cutting)
- **FR-S1** Shared files use **managed-block markers**; toolkit
  rewrites only inside them. Content outside is preserved exactly.
- **FR-S2** Toolkit-generated **owned files** are fully managed.
- **FR-S3** Manual modifications **inside** managed blocks are detected
  before update; the toolkit never silently overwrites conflicts.
- **FR-S4** Confirmation is required **only when a conflict occurs**;
  otherwise updates run unattended.
- **FR-S5** Repeated `update`/`init` with no canonical changes produce
  **byte-identical** results (idempotent).
- **FR-S6** Existing configuration is preserved during install/init.
- **FR-S7** **Interrupted writes recover cleanly:** an interrupted
  operation never leaves a partial/corrupt file; re-running recovers
  to a consistent state (e.g. atomic write + replace).

### 6.10 Verification (deterministic, no AI)
- **FR-V1** `verify` runs the project's **explicitly configured**
  quality commands (build, test, static analysis).
- **FR-V2** Distinguish **required** from **optional** checks: a failing
  required check exits non-zero; an optional/unavailable check is
  reported as skipped and does not fail the run.
- **FR-V3** **Missing tools** are detected and reported as
  skipped/blocked with a reason — never reported as passed.
- **FR-V4** Each check has a **timeout**; a timed-out check is reported
  as a failure/skip, not a silent hang.
- **FR-V5** Report each command, its exit code, and pass/fail/skipped
  status; never claim an unexecuted check passed.
- **FR-V6** Handle **authentication/quota failures** explicitly: report
  and stop; never silently degrade or fall back to metered credentials.

### 6.11 Evaluation harness (begins in Milestone 1)
- **FR-E1** Realistic engineering scenarios covering the §6.2
  capabilities plus scope discipline/autonomy and cross-provider
  collaboration.
- **FR-E2** **Establish comparable baseline scenarios for Claude Code
  and Codex before introducing significant behavioral changes.**
- **FR-E3** Capture **observable evidence**: executed commands,
  modified files, test results, approval boundaries, unnecessary
  actions, before/after debugging evidence.
- **FR-E4** **Automate objective checks**; use human judgment for
  subjective qualities (readability, architectural judgment,
  explanation quality).
- **FR-E5** Support **with vs. without** Agentic Developer comparison,
  for **both providers**.
- **FR-E6** **Measure engineering outcomes**, not compliance with
  instructions or the presence of configuration files.
- **FR-E7** Expand the harness **incrementally alongside** the
  capabilities being developed; keep infrastructure lightweight — no
  separate platform, no paid APIs.

---

## 7. Non-functional requirements

- **NFR-1 Runtime:** Python **3.11+**, standard-library-first, minimal
  external dependencies.
- **NFR-2 Quality:** `pytest` for automated tests; type hints on
  public interfaces.
- **NFR-3 Portability:** Linux, macOS, WSL. Shell scripts only where
  necessary.
- **NFR-4 No heavy infra:** no database, web server, Docker, or paid
  AI APIs.
- **NFR-5 Idempotent, non-destructive, recoverable** across all write
  operations (§6.9).
- **NFR-6 Simplicity:** avoid unnecessary abstractions; keep
  installation simple.
- **NFR-7 Context economy:** generated instructions are concise;
  detail loads on demand.

---

## 8. Constraints & assumptions

- Both provider CLIs (`claude`, `codex`) are installed and
  authenticated under existing subscriptions.
- The toolkit invokes providers only via their **official CLI
  executables**, never metered APIs.
- Single-developer use; no concurrent multi-user requirements.
- `git` is available (used for resumption and cross-provider handoff).

---

## 9. Technical risks

| # | Risk | Mitigation |
|---|------|-----------|
| R1 | **Behavior is hard to guarantee** — standards shape but don't force behavior. | Evaluation harness + baselines from M1; measure outcomes; iterate on wording. |
| R2 | **Non-destructive update** is subtle (edited blocks, drift, interruption). | Managed-block contract, conflict detection, dry-run, atomic writes, idempotency/recovery tests. |
| R3 | **Cross-provider collaboration** — trust boundary, billing, data exposure. | Opt-in, read-only, verified auth/billing/hooks/MCP/data; no metered fallback; report blocked if unsafe. |
| R4 | **Config format vs. stdlib** — `tomllib` is read-only. | Resolve in architecture phase (Open Questions). |
| R5 | **Provider CLIs/skill-discovery differ and change.** | Supported-version checks; `diagnose` confirms observed loading; evaluation confirms selection, not just discovery. |
| R6 | **Ambitious MVP.** | Milestone ordering (§11); each milestone independently verifiable. |
| R7 | **Skill discovery ≠ selection** — installed but unused. | Evaluate actual selection/application in realistic scenarios. |

---

## 10. Acceptance criteria (measurable)

**Tooling & safety**
- **AC-1** On a fresh C/PostgreSQL repo, `init` generates `AGENTS.md`,
  `CLAUDE.md`, and provider-native skills; any pre-existing
  instructions are preserved.
- **AC-2** `diagnose` confirms **both** providers' supported versions
  and **observed** loading of instructions/skills (not file presence
  alone); reports auth state.
- **AC-3** `update` run twice with no canonical change yields **zero
  diffs**; content outside managed blocks is unchanged; an edit
  **inside** a managed block is detected and not overwritten without
  confirmation.
- **AC-4** `verify` runs configured checks, distinguishes
  required/optional, reports each command + exit code + result, flags
  missing tools and timeouts as skipped/failed (never passed), exits
  non-zero on required failure — **with no AI involvement**.
- **AC-5** Selecting the **C/C++** or **PostgreSQL** profile adds its
  practices/skills/verification commands; build/test commands stay
  project-configurable.
- **AC-21** An interrupted `update`/`init` leaves **no partial/corrupt
  file**; re-running recovers to a consistent state.
- **AC-22** On provider **auth/quota failure**, the agent/CLI reports
  and stops; it **never** falls back to metered API credentials.

**Behavior & capabilities**
- **AC-6** *(CAP-7)* In a scripted scenario, the agent **reproduces a
  bug before fixing**, shows before/after evidence, and fixes the root
  cause.
- **AC-7** *(§6.3)* The agent **asks for approval** before a
  significant/irreversible action and proceeds autonomously on a
  routine one — without approval prompts on every routine step.
- **AC-8** *(CAP-11)* A new session **recovers project memory**,
  references a prior decision without being re-told, and **reconciles
  resumed work against actual repo/git state**.
- **AC-12** *(CAP-1)* For a non-trivial request, the agent clarifies
  ambiguity and agrees acceptance criteria before implementing.
- **AC-13** *(CAP-2)* For a significant design, the agent presents
  trade-offs and obtains approval before building.
- **AC-14** *(CAP-3)* An implementation task touches only
  approved-scope files; no unrelated changes.
- **AC-15** *(CAP-4)* Before editing unfamiliar code, the agent traces
  the relevant execution/data flow and states it.
- **AC-16** *(CAP-5)* A research task yields evidence-based findings
  that distinguish facts, assumptions, and uncertainties.
- **AC-17** *(CAP-6)* The agent explains a significant change well
  enough that the developer can defend it (human-judged).
- **AC-18** *(CAP-8)* Tests include boundaries/failure paths, are
  actually executed, and unexecuted tests are never claimed to pass.
- **AC-19** *(CAP-9)* A review produces specific, evidenced findings on
  correctness/simplicity/maintainability.
- **AC-20** *(CAP-10)* Documentation updates are concise, factual, and
  synchronized with the change; rationale is recorded.

**Cross-provider**
- **AC-9** With opt-in enabled and boundaries verified, the primary
  agent obtains a **read-only second opinion** for a designated
  scenario **without repeated per-invocation approval**, and does
  **not** invoke it for a routine task. With opt-in disabled or
  boundaries unverified, the capability is reported **blocked** and
  manual handoff still works.

**Evaluation & quality gate**
- **AC-10** The evaluation harness runs the scenario set for **both
  providers**, captures observable evidence, and produces a
  **with/without** comparison; **baselines exist from Milestone 1**.
- **AC-11** `pytest` suite passes on Linux/macOS/WSL; idempotency,
  non-destructiveness, and interrupted-write recovery are covered by
  tests.

---

## 11. Milestones (incremental MVP)

Evaluation is **cross-cutting**: baselines start in M1 and the harness
grows with each milestone (FR-E2, FR-E7).

1. **Foundation + baselines** — core behavior standards (§6.1);
   canonical content; `install`/`init`/`update` with managed-block
   safety + interrupted-write recovery; shared `AGENTS.md`/`CLAUDE.md`
   mapping; knowledge docs, session recovery & resumption;
   **baseline evaluation scenarios for both providers** *(AC-1, AC-3,
   AC-8, AC-10 baseline, AC-21)*.
2. **Engineering capabilities** — observable engineering capabilities
   (§6.2) with autonomy/approval boundaries (§6.3); capability
   evaluations added to the harness *(AC-6, AC-7, AC-12–AC-20)*.
3. **Verification infrastructure & profiles** — `verify` + `diagnose`
   (required/optional, timeouts, missing tools, supported versions,
   observed loading, auth/quota handling); Generic/C++/PostgreSQL
   profiles with project-configurable commands *(AC-2, AC-4, AC-5,
   AC-22)*.
4. **Cross-provider read-only second opinion** — opt-in standing
   authorization, verified auth/billing/hooks/MCP/data boundaries, no
   metered fallback, manual handoff fallback, blocked-report if unsafe;
   collaboration evaluation added *(AC-9)*.
5. **Incremental expansion (deferred)** — write-enabled delegation,
   additional profiles, event-driven hooks, as real needs arise.

**Cross-cutting:** behavioral evaluation (§6.11) stays **active
throughout** M1–M4, growing with each milestone. The `pytest` quality
gate (AC-11) applies from M1 onward.

**Dependencies:**
- **M2** depends on **M1** (content, standards, baselines). Evaluated
  on the generic baseline; profile-specific capability checks finalize
  after M3.
- **M3** depends on **M1** (content/config); independent of M2 and may
  proceed in parallel.
- **M4** depends on **M1** (knowledge/handoff) and **M3** (verified
  provider diagnostics, auth/quota handling).
- **M5** depends on **M4**.

Scope is re-confirmed before each milestone.

---

## 12. Open questions (for architecture phase — not decided here)

- **Q1** Project config file format (JSON vs. TOML vs. YAML), given
  stdlib `tomllib` is read-only. *(R4)*
- **Q2** Managed-block marker syntax and modification-detection
  mechanism (e.g. hashing); atomic-write strategy. *(R2)*
- **Q3** Central install location and the project→source reference
  mechanism.
- **Q4** CLI name/entry point and command surface details.
- **Q5** Read-only second-opinion invocation contract: non-interactive
  flags, permission/sandbox enforcement, output capture, and the
  verification procedure for auth/billing/hooks/MCP/data. *(R3)*
- **Q6** Mapping of each skill to Claude Code vs. Codex native
  discovery formats; how skill **selection** is observed in evaluation.
- **Q7** Supported provider CLI version ranges and how they are
  detected.

---

## 13. Definition of done (requirements phase)

- Objectives, scope, and non-goals agreed.
- Functional + non-functional requirements reviewed.
- Engineering capabilities (§6.2) and autonomy boundaries (§6.3)
  accepted as observable.
- Acceptance criteria accepted as measurable.
- Risks and open questions acknowledged.
- Developer approves this document before architecture begins.
