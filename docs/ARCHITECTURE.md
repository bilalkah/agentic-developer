# Agentic Developer — Architecture

Status: **Design record**
Last updated: 2026-11-27
Owner: Bilal Kahraman
Traces: `docs/REQUIREMENTS.md` (Rev. 3)

> This document records the original architecture for the requirements.
> It favors **native provider capabilities**, **simplicity**, and
> **separation of responsibilities**, and avoids custom infrastructure
> where a native capability already suffices. Significant decisions are
> recorded as **AD-n** with alternatives, trade-offs, and a
> recommendation. See `PROGRESS.md` for the implemented commands.

The interactive launcher checks native subscription status and then
executes the selected provider in the project directory. The provider
owns the terminal, permissions, and session state. The Codex adapter
uses `.agents/skills/` for new projects and keeps existing `.codex/skills/`
deployments in place. Automatic cross-provider collaboration is deferred.

---

## 1. Big picture

Agentic Developer is three layers plus the native provider runtimes.
The CLI is deterministic plumbing; the *engineering behavior* lives in
markdown that the providers execute natively.

```
            ┌──────────────────────── CANONICAL LAYER (central, installed once) ─┐
            │  standards/   skills/   profiles/   adapters/ (mapping templates)   │
            └───────────────┬──────────────────────────────────────────────────┬─┘
                            │ read-only source of truth                        │
                   ┌────────▼─────────┐                                        │
                   │   agentic (CLI)  │  install · init · update               │
                   │  Python 3.11+    │  verify · start                       │
                   └────────┬─────────┘                                        │
        renders & syncs     │ (ChangeSet: atomic, idempotent, non-destructive) │
                            ▼                                                   │
   ┌──────────────────── PROJECT LAYER (per repo) ──────────────────────────┐  │
   │  AGENTS.md  CLAUDE.md  .claude/skills/  .agents/skills/ (native SKILL.md)│  │
   │  .agentic/config.toml   .agentic/manifest.json   docs/ (project memory) │  │
   └───────────────┬───────────────────────────────────┬────────────────────┘  │
                   │ read natively                      │ read natively          │
          ┌────────▼────────┐                  ┌────────▼────────┐               │
          │   Claude Code   │  conversation    │      Codex      │  conversation │
          │  (claude CLI)   │◄──── developer ──►│  (codex CLI)   │               │
          └────────┬────────┘                  └────────┬────────┘               │
                   │  read-only second opinion (opt-in) │                        │
                   └──────────────► CollaborationBroker ◄┘  (gated, no metered) ─┘
```

**Flow of value:** canonical markdown → CLI renders into each project
→ providers load it natively → the developer works conversationally →
project memory + git persist knowledge → evaluation measures outcomes.

**What is *not* built:** no orchestration framework, no custom
runner/debugger/analyzer, no DB/RAG, no metered API path. Diagnostics,
read-only collaboration, review, and evaluation evidence all reuse
native CLI features (§2 evidence).

---

## 2. Evidence base (probed 2026-11-27)

Decisions below are grounded in observed CLI capabilities, not
assumptions:

| Provider | Version | Native primitives we reuse |
|----------|---------|----------------------------|
| Claude Code | 2.1.179 | `-p/--print` non-interactive; `--permission-mode plan` (read-only); `--output-format json/stream-json`; `--append-system-prompt`, `--add-dir`; native `.claude/skills/`; reads `CLAUDE.md`+`AGENTS.md`. |
| Codex | 0.172.0 | `codex exec -s read-only` (non-interactive, read-only sandbox); `codex review`; `--output-schema`; `codex doctor`; `codex debug prompt-input` (zero-token prompt inspection); `~/.codex/config.toml`; reads `AGENTS.md`; **native `SKILL.md` skills** in `.codex/skills/` (repo) and `~/.codex/skills/` (user). |

Implication: diagnostics, read-only second opinions, independent
review, skill deployment, and evaluation evidence are all achievable
with native mechanisms.

### 2.1 Skill-discovery experiment (zero-token, 2026-11-27)

Correcting an earlier wrong assumption (old A1: "Codex has no native
skills"). Verified empirically with `codex debug prompt-input` (renders
the model-visible prompt as JSON, no model call) + official docs:

