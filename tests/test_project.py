"""Profile detection from a project's source tree."""

from __future__ import annotations

from pathlib import Path

from agentic.project import detect_profile


def write(path: Path, text: str = "") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


def test_next_app_in_a_subdirectory_selects_web(tmp_path):
    write(tmp_path / "web/package.json", '{"dependencies": {"next": "16.4.6"}}')
    assert detect_profile(tmp_path) == ("web", False)


def test_react_dependency_selects_web(tmp_path):
    write(tmp_path / "package.json", '{\n  "dependencies": {\n    "react" : "19.3.0"\n  }\n}')
    assert detect_profile(tmp_path) == ("web", False)


def test_package_without_react_or_next_stays_generic(tmp_path):
    write(tmp_path / "package.json", '{"dependencies": {"react-markdown": "1", "express": "5"}}')
    assert detect_profile(tmp_path) == ("generic", False)


def test_react_inside_node_modules_is_ignored(tmp_path):
    write(tmp_path / "package.json", '{"name": "tool"}')
    write(tmp_path / "node_modules/x/package.json", '{"dependencies": {"react": "19"}}')
    assert detect_profile(tmp_path) == ("generic", False)


def test_native_sources_take_precedence_over_web(tmp_path):
    write(tmp_path / "package.json", '{"dependencies": {"react": "19"}}')
    write(tmp_path / "src/main.c")
    assert detect_profile(tmp_path) == ("systems", False)
