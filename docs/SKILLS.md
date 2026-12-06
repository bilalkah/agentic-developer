# Engineering skills

Profiles deploy the entries in [the upstream selection](../upstream/selection.toml)
and the local skills they list. The deployed name may differ from the
upstream name to keep existing project installations compatible. Each
entry point links to the original skill and loads references on demand.

## Software engineering

| Capability | Deployed skill | Source | Why this skill |
| --- | --- | --- | --- |
| Ideas, new features, and design alternatives | `brainstorming` | Superpowers | Explores goals and trade-offs in conversation before implementation. Project scope, autonomy, Simple English, and documentation rules govern the discussion. |
| Requirements and acceptance criteria | `clarify-requirements` | Local | Uses code and project records first and asks only questions that change the outcome. |
| Implementation planning | `implementation-planning` | Magnus | Maps dependencies, rollout, rollback, and observable completion points. |
| Architecture, system design, distributed systems | `design-architecture` | Magnus `software-architecture` | Uses quality scenarios, ownership, consistency and failure contracts, and evidence for trade-offs. |
| Implementation | `implement-in-scope` | Local | Keeps routine work autonomous and applies the project's layering, scope, and compatibility rules. |
| Interfaces and module boundaries | `codebase-design` | Pocock | Tests whether a small interface hides real complexity and supports observable tests. |
| Clean code, SOLID, patterns, refactoring | `programming-principles` | Magnus | Routes specific problems to focused references, with behavior-preserving refactoring and pattern trade-offs. |
| Code review | `review-code` | Sentry `code-review` | Covers side effects, backward compatibility, runtime, performance, and functional test gaps. |
| Test design and regression tests | `design-tests` | Pocock `tdd` | Uses public behavior boundaries, independent expected results, and negative controls. |
| Property tests | `property-based-testing` | Trail of Bits | Covers generators, shrinking, counterexamples, and testing whole input domains. |
| Debugging and root cause | `reproduce-before-fix` | Pocock `diagnosing-bugs` | Builds a repeatable failure loop, minimizes it, tests competing hypotheses, and verifies the fix. |
| Verification | `verification-before-completion` | Superpowers | Ties each completion claim to a current command and its output. |
| Defensive security and correctness | `secure-software-engineering` | Magnus | Covers authorization, trust boundaries, data handling, dependencies, and evidence for secure defaults. |

## Systems engineering

| Capability | Deployed skill | Source | Why this skill |
| --- | --- | --- | --- |
| C, POSIX, ownership and memory safety | `c-systems-programming` | Local | Covers allocation lifetimes, overflow, partial failure, descriptors, and short I/O with the project's compiler and C standard. |
| Modern C++ | `modern-cpp` | Trail of Bits | Versioned idioms and anti-pattern references for ownership, lifetimes, error handling, and hardening. |
| PostgreSQL kernel, extensions, and storage internals | `postgresql-development` | gburd `postgres-developer` | Covers generated catalogs, backend error handling, build and regression traps, and extension conventions. |
| Storage engine selection and consistency | `design-architecture` | Magnus | Its storage reference covers workload fit, durability, amplification, and the trade-offs of derived state. |
| Linux runtime behavior | `strace-ltrace` | Low-level | Traces syscall and library boundaries with examples for I/O, process, and permission problems. |
| Docker images and Compose | `docker-dev-environments`, `docker-compose-patterns` | Docker `docker-build-strategies`, `docker-compose-patterns` | Separates image layers and build verification from service readiness, volumes, and development overrides. |
| GDB | `gdb-debugging` | Low-level `gdb` | Breakpoints, optimized builds, threads, core files, and debugger scripting with reference examples. |
| Build systems | `cmake`, `make`, `meson` | Low-level | Project-specific targets, dependencies, generators, cross-builds, and incremental rebuild diagnosis. |
| Sanitizers and Valgrind | `sanitizers`, `valgrind` | Low-level | Compiler instrumentation and report interpretation alongside independent analysis of existing native binaries. |
| Concurrency | `memory-model`, `concurrency-debugging` | Low-level | Separates memory ordering and publication from diagnosing races, lock inversions, and deadlocks. |
| Profiling and benchmarking | `linux-perf`, `benchmark` | Low-level, gburd | Separates sampling and hardware counters from repeatable A/B design, warm-up, drift, and variance. |
| Binary analysis, ABI, ELF | `elf-inspection`, `abi-and-calling-conventions` | Low-level | Separates object metadata and linkage diagnosis from argument passing, stack alignment, and platform ABI. |

## Web applications

