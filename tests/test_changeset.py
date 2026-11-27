"""Tests for the safe write path (agentic.changeset)."""

from __future__ import annotations

from pathlib import Path

import pytest

from agentic import blocks
from agentic.changeset import (
    CONFLICT,
    CREATE,
    ESCAPE,
    REMOVE,
    SYMLINK,
    UNCHANGED,
    ChangeSet,
    PathEscapeError,
    WriteSpec,
    write_atomic,
)
from agentic.manifest import Manifest


def owned(path: str, payload: str) -> WriteSpec:
    return WriteSpec(path=path, kind="owned", payload=payload)


def block(path: str, bid: str, body: str) -> WriteSpec:
    return WriteSpec(path=path, kind="block", payload=body, block_id=bid)


# -- atomic IO safety -----------------------------------------------------
def test_write_atomic_leaves_no_temp(tmp_path: Path):
    p = tmp_path / "sub" / "f.txt"
    write_atomic(p, "data")
    assert p.read_text() == "data"
    assert not list(tmp_path.glob("**/.*tmp"))


def test_write_atomic_refuses_symlink(tmp_path: Path):
    real = tmp_path / "real.txt"
    real.write_text("real")
    link = tmp_path / "link.txt"
    link.symlink_to(real)
    with pytest.raises(PathEscapeError):
        write_atomic(link, "hacked")
    assert real.read_text() == "real"  # untouched


# -- basic apply ----------------------------------------------------------
def test_init_creates_files_and_manifest(tmp_path: Path):
    report = ChangeSet(tmp_path, "1.0.0").apply([
        block("AGENTS.md", "core", "the rules"),
        owned(".claude/skills/x/SKILL.md", "---\nname: x\n---\nbody"),
    ])
    assert (tmp_path / "AGENTS.md").exists()
    assert (tmp_path / ".claude/skills/x/SKILL.md").exists()
    assert report.status_counts().get(CREATE) == 2
    assert (tmp_path / ".agentic/manifest.json").exists()


def test_update_is_idempotent_zero_diffs(tmp_path: Path):
    desired = [block("AGENTS.md", "core", "rules"), owned("f", "content")]
    ChangeSet(tmp_path, "1.0.0").apply(desired)
    man1 = (tmp_path / ".agentic/manifest.json").read_bytes()
    agents1 = (tmp_path / "AGENTS.md").read_bytes()

    report2 = ChangeSet(tmp_path, "1.0.0").apply(desired)
    assert set(report2.status_counts()) == {UNCHANGED}
    assert (tmp_path / ".agentic/manifest.json").read_bytes() == man1
    assert (tmp_path / "AGENTS.md").read_bytes() == agents1
    assert report2.written_paths == []


def test_out_of_block_content_preserved_on_update(tmp_path: Path):
    ChangeSet(tmp_path, "1.0.0").apply([block("AGENTS.md", "core", "v1")])
    p = tmp_path / "AGENTS.md"
    p.write_text("# Hand intro\n\n" + p.read_text() + "\n## Hand outro\n")
    ChangeSet(tmp_path, "1.0.0").apply([block("AGENTS.md", "core", "v2")])
    text = p.read_text()
    assert "# Hand intro" in text and "## Hand outro" in text
    assert blocks.find(text, "core").body == "v2"


def test_in_block_manual_edit_is_conflict_not_overwritten(tmp_path: Path):
    ChangeSet(tmp_path, "1.0.0").apply([block("AGENTS.md", "core", "v1")])
    p = tmp_path / "AGENTS.md"
    p.write_text(p.read_text().replace("v1", "HAND-EDIT"))
    report = ChangeSet(tmp_path, "1.0.0").apply([block("AGENTS.md", "core", "v2")])
    assert any(i.status == CONFLICT for i in report.items)
    assert "HAND-EDIT" in p.read_text() and "v2" not in p.read_text()


def test_conflict_overwrite_when_authorized(tmp_path: Path):
    ChangeSet(tmp_path, "1.0.0").apply([block("AGENTS.md", "core", "v1")])
    p = tmp_path / "AGENTS.md"
    p.write_text(p.read_text().replace("v1", "HAND-EDIT"))
    ChangeSet(tmp_path, "1.0.0").apply([block("AGENTS.md", "core", "v2")],
                                       overwrite_conflicts=True)
    assert blocks.find(p.read_text(), "core").body == "v2"


