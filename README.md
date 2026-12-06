# Agentic Developer

Shared engineering instructions and project skills for Claude Code and Codex.
Requires Python 3.11+ and an installed Claude Code or Codex CLI.

## Daily use

```sh
cd ~/repos/any-project
~/repos/agentic-developer/agentic.sh start
```

The launcher uses its own checkout as the canonical source and keeps
your working directory. You can start from a subdirectory. It detects
the repository root for project setup. Native source and build
files select `systems`, `cpp`, or `postgresql`. A React or Next.js
dependency in `package.json` selects `web`. Other projects use the
`generic` profile, which includes Docker and Compose. New projects use
`profile = "auto"` in `.agentic/config.toml`. Existing explicit profiles
remain in effect.

Startup creates or refreshes the project's instructions and skills
directly from the checkout. It preserves project instructions and
knowledge. A conflict pauses the sync and opens the provider with the
existing files.

Upstream branch checks run in the background at most once every 24
hours per approved snapshot. Startup applies reviewed snapshots as they
become available in the checkout. Pending revisions and failed
checks leave the active skills in place.

The only installed provider opens automatically. If both Claude Code
and Codex are available, choose one when prompted. Use
`--provider claude_code` or `--provider codex` to choose directly.
The native CLI handles trust, permissions, history, and session resume.

## Live sync

Each `start` already syncs the project from the checkout before it opens
the provider. To also sync during a long session, set live sync in
`.agentic/config.toml`:

```toml
[sync]
live = true
```

With this on, `start` and `update` add a native Claude Code
`UserPromptSubmit` hook that runs `agentic sync` between turns. The hook
holds this machine's path to `agentic.sh`, so it goes in
`.claude/settings.local.json`, which stays out of git. `agentic
sync` is quiet and cheap: it does nothing when the checkout has not
changed, and when standards or skills change it updates the project
files and prints one short line. It never writes over your edits in a
managed file, and it never interrupts a running tool or restarts the
session.

To apply changes in the active conversation without losing it:

- **Skills:** run `/reload-skills` (or `/reload-plugins`) — the sync
  notice tells you when this is needed.
- **Instructions:** the hook runs before your prompt, so updated
  `AGENTS.md`/`CLAUDE.md` content is already in context; re-read
  `AGENTS.md` if the notice asks.

Codex has no comparable per-turn hook, so Codex picks up changes at the
next `start` or when you resume the session (`codex resume --last`).

## Optional maintenance

The launcher uses the Python standard library. Sign in to your
provider with `claude auth login` or `codex login` if needed.

`install`, `init`, `update`, and `verify` remain available through
`agentic.sh`. Use `agentic.sh update --dry-run` to inspect a project sync. Set
`AGENTIC_OFFLINE=1` to skip remote revision checks.

See the [skill inventory and review workflow](docs/SKILLS.md) when
maintaining the toolkit's upstream selection.

Add project checks in `.agentic/config.toml` and run `agentic.sh verify`.

```toml
[[checks]]
name = "tests"
command = "make check"
timeout = 600
```

Automatic cross-provider collaboration is deferred.
