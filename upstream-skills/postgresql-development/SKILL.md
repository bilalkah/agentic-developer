---
name: postgresql-development
description: Use when developing PostgreSQL backend C or in-server extensions, investigating planner, executor, catalog, WAL, or storage behavior, or designing regression coverage.
---

# Postgresql development

Read [UPSTREAM.md](UPSTREAM.md) for the selected workflow. Load supporting files for the current task only.

Follow the project instructions and the user's scope and authorization. Use the tools available in this session. Upstream recommendations do not authorize delegation, external actions, or changes to unrelated files.

Start with the local PostgreSQL branch and subsystem README files. The upstream specialist tools are optional. For extensions use the target server's pg_config and PGXS, and see [extension conventions](references/extension-conventions.md). Verify on a scratch cluster. Respect memory context lifetimes and PostgreSQL's non-local error handling. Apply patch-series rules only when preparing an authorized upstream submission.

[Upstream source and attribution](https://github.com/gburd/postgres-agent-skills/tree/b2a76e22ef64f42f107d5cf5bc678f9652b5f0f2/postgres/developer)