def test_preexisting_owned_file_not_clobbered(tmp_path: Path):
    target = tmp_path / ".claude/skills/x/SKILL.md"
    target.parent.mkdir(parents=True)
    target.write_text("user's own skill")
    report = ChangeSet(tmp_path, "1.0.0").apply(
        [owned(".claude/skills/x/SKILL.md", "toolkit skill")]
    )
    assert any(i.status == CONFLICT for i in report.items)
    assert target.read_text() == "user's own skill"


def test_removed_skill_resources_preserve_user_changes(tmp_path: Path):
    prefix = ".agents/skills/example"
    clean = owned(f"{prefix}/scripts/retired.sh", "previous reviewed script")
    edited = owned(f"{prefix}/references/edited.md", "previous reference")
    keep = owned(f"{prefix}/SKILL.md", "current skill")
    ChangeSet(tmp_path).apply([clean, edited, keep])
    (tmp_path / edited.path).write_text("user notes")
    custom = tmp_path / prefix / "custom.md"
    custom.write_text("personal skill notes")

    changes = ChangeSet(tmp_path)
    assert any(item.status == REMOVE for item in changes.plan([keep]).items)
    assert (tmp_path / clean.path).is_file()
    report = changes.apply([keep], overwrite_conflicts=True)
    assert report.removed_paths == [clean.path]
    assert not (tmp_path / clean.path).exists()
    assert len(report.conflicts) == 1 and report.conflicts[0].spec.path == edited.path
    assert (tmp_path / edited.path).read_text() == "user notes"
    assert custom.read_text() == "personal skill notes"


# -- filesystem safety ----------------------------------------------------
def test_write_outside_project_is_refused(tmp_path: Path):
    project = tmp_path / "proj"
    project.mkdir()
    report = ChangeSet(project, "1.0.0").apply([owned("../escape.md", "evil")])
    assert any(i.status == ESCAPE for i in report.items)
    assert not (tmp_path / "escape.md").exists()


def test_symlink_target_inside_project_is_refused(tmp_path: Path):
    project = tmp_path / "proj"
    project.mkdir()
    real = project / "real.md"
    real.write_text("real data")
    (project / "link.md").symlink_to(real)  # in-project symlink
    report = ChangeSet(project, "1.0.0").apply([owned("link.md", "new")])
    assert any(i.status == SYMLINK for i in report.items)
    assert real.read_text() == "real data"  # not written through
    assert (project / "link.md").is_symlink()  # symlink intact


def test_symlink_pointing_outside_is_refused(tmp_path: Path):
    project = tmp_path / "proj"
    project.mkdir()
    outside = tmp_path / "outside.md"
    outside.write_text("outside data")
    (project / "link.md").symlink_to(outside)  # escapes on resolve
    report = ChangeSet(project, "1.0.0").apply([owned("link.md", "new")])
    # blocked either way (resolve-containment fires first) — never written
    assert any(i.status in (SYMLINK, ESCAPE) for i in report.items)
    assert outside.read_text() == "outside data"


# -- interrupted-update convergence (no journal needed) -------------------
def test_interrupted_update_converges_and_protects_manual_edits(tmp_path: Path):
    # Establish an owned baseline: A, B at v1; manifest records them.
    ChangeSet(tmp_path, "1.0.0").apply([owned("A", "x"), owned("B", "y")])
    # Simulate a crash mid-update to v2: A was written, B was not, and a
    # new file C was created by the user meanwhile. Manifest still at v1.
    (tmp_path / "A").write_text("x2")       # already written -> unchanged
    (tmp_path / "C").write_text("userC")    # user's file, unmanaged
    report = ChangeSet(tmp_path, "1.0.0").apply(
        [owned("A", "x2"), owned("B", "y2"), owned("C", "toolkitC")]
    )
    statuses = {i.spec.path: i.status for i in report.items}
    assert statuses["A"] == UNCHANGED      # converged, no rewrite
    assert statuses["B"] == "update"       # completed the partial update
    assert statuses["C"] == CONFLICT       # user's file protected
    assert (tmp_path / "B").read_text() == "y2"
    assert (tmp_path / "C").read_text() == "userC"
