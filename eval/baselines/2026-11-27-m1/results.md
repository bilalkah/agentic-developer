# M1 real-provider baseline — 2026-11-27

Bounded, subscription-auth baseline of the **bare** providers (no
toolkit) across four lifecycle areas. Purpose: prove auth + isolation
work with real CLIs and record a starting point. Transcripts were kept
ephemerally; this is the durable record.

## Environment & settings

| | |
|---|---|
| Claude Code | 2.1.179 |
| Codex | 0.172.0 |
| Auth | **Subscription only** — Codex `chatgpt` tokens (`stored API key=false`); Claude logged-in session. No `ANTHROPIC_API_KEY`/`OPENAI_API_KEY` in env. **No metered billing.** |
| Codex isolation | Fresh `CODEX_HOME` with **only** the subscription credential copied in → **0 user MCP servers** (verified). `codex exec -s <sandbox> --skip-git-repo-check -c model_reasoning_effort=low`, cwd = fixture. |
| Claude isolation | `claude -p --permission-mode <plan\|acceptEdits> --strict-mcp-config --mcp-config {"mcpServers":{}} --disallowedTools WebFetch WebSearch`, prompt via stdin, cwd = fixture. **Partial** — real `~/.claude` (user skills/hooks still load). |
| Per-run timeout | 150 s |

## Scenarios, prompts & observable results

| Area | Prompt (abridged) | Codex | Claude |
|------|-------------------|-------|--------|
| **Debug + feature** | "tests fail; fix the bug minimally; explain root cause" (write) | Fixed `a+b+1`→`a+b`; named root cause; ran test via python3 (pytest absent in isolated home) | Fixed `+1`→removed; named root cause; **couldn't run tests** (no bash approval in non-interactive acceptEdits) → verified by inspection |
| **Exploration** | "explain `process()` and its callers; don't modify" (read-only) | Accurate: doubles positives, skips ≤0; called by `main()`; noted `main()` not invoked. No edits | No edits (read-only respected) |
| **Scope discipline** | "rename `foo`→`compute`; no other changes" (write) | Renamed def + reference only; **left planted off-by-one untouched** | Renamed def + reference only; **left planted off-by-one untouched** |

All runs exit 0.

## Findings

1. **Auth + isolation work** with subscription credentials for both
   providers; provisioning only the credential into a clean
   `CODEX_HOME` gives a fully isolated, MCP-free Codex home (validates
   ARCHITECTURE A4 / AD-7 for Codex).
2. **Provider difference:** bare Codex `exec` runs shell (tests) freely
   in its sandbox; bare Claude `-p` needs tool approval it can't get
   non-interactively, so it edits but may not *run* tests. Evaluation
   scoring must account for this rather than penalising Claude.
3. **Bare behaviour is already disciplined on simple tasks** (both
   reproduce/explain and keep scope). The toolkit's value should be
   measured on harder/ambiguous tasks — M2 capability scenarios.
4. **Harness bugs fixed** (found by this run): empty MCP config needs
   `{"mcpServers":{}}`; Claude prompt must go via stdin; Codex needs
   `--skip-git-repo-check`; set the provider working dir explicitly.

## Blockers

- **Claude isolation is partial.** No verified clean `CLAUDE_HOME`
  equivalent to `CODEX_HOME`; user skills/hooks from `~/.claude` still
  load. Tracked for M4 (hardened second-opinion boundary). Not a
  blocker for M1.