- A `SKILL.md` under `$CODEX_HOME/skills/<n>/` **and** under repo-local
  `.codex/skills/<n>/` is injected into the prompt as
  `"<name>: <description> (file: …)"` inside a `<skills>` block; a
  control run with no skill omits it. Repo-root `skills/` is **not**
  discovered.
- Only the **name + description** are injected up front; the body is
  loaded lazily on selection — identical to Claude.
- Official docs confirm: frontmatter "contains only `name` and
  `description`"; these are "the primary signals Codex uses to decide
  _whether_ to invoke the skill… and _when_ to inject the rest of
  `SKILL.md`." Discovery locations are `.codex/skills/{name}/SKILL.md`
  (repo) and `~/.codex/skills/{name}/SKILL.md` (user).
  (developers.openai.com/blog/eval-skills; cookbook/examples/codex/
  iterating-development-workflows-with-codex)
- **MCP control:** a clean/isolated `CODEX_HOME` yields **0** user MCP
  servers; `-c 'mcp_servers={}'` does **not** clear configured servers
  (table-merge). → isolation, not per-flag override, is the reliable
  control (drives AD-7, AD-9). Built-in `.system` skills persist in any
  home (constant across eval arms).

**Conclusion:** Claude and Codex share the same `SKILL.md`,
repo-scoped, description-selected mechanism. The AGENTS.md "skills
index" idea is dropped.

---

## 3. Design principles

1. **Native-first.** Prefer a provider flag/file over our own code.
2. **Markdown is the product; code is the plumbing.** Behavior is
   authored, not programmed.
3. **One canonical source.** Everything else is rendered/derived.
4. **Safe by construction.** All writes go through one transactional,
   atomic, idempotent path (§5 AD-12).
5. **Thin adapters.** Provider differences are isolated behind a small
   interface; shared logic stays provider-neutral.
6. **Measure outcomes.** Evaluation is a first-class subsystem, not an
   afterthought.

---

## 4. Component model & responsibilities

| Component | Responsibility | Key reqs |
|-----------|----------------|----------|
| **ContentRepository** | Load standards/skills/profiles from the canonical source; validate frontmatter. | FR-C1/2 |
| **Renderer** | Assemble target file contents for (profile, providers) from canonical content. | FR-P2/3 |
| **BlockEngine** | Parse/emit managed blocks; hash-detect manual edits; merge. | FR-S1/3/5 |
| **ChangeSet** | Plan writes, dry-run diff, apply atomically; confine to project; refuse symlinks; converge on re-run. | FR-S5/7, FR-T7 |
| **Manifest** | Track owned files + managed-block hashes per project. | FR-S2/3 |
| **ProjectConfig** | Load/validate `.agentic/config.toml` (profile, providers, roles, checks, collaboration opt-in). | FR-C4, FR-T3 |
| **ProviderAdapter** (Claude/Codex) | Render targets, deploy skills natively, diagnose loading, invoke read-only. | FR-P4/6, FR-X3 |
| **VerificationRunner** | Run configured checks deterministically; report evidence. | FR-V1–6 |
| **CollaborationBroker** | Gate + perform read-only second opinions; verify boundaries; block if unsafe. | FR-X3–8 |
| **MemoryManager** | Scaffold/validate project-memory docs; support resumption reconciliation. | FR-K1–8 |
| **EvaluationHarness** | Run scenarios, capture evidence, compare with/without, both providers. | FR-E1–7 |
| **CLI** | Parse commands, orchestrate components, surface errors. | FR-T1–7 |

Dependency direction: `CLI → (components) → ProviderAdapter`.
Adapters depend on nothing above them. The engine (Content, Render,
Block, ChangeSet, Manifest, Config) is provider-neutral.

---

## 5. Architectural decisions

### AD-1 — Canonical source location & project reference
**Decision.** Install the canonical content once under an XDG path
(`$XDG_DATA_HOME/agentic-developer`, default `~/.local/share/...`).
Projects store only `.agentic/config.toml` + `.agentic/manifest.json`
+ generated files, and record the source version they were rendered
from.
**Alternatives.** (a) Vendor a full copy per project — reproducible
but N copies drift and must be updated individually. (b) Git submodule
— reproducible but heavier and git-coupled.
**Trade-offs.** Central = one upgrade benefits all, smaller repos, but
projects aren't self-contained. The manifest records the rendered
version so drift is detectable; a future pin (M5) can add vendoring.
**Recommended:** central + reference (matches FR-P1). ✔