The `web` profile extends `generic`. Startup selects it when a
`package.json` outside `node_modules` depends on `react` or `next`, and
the project has no native sources.

| Capability | Deployed skill | Source | Why this skill |
| --- | --- | --- | --- |
| Visual direction, typography, and interface copy | `frontend-design` | Anthropic | Pushes deliberate layout and type choices and plain interface copy. The project's design system, brand, and license rules take precedence. |
| shadcn/ui components, themes, and registries | `shadcn` | shadcn/ui | Maintained by the component authors. Covers composition rules, forms, icons, styling, presets, and the CLI. |
| Supabase Auth, clients, RLS, Storage, and functions | `supabase` | Supabase | Security checklist for auth and RLS traps, and current-documentation lookups. The project's migration workflow takes precedence. |
| Postgres schema, indexes, RLS, and query performance | `supabase-postgres-best-practices` | Supabase | Short rule files with incorrect and correct SQL, loaded one at a time. |

## Research, teaching, and communication

| Capability | Deployed skill | Source | Why this skill |
| --- | --- | --- | --- |
| Technical research | `research-technical` | Magnus `research-methodology` | Source evaluation and technical verification references help tie claims to primary sources or reproductions. |
| Codebase exploration, navigation, tracing, current architecture | `explore-codebase` | Data System School `investigate-codebase` | Gives a repository map, a thin execution slice, and separate static, runtime, and inferred evidence. |
| Technical concepts, code, architecture, and guided learning | `explain-for-understanding` | Posit `explain` | Gives the answer first, then traces how the parts interact using the relevant code or an example. Uses predictions and feedback for guided practice. |
| Engineering reports and articles | `technical-blog-writing` | RealAdarsh `technical-blog-writing` | Provides patterns for deep dives, before-and-after changes, decisions, experiments, benchmarks, and postmortems. Connects the method and evidence to trade-offs and lessons. |
| Technical diagrams | `c4-diagramming` | Magnus | Uses audience and scope to choose a C4 level or Mermaid rendering and checks labels, direction, and accessibility. |
| Simplified Technical English | `simple-english` | Jimmy Byrd `simplified-technical-english` | Issue 9 guidance, vocabulary and writing references, and optional lookup against a locally provided official PDF. |
| Maintained developer and release documentation | `write-concise-docs` | Vercel `technical-writer` | Uses task, concept, reference, troubleshooting, migration, and release patterns. Checks behavior against the target version and explains what changes for the reader. |
| Code comments | `code-commenting` | Local | Preserves the preference for short comments about rationale, constraints, and invariants. |
| Git worktrees and commit messages | `git-worktrees`, `git-commits` | Superpowers `using-git-worktrees`, local | Isolated checkouts and concise, imperative subjects with the reason for each commit. |
| Project knowledge and resumption | `maintain-project-memory` | Local | Reconciles Markdown decisions and progress with the working tree, without an external memory service. |

## Upstream repositories and licenses

