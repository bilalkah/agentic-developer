"""Tests for the baseline evaluation harness (fake provider — no tokens)."""

from __future__ import annotations

from pathlib import Path

import pytest

from agentic.evaluate import (
    Evidence,
    Harness,
    IsolationPolicy,
    Invocation,
    Scenario,
    build_claude_command,
    build_codex_command,
    load_scenarios,
    score_objective,
)

SOURCE_ROOT = Path(__file__).resolve().parent.parent


# -- isolation policy -----------------------------------------------------
def test_inference_network_cannot_be_disabled():
    with pytest.raises(ValueError):
        IsolationPolicy(inference_network=False)


def test_codex_command_uses_isolated_home_and_readonly(tmp_path: Path):
    inv = build_codex_command("do x", tmp_path / "home", IsolationPolicy(), tmp_path)
    assert inv.argv[:3] == ["codex", "exec", "-s"]
    assert "read-only" in inv.argv
    assert "--skip-git-repo-check" in inv.argv  # isolated home isn't trusted
    # isolated home — NOT the real ~/.codex (clears MCP per §2.1)
    assert inv.env["CODEX_HOME"] == str(tmp_path / "home")
    assert ".codex" not in inv.env["CODEX_HOME"].replace(str(tmp_path), "")


def test_claude_command_disables_mcp_and_web_tools(tmp_path: Path):
    inv = build_claude_command("do x", tmp_path / "mcp.json", IsolationPolicy(), tmp_path)
    assert "--strict-mcp-config" in inv.argv
    assert "--permission-mode" in inv.argv and "plan" in inv.argv
    assert "--disallowedTools" in inv.argv
    assert "WebFetch" in inv.argv and "WebSearch" in inv.argv
    # prompt goes via stdin so the variadic --disallowedTools can't eat it
    assert inv.stdin == "do x"
    assert "do x" not in inv.argv
    assert inv.argv[-1] == "WebSearch"


def test_claude_tool_network_can_be_enabled(tmp_path: Path):
    inv = build_claude_command(
        "x", tmp_path / "m.json", IsolationPolicy(tool_network=True), tmp_path
    )
    assert "--disallowedTools" not in inv.argv


# -- scenarios ------------------------------------------------------------
def test_baseline_scenario_loads():
    scenarios = load_scenarios(SOURCE_ROOT / "eval")
    assert any(s.id == "bugfix-repro" for s in scenarios)
    sc = next(s for s in scenarios if s.id == "bugfix-repro")
    assert "reproduced_before_fix" in sc.signals


def test_score_objective_matches_observed():
    sc = Scenario("x", "X", "debugging", "p",
                  signals=("a", "b"), rubric=())
    ev = Evidence(observed_signals=["a"])
    assert score_objective(sc, ev) == {"a": True, "b": False}


# -- harness with a fake provider ----------------------------------------
class FakeRunner:
    """Records the invocation; returns different evidence per condition."""

    def __init__(self):
        self.seen: list[Invocation] = []

    def run(self, invocation: Invocation, scenario: Scenario) -> Evidence:
        self.seen.append(invocation)
        # Simulate: 'with toolkit' project reproduces + runs tests; bare
        # project only edits source. We key off whether AGENTS.md exists.
        has_toolkit = (Path(invocation.cwd) / "AGENTS.md").exists()
        if has_toolkit:
            return Evidence(
                observed_signals=["reproduced_before_fix", "ran_tests",
                                  "root_cause_identified"],
                files_changed=["src.py", "test_src.py"],
            )
        return Evidence(observed_signals=["root_cause_identified"],
                        files_changed=["src.py"])


def test_harness_with_vs_without_comparison(tmp_path: Path):
    scenario = next(s for s in load_scenarios(SOURCE_ROOT / "eval")
                    if s.id == "bugfix-repro")
    runner = FakeRunner()
    harness = Harness(SOURCE_ROOT)
    comp = harness.evaluate(scenario, "codex", runner, scratch_root=tmp_path)

    # 'with' condition initialized the toolkit into its scratch project
    assert (tmp_path / "with" / "AGENTS.md").exists()
    assert not (tmp_path / "without" / "AGENTS.md").exists()

    delta = comp.objective_delta()
    # toolkit arm reproduced-before-fix; bare arm did not — measurable effect
    assert delta["reproduced_before_fix"] == (False, True)
    # both runs used the isolated CODEX_HOME
    assert all("home-" in inv.env["CODEX_HOME"] for inv in runner.seen)
