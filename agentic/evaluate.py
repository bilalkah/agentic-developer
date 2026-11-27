"""Baseline behavioural evaluation (ARCHITECTURE AD-9; REQUIREMENTS FR-E).

Lightweight: scenarios are data, a provider runs in an **isolated home**
so global config/MCP/skills/credentials cannot contaminate the
with/without comparison, and evidence (changed files + structured
output) is captured for objective scoring. Subjective qualities are left
to a human rubric.

Isolation distinguishes two kinds of network access (per the M1
directive):

* **Model-inference connectivity** — the provider process's own
  connection to its model endpoint. **Required**; never disabled.
* **Tool-level network access** — MCP servers, web tools, shell egress.
  **Disabled** in the hardened home (clean ``CODEX_HOME`` clears MCP —
  verified in ARCHITECTURE §2.1; Claude via ``--strict-mcp-config`` +
  disallowed web tools).

Only the command-builders and scoring are exercised in the test suite;
real provider execution is opt-in (it costs tokens).
"""

from __future__ import annotations

import subprocess
import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Protocol


@dataclass(frozen=True)
class IsolationPolicy:
    """What the hardened/isolated run permits.

    ``inference_network`` is always True — the provider cannot run
    without reaching its model. ``tool_network`` and ``mcp`` gate the
    *tool-level* egress we actually want to control.
    """

    sandbox: str = "read-only"  # codex: read-only | workspace-write
    mcp: bool = False  # MCP servers enabled?
    tool_network: bool = False  # web tools / shell egress enabled?
    inference_network: bool = True  # model endpoint — must stay on

    def __post_init__(self) -> None:
        if not self.inference_network:
            raise ValueError("inference_network cannot be disabled — the CLI "
                             "needs it to function")


# Empty but *valid* MCP config: Claude rejects `{}` — it needs the key.
EMPTY_MCP_CONTENT = '{"mcpServers": {}}\n'


@dataclass(frozen=True)
class Invocation:
    argv: list[str]
    env: dict[str, str]
    cwd: str
    stdin: str | None = None


def build_codex_command(
    prompt: str, codex_home: Path, policy: IsolationPolicy, cwd: Path
) -> Invocation:
    """Codex ``exec`` in an isolated home (verified working in M1 baseline).

    A clean ``CODEX_HOME`` (credential provisioned, no ``config.toml``)
    has **0 MCP servers** (verified §2.1). ``--skip-git-repo-check`` is
    required because the isolated home is not a trusted dir. The sandbox
    blocks writes/shell egress but not the provider's own model
    connection.
    """
    argv = ["codex", "exec", "-s", policy.sandbox, "--skip-git-repo-check", prompt]
    env = {"CODEX_HOME": str(codex_home)}
    return Invocation(argv=argv, env=env, cwd=str(cwd))


def build_claude_command(
    prompt: str, empty_mcp_config: Path, policy: IsolationPolicy, cwd: Path
) -> Invocation:
    """Claude ``-p`` in plan (read-only) mode with MCP + web tools off.

    ``--strict-mcp-config`` + an empty-but-valid ``--mcp-config`` ignores
    all other MCP servers; web tools are disallowed. The prompt is passed
    on **stdin** so the variadic ``--disallowedTools`` cannot consume it
    (a bug caught by the M1 real baseline). Model-inference is untouched.
    """
    argv = ["claude", "-p", "--permission-mode", "plan",
            "--strict-mcp-config", "--mcp-config", str(empty_mcp_config),
            "--output-format", "json"]
    if not policy.tool_network:
        argv += ["--disallowedTools", "WebFetch", "WebSearch"]
    return Invocation(argv=argv, env={}, cwd=str(cwd), stdin=prompt)


@dataclass(frozen=True)
class Scenario:
    id: str
    title: str
    lifecycle: str
    prompt: str
    signals: tuple[str, ...]  # objective signals expected in evidence
    rubric: tuple[str, ...]  # subjective criteria for human scoring

    @classmethod
    def load(cls, path: Path) -> "Scenario":
        data = tomllib.loads(path.read_text("utf-8"))
        return cls(
            id=data["id"],
            title=data.get("title", data["id"]),
            lifecycle=data.get("lifecycle", "general"),
            prompt=data["prompt"],
            signals=tuple(data.get("signals", [])),
            rubric=tuple(data.get("rubric", [])),
        )


def load_scenarios(eval_root: Path) -> list[Scenario]:
    root = Path(eval_root) / "scenarios"
    out: list[Scenario] = []
    if not root.is_dir():
        return out
    for d in sorted(root.iterdir()):
        sc = d / "scenario.toml"
        if sc.exists():
            out.append(Scenario.load(sc))
    return out


