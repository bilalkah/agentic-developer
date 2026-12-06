# Decisions

Significant decisions and their rationale. Architecture-level decisions
(AD-n) live in `docs/ARCHITECTURE.md`; this file records implementation
choices made during development.

## Technical communication skills

**Choose the skill by what the reader needs.** Posit's `explain` replaces
Magnus's `teach-me` as the source for `explain-for-understanding`. It
fits ordinary technical questions and supports guided practice on request.
RealAdarsh provides patterns for evidence-led engineering reports.
Vercel replaces the Magnus documentation source because it traces
claims to the target version and connects behavior to the reader's task.
The deployed names for explanation and documentation stay the same.

Sentry's blog guide targets its own publication. Asunchu adds media
production and another prose standard. Wondelai has detailed release
guidance, but its broader audit and style workflow overlaps with the
selected documentation and Simple English skills. The selection uses
project conventions for prose, scope, and verification.

## 2026-12-06 — Web profile for React, Next.js, Supabase, and shadcn/ui

**A `web` profile extends `generic`.** It adds `frontend-design`,
`shadcn`, `supabase`, and `supabase-postgres-best-practices`. Detection
looks for a `react` or `next` dependency in a `package.json` outside
`node_modules`. Native sources keep precedence, so existing C, C++, and
PostgreSQL projects keep their profiles.

**Sources are the maintainers' own repositories.** Supabase and shadcn/ui
maintain their skills. Anthropic's `frontend-design` carries its own
Apache-2.0 license file, so the helper now accepts a license in the skill
directory when the repository root has none. shadcn's binary logos are
excluded explicitly, because the helper deploys text only. Its upstream
skill runs `npx shadcn@latest info` on load. The deployed entry point does
not run it, and the guidance prefers the project's pinned CLI version.

**Not selected:** Vercel's React and composition skills (no license file
in the tree), `next-best-practices` (replaced by Next.js bundled docs),
the cache components workflows (only for `cacheComponents`, in the large
Next.js repository), and community bundles that repackage the same skills.

## 2026-12-06 — The live-sync hook is machine-local

**The hook goes in `.claude/settings.local.json`.** Its command holds
the absolute path of this machine's checkout. In the shared
`.claude/settings.json` it was committed, and on another machine every
prompt failed with "No such file or directory". Startup now writes the
hook to the local file and removes managed hooks from the shared file.
If nothing ignores the local file, startup adds it to `.git/info/exclude`,
which changes no tracked file. `includeCoAuthoredBy` stays in the shared
file because it is the same on every machine.

## 2026-11-28 — Live sync reuses native hooks and reloads

**Live sync is a hook that runs `agentic sync`, not a daemon.** During a
session, a native Claude Code `UserPromptSubmit` hook runs `agentic
sync` between turns (never during tool execution). `sync` is `update`
with a content fingerprint so it skips work when the checkout is
unchanged — no polling, no network, no repeated writes. This adds no new
process, dependency, or conversation manager.

**New skills load with `/reload-skills`; instructions refresh through
the hook context.** Verified: `/reload-skills` and `/reload-plugins` are
in-session slash commands, and there is no CLI flag to reload
`AGENTS.md`/`CLAUDE.md`. So the sync notice tells the developer to run
`/reload-skills` for changed skills, and the hook's stdout (injected into
the model's context before each prompt) carries changed instructions.
Both keep the active conversation; we never restart a session. Verified
the hook fires with a real `claude -p` run.

**Codex has no verifiable per-turn hook, so it syncs at start/resume.**
We do not claim a Codex live hook we cannot verify. Both providers stay
independently usable.

## 2026-11-27 — M1 implementation choices

**Managed-block hashing uses the *actual* body, not the declared marker
hash.** When classifying a block on disk, we hash its current content
rather than trusting the `sha256=` in the marker. A hand edit leaves the
declared hash stale, so trusting it would let tampering pass as a safe
update. (See `agentic/changeset.py::_disk_hash`.)

**Recovery needs no journal — the manifest plus an idempotent re-run is
enough.** The manifest records the last-written hash of every target and
is committed last, after atomic per-file writes. A re-run after an
interruption converges: files already written read as `unchanged`, files
not yet written still match the manifest and are `update`, and a file
the user changed meanwhile no longer matches the manifest and is kept as
a `conflict`. An earlier journal was removed as unnecessary
infrastructure; the manifest already distinguishes a partial toolkit
write from a hand edit.

**All writes are confined, atomic, and non-destructive.** Each write
uses a unique temp file in the destination directory, with `fsync` and
`os.replace` and a directory `fsync`. A target that resolves outside the
project root is refused; a symlinked target is refused; `--dry-run`
writes nothing. The toolkit never overwrites content it did not write.

**Project config is TOML, read-only via `tomllib`.** `init` scaffolds a
commented template once and never rewrites it; we avoid a TOML
serialiser dependency. Matches Codex's own `config.toml` convention.

**Isolation separates model-inference connectivity from tool-level
network.** `IsolationPolicy` forbids disabling inference (the CLI can't
run without it) while disabling MCP + web tools + shell egress. Clean
`CODEX_HOME` clears MCP (verified, ARCHITECTURE §2.1).

**Memory docs are developer-owned, outside the manifest.** The toolkit
scaffolds missing memory documents but never tracks or overwrites them,
so project knowledge is never clobbered by `update`.

## 2026-11-27 — M2 capability model

**One skill per capability; always-on judgment stays in the core
standard.** The 11 engineering capabilities (CAP-1..11) are authored as
skills loaded on demand, while scope/autonomy/communication judgment
lives in the concise always-on `standards/core.md`. This keeps the
per-task context small (AD-10) and lets providers select the right
procedure by description.

**Skill descriptions are the selection mechanism — they must be
discriminating.** Each description opens with an imperative "Use …"
trigger stating *when* it applies, enforced by a test. Verified that all
11 are injected into Codex's native `<skills>` block, so selection is
native (no custom router).

**No metered fallback, ever.** The real baseline confirmed subscription
auth for both providers; isolation provisions only the subscription
credential into a clean `CODEX_HOME`. Codex isolation is complete;
Claude's is partial (tracked for M4).

## Daily startup and skill discovery

`agentic start` selects one installed CLI and checks its native
subscription status. It hands the terminal to that CLI in the project
directory, so the provider manages workspace trust, permissions, and
sessions.

New Codex deployments use the documented `.agents/skills/` path.
Existing deployments stay in `.codex/skills/` to preserve their files
and avoid duplicate skills. The installed Codex recognizes both paths.