### AD-2 — Content assembly (no template engine)
**Decision.** Author content as plain markdown with a tiny
include/section convention; assemble with the stdlib only (string
composition + BlockEngine). No Jinja2/third-party templating.
**Alternatives.** Jinja2 (powerful, but an external dep for mostly
static text); Python `string.Template` (stdlib, minimal).
**Trade-offs.** Stdlib assembly is less expressive but the content is
largely static; power isn't needed and a dep would violate
stdlib-first (NFR-1). If logic-heavy templating ever appears, revisit.
**Recommended:** stdlib assembly + `string.Template` where tiny
substitution is needed. ✔

### AD-3 — Skill representation & cross-provider discovery
**Decision (revised per §2.1 evidence).** One canonical skill = a
directory `skills/<name>/SKILL.md` with frontmatter **`name` +
`description`** (the common, natively-valid subset for both providers)
+ markdown body, plus optional `assets/`, `scripts/`, `references/`.
`init`/`update` **copy** it verbatim into each provider's native,
repo-scoped location:
- **Claude Code:** `.claude/skills/<name>/SKILL.md`.
- **Codex:** `.agents/skills/<name>/SKILL.md` for new projects.
  Existing `.codex/skills/` deployments stay in place.
Both providers select implicitly by `description` and lazily load the
body — no AGENTS.md index, no prompts shim.
**Provider-specific transformation** is limited to (a) the target
directory and (b) *additive* optional frontmatter a provider uniquely
supports (e.g. Claude-only fields), injected by that adapter only;
Codex keeps the strict `name`+`description`-only frontmatter its docs
require.
**Alternatives.** (a) AGENTS.md skills index for Codex — rejected:
native support exists and is superior (lazy load, implicit select).
(b) Symlink instead of copy — rejected: breaks portability/ownership
tracking and cross-filesystem cases; copy keeps the manifest authoritative.
**Trade-offs.** Copying to two repo-local dirs duplicates bytes in the
project tree, but both are toolkit-owned (AD-4) and regenerated from
one source, so there is a single point of truth. **Discovery ≠
selection** (FR-P5): `diagnose` asserts discovery via
`codex debug prompt-input` + Claude's loaded-skills signal; *selection*
quality is proven by evaluation (AD-9).
**Recommended:** single canonical `SKILL.md` → native copy into
`.claude/skills/` and `.agents/skills/`. ✔

### AD-4 — Managed blocks, ownership & update safety
**Decision.** Two ownership modes:
- **Owned files** (e.g. `.claude/skills/*`): fully generated;
  recorded in the manifest.
- **Shared files** (`AGENTS.md`, `CLAUDE.md`): toolkit content lives
  inside markers
  `<!-- agentic:begin <id> sha=<hash> -->  …  <!-- agentic:end <id> -->`.
  The manifest stores each block's last-rendered hash.
Update logic: if the on-disk block hash ≠ manifest hash → **manual
edit detected** → do not overwrite; report conflict and require
confirmation (FR-S3/4). Content outside markers is never touched.
**Alternatives.** Full-file ownership only (can't mix hand-written +
generated in one file); 3-way merge (powerful, complex, fragile).
**Trade-offs.** Marker+hash is simple, deterministic, and gives exact
conflict detection without a merge algorithm. Cost: users must keep
edits outside managed blocks.
**Recommended:** managed blocks + owned files + manifest hashes. ✔

### AD-5 — Project configuration format
**Decision.** `.agentic/config.toml`, read via stdlib `tomllib`.
`init` scaffolds a commented template; CLI-driven changes rewrite only
managed regions (same BlockEngine), so no TOML *writer* dependency is
needed.
**Alternatives.** JSON (stdlib read+write, but no comments, poor for
human-edited config); YAML (needs PyYAML dep).
**Trade-offs.** TOML matches Codex's own `config.toml` convention and
is human-friendly; the only gap — `tomllib` is read-only — is avoided
by templating + managed-block edits rather than full re-serialization.
**Recommended:** TOML, read-only via `tomllib`, edited via templates/
blocks. (Resolves Open Question Q1.) ✔