| Source | Submodule location | License |
| --- | --- | --- |
| [Docker](https://github.com/docker/skills) | `upstream/docker` | Apache-2.0 |
| [gburd](https://github.com/gburd/postgres-agent-skills) | `upstream/postgres` | CC0-1.0 |
| [Low-level](https://github.com/mohitmishra786/low-level-dev-skills) | `upstream/low-level` | MIT |
| [Trail of Bits](https://github.com/trailofbits/skills) | `upstream/trailofbits` | CC BY-SA 4.0 |
| [Pocock](https://github.com/mattpocock/skills) | `upstream/pocock` | MIT |
| [Data System School](https://github.com/Data-System-School/agent-skills) | `upstream/dss` | MIT |
| [Magnus](https://github.com/magnus919/agent-skills) | `upstream/magnus` | MIT |
| [Superpowers](https://github.com/obra/superpowers) | `upstream/superpowers` | MIT |
| [Sentry](https://github.com/getsentry/skills) | `upstream/sentry` | Apache-2.0 |
| [Jimmy Byrd](https://github.com/TheAngryByrd/simplified-technical-english-skill) | `upstream/ste` | MIT |
| [Posit workshop by Garrick Aden-Buie and Sara Altman](https://github.com/posit-conf-2026/llms) | `upstream/posit` | CC BY-SA 4.0 |
| [RealAdarsh](https://github.com/RealAdarsh/skills) | `upstream/realadarsh` | MIT |
| [Vercel](https://github.com/vercel-labs/agent-desktop) | `upstream/vercel` | Apache-2.0 |
| [Supabase](https://github.com/supabase/agent-skills) | `upstream/supabase` | MIT |
| [shadcn/ui](https://github.com/shadcn-ui/ui) | `upstream/shadcn` | MIT |
| [Anthropic](https://github.com/anthropics/skills) | `upstream/anthropic` | Apache-2.0 (`frontend-design` only; the repository has no root license) |

## Local skills and remaining gaps

Retained local skills are `clarify-requirements`, `implement-in-scope`,
`code-commenting`, `git-commits`, `maintain-project-memory`, and
`c-systems-programming`. The other 13 local skills were replaced in place
under their existing deployed names. The replaced local copies are
removed from the canonical collection.

- Requirements and implementation alternatives included [Requirements Analysis](https://github.com/Emmraan/agent-skills/tree/main/skills/agent-meta/requirements-analysis), [Copilot specifications](https://github.com/github/awesome-copilot/tree/main/skills/create-specification), and [Pocock's implement skill](https://github.com/mattpocock/skills/tree/main/skills/engineering/implement). Their mandatory phase gates, fixed artifacts, or required companion review conflict with routine autonomous work. The retained local workflows cover day-to-day engineering. A full stakeholder elicitation or product specification workflow remains outside the collection.
- For C, [Han's C Systems Programming](https://github.com/TheBushidoCollective/han/tree/main/plugins/languages/c/skills/c-systems-programming) is tutorial-oriented, and [Trail of Bits C Review](https://github.com/trailofbits/skills/tree/main/plugins/c-review) requires a provider-specific orchestration workflow. Native C guidance and Linux tracing are covered. A Linux driver or kernel-module development workflow remains outside the collection.
- PostgreSQL backend guidance covers storage and durability in its target engine. The architecture reference covers general storage trade-offs. Engine-specific RocksDB or WiredTiger implementation remains a gap. Supabase's SQL schema and policy guidance addresses database usage rather than in-server C. [Supabase Postgres best practices](https://github.com/supabase/agent-skills/tree/main/skills/supabase-postgres-best-practices)
- For web applications, [Vercel's agent skills](https://github.com/vercel-labs/agent-skills) (`react-best-practices`, `composition-patterns`, `web-design-guidelines`) state MIT only in skill metadata and the README. The reviewed tree has no license file, so they are not redistributed. Next.js 16.3 and later deliver the former `next-best-practices` content through bundled docs and generated agent rules, so it is no longer a skill. The cache components workflows live in the full [Next.js repository](https://github.com/vercel/next.js/tree/canary/skills) and apply only when `cacheComponents` is on. [laguagu's bundle](https://github.com/laguagu/claude-code-nextjs-skills) repackages these sources, so the originals are used instead.
- Worktrees and commit messages are covered. General recovery, advanced history editing, and remote administration lack a selected skill. The broader [Dashed Git skill](https://github.com/dashed/claude-marketplace/tree/master/plugins/git/skills/git) had no applicable redistribution license in the reviewed tree.
- The provider collections supplied useful comparisons. OpenAI's Notion research skill assumes Notion, and Anthropic's document co-authoring workflow calls for an extended collaboration process. The selected research and documentation skills work with local evidence and project files. [OpenAI research documentation](https://github.com/openai/skills/tree/main/skills/.curated/notion-research-documentation) · [Anthropic doc co-authoring](https://github.com/anthropics/skills/tree/main/skills/doc-coauthoring)

## Updating the selection

Daily startup syncs the approved snapshot automatically and checks
upstream branch revisions in the background. Use the following steps
when reviewing and approving an upstream change for the toolkit.

```bash
git submodule update --init
python scripts/update_skills.py
```

The helper fetches each configured default branch and lists changed
selected files and licenses. A pending update returns exit status 1.
In the review command it prints, inspect the changed skill instructions,
references, and scripts. After review, use the reported commit:

```bash
git -C upstream/REPOSITORY switch --detach REVIEWED_COMMIT
git add upstream/REPOSITORY
python scripts/update_skills.py --sync
python scripts/update_skills.py --verify
```

Record the changed gitlinks,
`upstream/selection.toml`, and generated `upstream-skills/` files together
when committing the update. The generated approval record binds each
file to its reviewed bytes. `agentic.sh start` picks up the approved
snapshot directly from the checkout. Projects can
start without a submodule checkout.

The helper exports from staged gitlinks. A skill needs a license file at
the repository root or in its own directory. Reviewed files that the
skill does not need, such as binary logos, are listed in the entry's
`exclude`; each excluded path must exist in the pinned revision. A changed or newly added
executable or Docker template blocks export until its exact SHA-256 is
recorded in the selection after inspection. Brainstorming's optional
browser companion uses Bash and Node.js when requested. The export
helper never runs the packaged scripts.
