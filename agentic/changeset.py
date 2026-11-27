"""The single safe write path (ARCHITECTURE AD-4, AD-12).

Every file the toolkit writes goes through :class:`ChangeSet`. Safety
rules:

* **Atomic writes** — a unique temp file in the same directory, then
  ``fsync`` + ``os.replace`` + directory ``fsync``. A reader never sees a
  partial file.
* **Stay inside the project** — a target that resolves outside the
  project root is refused.
* **Never follow a symlink target** — a symlinked target is treated as a
  conflict, not overwritten.
* **Managed blocks vs owned files** — block targets fold into a shared
  file and preserve all other content; owned files are rewritten whole.
* **No silent overwrite** — a target whose on-disk content diverges from
  what the toolkit last wrote (recorded in the manifest) is a conflict
  and is kept.

Recovery needs no journal. The manifest records the last-written hash of
every target, writes are atomic per file, and the manifest is committed
last. After an interruption, a plain re-run converges: files already
written read as ``unchanged``; files not yet written still match the
manifest and are ``update``; a file a user changed meanwhile no longer
matches the manifest and is a ``conflict``.
"""

from __future__ import annotations

import os
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

from . import blocks
from .manifest import MANIFEST_NAME, Manifest, Target

# Plan status values.
UNCHANGED = "unchanged"
CREATE = "create"
UPDATE = "update"
REMOVE = "remove"
CONFLICT = "conflict"  # on-disk content was changed by hand
SYMLINK = "symlink"  # target is a symlink — refuse to write through it
ESCAPE = "escape"  # target resolves outside the project — refuse

_WRITABLE = {CREATE, UPDATE}
_BLOCKED = {CONFLICT, SYMLINK, ESCAPE}


class PathEscapeError(Exception):
    """A target path resolves outside the project root."""


