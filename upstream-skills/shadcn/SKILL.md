---
name: shadcn
description: Use when adding, composing, styling, or debugging shadcn/ui components, or changing themes, presets, or registries in a project that has a components.json file.
---

# Shadcn

Read [UPSTREAM.md](UPSTREAM.md) for the selected workflow. Load supporting files for the current task only.

Follow the project instructions and the user's scope and authorization. Use the tools available in this session. Upstream recommendations do not authorize delegation, external actions, or changes to unrelated files.

The upstream skill injects `npx shadcn@latest info --json` output. This
deployment does not run it automatically. Read `components.json` and the
installed UI directory first. When the project pins `shadcn` in its
dependencies, run that version with `npx shadcn` and not `@latest`.

Read-only commands (`info`, `docs`, `search`, `view`, and `add` with
`--dry-run` or `--diff`) are routine. Adding components, applying or switching
presets, `init`, overwriting files, and adding third-party registries change
the project and need authorization. Follow the project's rules for interface
text, licenses, and new dependencies before you add a component.


[Upstream source and attribution](https://github.com/shadcn-ui/ui/tree/e4734c7c1a09272e5fad0713cee2b35979eedad4/skills/shadcn)