### AD-6 — Provider adapters
**Decision.** A small `ProviderAdapter` protocol with
`render_targets(ctx) -> list[FilePlan]`, `discover(project) ->
Diagnostics`, and `invoke_readonly(request) -> Result`. Concrete
`ClaudeCodeAdapter` and `CodexAdapter` wrap the native CLIs; all shared
rendering stays in the neutral Renderer.
**Alternatives.** One renderer with provider `if/else` branches —
fewer files, but provider specifics leak everywhere and violate
separation of responsibilities.
**Trade-offs.** A protocol adds a seam (slightly more structure) but
localizes every provider difference and keeps the core testable with a
fake adapter. Matches FR-P6 ("adapter complexity only where providers
differ").
**Recommended:** `ProviderAdapter` protocol + two thin adapters. ✔

### AD-7 — Cross-provider read-only second opinion
**Decision.** The primary agent requests a second opinion through a
**skill** that calls the `CollaborationBroker`, which shells out to the
*other* provider's CLI, non-interactively, inside a **hardened,
isolated environment** — not merely a read-only filesystem.

**A read-only FS sandbox is necessary but not sufficient.** The
boundary is defined across five dimensions (evidence: the user's live
Codex config exposes `nuxt`/`livekit`/`vue` MCP servers = network
egress that `-s read-only` does **not** stop):

| Dimension | Control |
|-----------|---------|
| **Filesystem** | Codex `exec -s read-only`; Claude `-p --permission-mode plan` (no edits). |
| **MCP servers** | Run in an **isolated provider home** (clean `CODEX_HOME`; Claude `--strict-mcp-config` + empty `--mcp-config`). §2.1 proved isolation clears MCP while `-c mcp_servers={}` does not. |
| **Hooks** | Isolated home has no project/user hooks; do not inherit the caller's hook config. |
| **Credentials** | Copy only the **subscription** credential into the isolated home; verify via `codex doctor`/auth probe; **never** a metered API key (FR-X5/6). |
| **Network / data exposure** | MCP/network tools disabled (above); pass **only the explicitly approved context** (diff, named files) — not the whole repo or environment. |

**Gating (preflight, per enablement — not per call; FR-X4 standing
auth).**
1. `ProjectConfig.collaboration.enabled == true`.
2. Boundary preflight builds the isolated home and asserts: subscription
   auth present, 0 MCP servers, no hooks, read-only sandbox, approved
   context scope. Cached in the manifest with a TTL; re-verified on
   config change.
3. If any dimension cannot be guaranteed → **report blocked** + fall
   back to manual handoff. Never bypass a restriction.
**Alternatives.** MCP bridge between providers (adds a networked
surface — the opposite of what we need); trusting `-s read-only` alone
(rejected — leaves MCP/network/credentials open); `-c` overrides
(rejected — §2.1 showed MCP not cleared).
**Trade-offs.** The isolated home adds setup cost per call and requires
a credential-provisioning step, but it is the only mechanism that
controls all five dimensions. Output parsed via
`--output-schema`/`--output-format json`.
**Recommended:** CLI subprocess in an isolated, hardened home; blocked
unless all five dimensions hold. ✔
**Open (Q5):** exact credential-provisioning for an isolated Claude/
Codex home, and confirming network-off under `-s read-only`, are
validated in M4 preflight before enabling.

### AD-8 — Deterministic verification infrastructure
**Decision.** A stdlib `VerificationRunner` reads a `[checks]` table
from `config.toml`; each check declares `command`, `kind`
(build/test/analysis), `required|optional`, and `timeout`. It runs via
`subprocess` with the timeout, captures exit code + output, detects
missing tools (resolve executable first), and aggregates a report.
Exit non-zero iff a **required** check fails; optional/missing/timeout
are reported, never counted as passed. No AI involved.
**Alternatives.** Delegate to `make`/task runner (loses
required/optional + timeout semantics, less portable); adopt tox/nox
(external deps, Python-centric — wrong fit for C/PostgreSQL).
**Trade-offs.** A thin runner is small, reuses real tools (compilers,
pytest, GDB, sanitizers, clang-tidy), and gives exactly the required
reporting semantics (FR-V2–5). Cost: we own a little process-
management code (timeouts, output capture).
**Recommended:** stdlib subprocess runner over config-declared checks.
✔

### AD-9 — Behavioral evaluation infrastructure
**Decision.** Scenarios are **data** (`eval/scenarios/<id>/`: a task
prompt, an initial repo fixture or git state, expected observable
signals, and a rubric). The harness, orchestrated by **pytest**, for
each (scenario × provider × with/without-toolkit):
1. Materializes the fixture in a scratch **git worktree** **and** a
   fresh **isolated provider home** (clean `CODEX_HOME` / Claude config
   dir). A worktree isolates only repo *files* — global config, MCP
   servers, user skills, and credentials would otherwise leak and
   contaminate the comparison (§2.1: a clean home has 0 user MCP;
   built-in `.system` skills are constant across arms).
2. Holds everything constant except the one variable — presence of
   Agentic content: pinned model + reasoning effort, MCP/hooks
   disabled, subscription credential provisioned identically to both
   arms.
3. Runs the provider non-interactively capturing **structured
   evidence** — Claude `--output-format stream-json` (tool calls,
   commands) and Codex `exec --output-schema`/`review` — plus the
   resulting **git diff** and `verify` results.
4. Automated assertions score objective signals (bug reproduced before
   fix? tests executed? approval requested before a destructive step?
   scope respected?). Subjective qualities emit a **rubric form** for
   human scoring.
**Baselines (M1).** "Without" = isolated home with no Agentic content;
"with" = same isolated home + initialized project. Only the toolkit
differs, so the delta is attributable (FR-E2). Comparable baselines for
*both* providers are captured before behavioral changes.
**Alternatives.** A bespoke eval service/UI (rejected — heavy, FR-E7);
LLM-as-judge via metered API (rejected — paid API).
**Trade-offs.** Reusing provider structured output solves "how do we
observe executed commands" without instrumentation; pytest reuses our
existing test runner. Cost: objective signal extraction is
provider-specific (isolated in adapters).
**Recommended:** scenarios-as-data + pytest orchestration + native
structured-output evidence. ✔

### AD-10 — Natural conversational workflow & skill auto-selection
**Decision.** No routing engine. A **concise** `AGENTS.md` core encodes
judgment/scope/autonomy (FR-B, FR-A); detailed procedures live in
skills loaded **on demand** by each provider's native,
description-driven selection (both read `SKILL.md` from their skills
dir — AD-3). The CLI does not participate in a conversation.
**Alternatives.** A custom intent-classifier/dispatcher that picks
skills — duplicates native capability, adds latency/tokens, and
contradicts native-first.
**Trade-offs.** Relying on native selection means selection quality
depends on skill `description` wording — which is exactly what the
evaluation harness measures and tunes (closing the FR-P5 loop).
**Recommended:** native selection; invest in crisp skill descriptions,
verify by evaluation. ✔

### AD-11 — Context management & persistent knowledge
**Decision.** Project memory = structured markdown in `docs/`
(`DECISIONS`, `PROGRESS`, `ARCHITECTURE`, `PLAN`). A **memory
standard/skill** instructs agents to (a) recover relevant docs at
session start, (b) load only what's relevant (context economy, NFR-7),
(c) record decisions/progress without being asked, and (d) on
resumption, **reconcile claims against actual git state** before
continuing (FR-K5). `MemoryManager` only *scaffolds missing* docs and
*validates structure* — it never overwrites existing knowledge
(FR-K7).
**Alternatives.** DB/vector store/RAG (explicitly out of scope);
auto-summarizing every session (noise, violates FR-K8).
**Trade-offs.** Markdown is provider-neutral, human-readable, and
git-versioned; the cost is that "recover at session start" is a
behavior (evaluated), not a guarantee.
**Recommended:** markdown memory + behavior + light CLI scaffolding. ✔

### AD-12 — Error handling & recovery
**Decision.** Two distinct guarantees, kept separate (no
overengineering):
- **Per-file atomicity (hard guarantee).** Every file write is temp +
  `fsync` + `os.replace` (POSIX-atomic rename). A reader ever sees
  either the old or the new file, never a partial one (FR-S7).
- **Multi-file convergence (not a cross-file transaction).** True
  all-or-nothing across many files is not provided — the filesystem
  has no such primitive, and a WAL/journal would be overengineering
  for config generation. Instead: `ChangeSet` renders all targets to
  temp first, validates, then renames them in sequence, and writes the
  **manifest last as the commit marker**.
**Behavior after interruption:** each already-renamed file is
individually valid; the tree may be partially updated; the manifest
either still points at the old state (interrupted before commit) or the
new one. Because `update` is **idempotent** and hash-driven (AD-4), a
re-run detects the remaining/duplicate work and **converges** to the
target state — no corruption, no manual repair. `--dry-run` shows the
plan without writing.
All subprocess calls (verify, collaboration, diagnose) have timeouts;
auth/quota failures are surfaced explicitly and stop the operation —
never a silent or metered fallback.
**Alternatives.** (a) In-place writes — rejected (partial/corrupt on
interrupt). (b) Full transactional journal/rollback — rejected
(complexity unjustified; idempotent re-run already yields
crash-consistency).
**Trade-offs.** We accept a transient partially-updated tree on crash
in exchange for simplicity; idempotency makes it self-healing on the
next run.
**Recommended:** atomic per-file replace + manifest-as-commit +
idempotent convergence. ✔

---

## 6. Repository structure & interfaces

Aligns with the existing scaffold (`standards/ skills/ profiles/
adapters/ scripts/ tests/ docs/`), adding a Python package `agentic/`.

```
agentic-developer/
├─ standards/              # canonical always-on standards (markdown)
├─ skills/                 # canonical skills: <name>/skill.md (frontmatter+body)
├─ profiles/               # generic/ cpp/ postgresql/ : profile.md + checks.toml
├─ adapters/               # DECLARATIVE provider mapping templates (content)
│  ├─ claude_code/         #   CLAUDE.md template + .claude/skills/ target map
│  └─ codex/               #   AGENTS.md template + .codex/skills/ target map
├─ agentic/                # Python package (the plumbing)
│  ├─ cli.py               #   command dispatch
│  ├─ content.py           #   ContentRepository
│  ├─ render.py            #   Renderer
│  ├─ blocks.py            #   BlockEngine (markers + hashing)
│  ├─ changeset.py         #   atomic/transactional writes (AD-12)
│  ├─ manifest.py          #   owned files + block hashes
│  ├─ config.py            #   ProjectConfig (TOML)
│  ├─ providers/           #   base.py (protocol) + claude_code.py + codex.py
│  ├─ verify.py            #   VerificationRunner
│  ├─ collab.py            #   CollaborationBroker
│  ├─ memory.py            #   MemoryManager
│  └─ evaluate.py          #   EvaluationHarness
├─ eval/scenarios/         # scenario fixtures + rubrics (data)
├─ scripts/                # shell helpers only where necessary
├─ tests/                  # pytest
├─ docs/                   # REQUIREMENTS, ARCHITECTURE, DECISIONS, PROGRESS, PLAN
└─ pyproject.toml          # package + `agentic` entry point
```

**Why split `adapters/` (content) from `agentic/providers/` (code):**
provider-specific *templates* are content the developer can inspect/
edit; provider-specific *logic* is code. This keeps the separation of
responsibilities visible in the tree.

**Core interfaces (illustrative signatures):**

```python
class ProviderAdapter(Protocol):
    name: str
    def render_targets(self, ctx: RenderContext) -> list[FilePlan]: ...
    def discover(self, project: Path) -> Diagnostics: ...      # observed loading
    def invoke_readonly(self, req: OpinionRequest) -> OpinionResult: ...

class ChangeSet:                      # AD-12
    def add(self, plan: FilePlan) -> None: ...
    def diff(self) -> str: ...        # dry-run
    def apply(self) -> ApplyReport: ...   # atomic + transactional

class VerificationRunner:             # AD-8
    def run(self, checks: list[Check]) -> VerificationReport: ...

class CollaborationBroker:            # AD-7
    def preflight(self, project: Path) -> BoundaryStatus: ...
    def second_opinion(self, req: OpinionRequest) -> OpinionResult | Blocked: ...
```

---

## 7. Key control flows

- **init:** ContentRepository → Renderer(+adapters) → ChangeSet
  (preserve existing, dry-run available) → apply → Manifest written →
  MemoryManager scaffolds missing docs. *(AC-1)*
- **update:** re-render → BlockEngine compares hashes → conflicts
  reported, non-conflicts applied atomically; no-op yields zero diffs.
  *(AC-3, AC-21)*
- **verify:** ProjectConfig → VerificationRunner → report (required/
  optional, timeouts, missing tools), exit code reflects required
  failures. *(AC-4)*
- **diagnose:** adapters check supported versions + auth state
  (`codex doctor`), and assert **skill discovery** — Codex via
  `codex debug prompt-input` (skill name appears in the `<skills>`
  block), Claude via its loaded-skills signal. *(AC-2)*
- **second opinion:** skill → Broker.preflight (opt-in + boundaries) →
  `invoke_readonly` or `Blocked`→manual handoff. *(AC-9)*
- **evaluate:** harness runs scenarios × providers × with/without,
  captures evidence, scores. *(AC-6/7/10–20)*

---

## 8. Requirements & milestone mapping

| Milestone | Primary components | ADs |
|-----------|-------------------|-----|
| **M1 Foundation + baselines** | Content, Render, Block, ChangeSet, Manifest, Config, adapters (render), Memory, Eval baseline | AD-1–6, 10–12 |
| **M2 Engineering capabilities** | standards/skills content; Eval capability scenarios | AD-3, 9, 10 |
| **M3 Verification & profiles** | VerificationRunner, `diagnose`, profiles | AD-6, 8 |
| **M4 Cross-provider second opinion** | CollaborationBroker | AD-7 |
| **M5 Deferred** | pin/vendor, write-delegation, hooks | AD-1 (pin) |

M3 is independent of M2 (parallelizable); M4 depends on M1 + M3.

---

## 9. Assumptions & resolved facts

**Resolved by investigation (§2.1):**
- **~~A1~~ RESOLVED.** Codex *does* support native, repo-scoped
  `SKILL.md` with description-driven implicit selection — identical to
  Claude. AD-3 now uses native copy to `.codex/skills/`; no AGENTS
  index. (Was the biggest technical uncertainty; now closed.)
- **A2 RESOLVED (partially).** Filesystem read-only (`-s read-only` /
  `--permission-mode plan`) is *insufficient alone*; MCP/hooks/
  credentials/network require an **isolated provider home** (AD-7).
  Isolation verified to clear MCP; `-c` override verified insufficient.

**Still to validate (not blocking approval):**
- **A3.** Provider structured-output streams expose enough signal for
  objective scoring. *Partially validated (M1 baseline): git diff +
  Claude `--output-format json` are sufficient; capturing Codex
  tool/command events needs further parsing — revisit in M2.*
- **A4.** Subscription vs. metered auth, and provisioning only the
  subscription credential into an isolated home, are distinguishable
  and safe. *Validated for **Codex** (M1 baseline): credential copied
  into a clean `CODEX_HOME` authenticates with 0 MCP servers. **Claude**
  isolation remains partial (no clean home equivalent) — M4.*
- **A5.** Isolation disables **tool-level** network (MCP, web tools,
  shell egress) while preserving the provider's **model-inference**
  connectivity (required for the CLI to run at all) — these are
  distinct. MCP is cleared via a clean `CODEX_HOME` (§2.1); confirm
  `codex exec -s read-only` also blocks shell egress. *Validated in M4
  preflight; `IsolationPolicy` already encodes the distinction
  (`agentic/evaluate.py`).*

---

## 10. Open questions carried to implementation

From REQUIREMENTS §12, now narrowed:
- **Q2** exact marker syntax/hash algorithm (propose `sha256`, 12-char
  prefix) — confirm at implementation.
- **Q5** isolated-home credential provisioning + confirming network-off
  under `-s read-only` (AD-7 gives the shape; validated in M4 preflight).
- **Q7** supported provider CLI version ranges + detection in
  `diagnose`.

Resolved by this document: **Q1** (TOML, AD-5), **Q3** (central XDG,
AD-1), **Q4** (`agentic` entry point, §6), **Q6** (native `SKILL.md`
for both providers; discovery via `codex debug prompt-input`/Claude
signal, selection via evaluation — AD-3, §2.1).

---

## 11. Definition of done (architecture phase)

- Big picture and component responsibilities agreed.
- Each significant decision (AD-1–12) reviewed with its trade-offs.
- Native-first and separation-of-responsibilities upheld; no custom
  infrastructure where a native capability suffices.
- Repository structure and interfaces accepted.
- Assumptions and remaining open questions acknowledged.
- Developer approves this document before implementation begins.