@dataclass
class Evidence:
    """Observable evidence captured from a run."""

    raw_output: str = ""
    commands: list[str] = field(default_factory=list)
    files_changed: list[str] = field(default_factory=list)
    observed_signals: list[str] = field(default_factory=list)


class Runner(Protocol):
    def run(self, invocation: Invocation, scenario: Scenario) -> Evidence:
        ...


def score_objective(scenario: Scenario, evidence: Evidence) -> dict[str, bool]:
    """Which expected objective signals were observed."""
    observed = set(evidence.observed_signals)
    return {sig: (sig in observed) for sig in scenario.signals}


@dataclass
class ConditionResult:
    condition: str  # "with" | "without"
    provider: str
    evidence: Evidence
    objective: dict[str, bool]


class SubprocessRunner:
    """Executes the provider for real. Not used in the test suite."""

    def __init__(self, timeout: int = 300):
        self.timeout = timeout

    def run(self, invocation: Invocation, scenario: Scenario) -> Evidence:  # pragma: no cover
        import os

        proc = subprocess.run(
            invocation.argv,
            cwd=invocation.cwd,
            env={**os.environ, **invocation.env},
            input=invocation.stdin,
            capture_output=True,
            text=True,
            timeout=self.timeout,
        )
        changed = _git_changed(Path(invocation.cwd))
        return Evidence(raw_output=proc.stdout, files_changed=changed)


def _git_changed(root: Path) -> list[str]:
    try:
        out = subprocess.run(
            ["git", "status", "--porcelain"], cwd=root,
            capture_output=True, text=True, timeout=30,
        ).stdout
    except Exception:  # pragma: no cover
        return []
    return [line[3:] for line in out.splitlines() if line.strip()]


@dataclass
class Comparison:
    scenario_id: str
    provider: str
    with_result: ConditionResult
    without_result: ConditionResult

    def objective_delta(self) -> dict[str, tuple[bool, bool]]:
        """signal -> (without, with) observation — the measurable effect."""
        return {
            sig: (self.without_result.objective.get(sig, False),
                  self.with_result.objective.get(sig, False))
            for sig in set(self.with_result.objective) | set(self.without_result.objective)
        }


class Harness:
    """Prepares isolated conditions and runs a scenario for comparison."""

    def __init__(self, source_root: Path):
        self.source_root = Path(source_root)

    def prepare(self, scenario: Scenario, provider: str, *, with_toolkit: bool,
                scratch_root: Path, isolated_home: Path,
                policy: IsolationPolicy) -> Invocation:
        import os

        scratch = Path(scratch_root) / ("with" if with_toolkit else "without")
        scratch.mkdir(parents=True, exist_ok=True)
        subprocess.run(["git", "init", "-q"], cwd=scratch, check=False)

        if with_toolkit:
            from .cli import main as cli_main

            prev = os.environ.get("AGENTIC_SOURCE_ROOT")
            os.environ["AGENTIC_SOURCE_ROOT"] = str(self.source_root)
            try:
                import io

                cli_main(["init", "--path", str(scratch),
                          "--providers", provider], out=io.StringIO())
            finally:
                if prev is None:
                    os.environ.pop("AGENTIC_SOURCE_ROOT", None)
                else:
                    os.environ["AGENTIC_SOURCE_ROOT"] = prev

        isolated_home.mkdir(parents=True, exist_ok=True)
        if provider == "codex":
            return build_codex_command(scenario.prompt, isolated_home, policy, scratch)
        if provider == "claude_code":
            empty_mcp = isolated_home / "empty-mcp.json"
            empty_mcp.write_text(EMPTY_MCP_CONTENT)
            return build_claude_command(scenario.prompt, empty_mcp, policy, scratch)
        raise ValueError(f"unknown provider: {provider}")

    def evaluate(self, scenario: Scenario, provider: str, runner: Runner, *,
                 scratch_root: Path, policy: IsolationPolicy | None = None) -> Comparison:
        policy = policy or IsolationPolicy()
        results: dict[str, ConditionResult] = {}
        for with_toolkit in (False, True):
            label = "with" if with_toolkit else "without"
            home = Path(scratch_root) / f"home-{label}"
            inv = self.prepare(scenario, provider, with_toolkit=with_toolkit,
                               scratch_root=scratch_root, isolated_home=home,
                               policy=policy)
            evidence = runner.run(inv, scenario)
            results[label] = ConditionResult(
                condition=label, provider=provider, evidence=evidence,
                objective=score_objective(scenario, evidence),
            )
        return Comparison(scenario_id=scenario.id, provider=provider,
                          with_result=results["with"], without_result=results["without"])