# --------------------------------------------------------------------- IO
def write_atomic(path: Path, text: str) -> None:
    """Atomically write ``text`` to ``path``.

    Refuses to write through a symlink. Uses a unique temp file in the
    destination directory, fsyncs the file and the directory, then
    renames into place.
    """
    path = Path(path)
    if path.is_symlink():
        raise PathEscapeError(f"refusing to write through symlink: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(text)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, path)
        _fsync_dir(path.parent)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def _fsync_dir(directory: Path) -> None:
    try:
        dir_fd = os.open(directory, os.O_RDONLY)
    except OSError:
        return
    try:
        os.fsync(dir_fd)
    except OSError:  # some filesystems don't support directory fsync
        pass
    finally:
        os.close(dir_fd)


# ------------------------------------------------------------------ model
@dataclass(frozen=True)
class WriteSpec:
    """A desired toolkit artefact.

    ``kind`` ``"owned"`` → ``payload`` is the whole file content.
    ``kind`` ``"block"`` → ``payload`` is the block body, placed under
    ``block_id`` inside the shared file at ``path``.
    """

    path: str
    kind: str
    payload: str
    block_id: str | None = None

    @property
    def intended_hash(self) -> str:
        return blocks.content_hash(self.payload)

    def target(self) -> Target:
        return Target(
            path=self.path,
            kind=self.kind,
            hash=self.intended_hash,
            block_id=self.block_id,
        )

    def key(self) -> str:
        return self.target().key()


@dataclass(frozen=True)
class PlanItem:
    spec: WriteSpec
    status: str


@dataclass
class Report:
    items: list[PlanItem] = field(default_factory=list)
    written_paths: list[str] = field(default_factory=list)
    removed_paths: list[str] = field(default_factory=list)

    @property
    def conflicts(self) -> list[PlanItem]:
        return [i for i in self.items if i.status in _BLOCKED]

    def status_counts(self) -> dict[str, int]:
        counts: dict[str, int] = {}
        for i in self.items:
            counts[i.status] = counts.get(i.status, 0) + 1
        return counts


# -------------------------------------------------------------- changeset
class ChangeSet:
    def __init__(self, project_root: Path, source_version: str = "0.0.0"):
        self.root = Path(project_root)
        self.source_version = source_version
        self.agentic_dir = self._abs(".agentic")
        self.manifest_path = self.agentic_dir / MANIFEST_NAME
        if self.agentic_dir.is_symlink() or self.manifest_path.is_symlink():
            raise PathEscapeError("refusing to write project state through a symlink")
        self.manifest = Manifest.load(self.manifest_path)

    # -- path safety ------------------------------------------------
    def _abs(self, rel: str) -> Path:
        """Join ``rel`` onto the root, refusing paths that escape it."""
        root = self.root.resolve()
        candidate = (root / rel).resolve()
        if candidate != root and root not in candidate.parents:
            raise PathEscapeError(rel)
        return self.root / rel

    # -- on-disk inspection -----------------------------------------
    def _disk_hash(self, path: Path, spec: WriteSpec) -> str | None:
        if spec.kind == "owned":
            return blocks.content_hash(path.read_text("utf-8")) if path.exists() else None
        if not path.exists():
            return None
        block = blocks.find(path.read_text("utf-8"), spec.block_id or "")
        # Hash the *actual* body, not the declared marker hash: a hand
        # edit inside a block leaves the declared hash stale.
        return blocks.content_hash(block.body) if block is not None else None

    def _classify(self, spec: WriteSpec, baseline: dict[str, Target]) -> str:
        try:
            path = self._abs(spec.path)
        except PathEscapeError:
            return ESCAPE
        if path.is_symlink() or path.resolve() != self.root.resolve() / spec.path:
            return SYMLINK
        disk = self._disk_hash(path, spec)
        intended = spec.intended_hash
        if disk == intended:
            return UNCHANGED
        if disk is None:
            return CREATE
        prior = baseline.get(spec.key())
        if prior is not None and disk == prior.hash:
            return UPDATE
        return CONFLICT

    # -- planning ---------------------------------------------------
    def plan(self, desired: list[WriteSpec]) -> Report:
        baseline = self.manifest.by_key()
        items = [PlanItem(s, self._classify(s, baseline)) for s in desired]
        for key in sorted(baseline.keys() - {s.key() for s in desired}):
            target = baseline[key]
            relative = Path(target.path)
            if (
                target.kind != "owned" or len(relative.parts) < 4
                or relative.parts[:2] not in {
                    (".agents", "skills"), (".claude", "skills"), (".codex", "skills"),
                }
                or ".." in relative.parts
            ):
                continue
            status = self._retired_skill_status(target)
            if status is not None:
                items.append(PlanItem(WriteSpec(target.path, "owned", ""), status))
        return Report(items=items)

    def _retired_skill_status(self, target: Target) -> str | None:
        try:
            path = self._abs(target.path)
        except PathEscapeError:
            return ESCAPE
        if path.resolve() != self.root.resolve() / target.path:
            return SYMLINK
        if not path.exists():
            return None
        if not path.is_file():
            return CONFLICT
        try:
            disk = blocks.content_hash(path.read_text("utf-8"))
        except UnicodeDecodeError:
            return CONFLICT
        return REMOVE if disk == target.hash else CONFLICT

    # -- application ------------------------------------------------
    def apply(
        self, desired: list[WriteSpec], *, overwrite_conflicts: bool = False,
        abort_on_conflict: bool = False,
    ) -> Report:
        baseline = self.manifest.by_key()
        report = self.plan(desired)
        if abort_on_conflict and report.conflicts:
            return report
        writable = set(_WRITABLE) | ({CONFLICT} if overwrite_conflicts else set())
        desired_keys = {s.key() for s in desired}
        to_write = [
            item for item in report.items
            if item.spec.key() in desired_keys and item.status in writable
        ]

        self._write_files(to_write)
        for item in report.items:
            if item.status != REMOVE:
                continue
            target = baseline[item.spec.key()]
            if self._retired_skill_status(target) != REMOVE:
                raise PathEscapeError(f"Retired skill changed during update: {target.path}")
            self._abs(target.path).unlink()
            report.removed_paths.append(target.path)

        # New manifest: own every desired target now at its intended
        # state; keep the prior entry for a skipped conflict we owned.
        applied_keys = {i.spec.key() for i in to_write}
        new_targets: list[Target] = []
        for item in report.items:
            key = item.spec.key()
            if item.status == UNCHANGED or key in applied_keys:
                new_targets.append(item.spec.target())
            elif item.status != REMOVE and key in baseline:
                new_targets.append(baseline[key])
        new_manifest = Manifest(
            source_version=self.source_version,
            targets=sorted(new_targets, key=lambda t: t.key()),
        )
        if new_manifest != self.manifest or not self.manifest_path.exists():
            write_atomic(self.manifest_path, new_manifest.to_json())  # commit last
        self.manifest = new_manifest

        report.written_paths = sorted({i.spec.path for i in to_write})
        return report

    def _write_files(self, items: list[PlanItem]) -> None:
        """Group writable targets by path and write each file once."""
        by_path: dict[str, list[PlanItem]] = {}
        for item in items:
            by_path.setdefault(item.spec.path, []).append(item)

        for rel, group in by_path.items():
            p = self._abs(rel)  # already validated during classify
            owned = [g for g in group if g.spec.kind == "owned"]
            if owned:
                write_atomic(p, owned[0].spec.payload)
                continue
            text = p.read_text("utf-8") if p.exists() else ""
            for g in sorted(group, key=lambda g: g.spec.block_id or ""):
                text = blocks.upsert(text, g.spec.block_id, g.spec.payload)
            write_atomic(p, text)
