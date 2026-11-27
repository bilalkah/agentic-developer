"""Resolve canonical content and support the optional maintenance install."""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import tempfile
from pathlib import Path

from . import __version__

CONTENT_DIRS = ("standards", "skills", "profiles", "adapters")
UPSTREAM_APPROVAL = "upstream-skills/approved.json"
_IGNORED = shutil.ignore_patterns("__pycache__", "*.pyc", "*.pyo")


class SourceError(Exception):
    """Canonical content is missing or differs from its approved snapshot."""


def dev_source_root() -> Path:
    """The checkout root or the content bundled in a regular install."""
    package = Path(__file__).resolve().parent
    bundled = package / "_canonical"
    return bundled if _has_content(bundled) else package.parent


def install_dir() -> Path:
    base = os.environ.get("XDG_DATA_HOME") or str(Path.home() / ".local" / "share")
    return Path(base).expanduser() / "agentic-developer"


def _has_content(root: Path) -> bool:
    return all((root / name).is_dir() for name in ("standards", "skills", "profiles"))


def resolve_source_root() -> Path:
    override = os.environ.get("AGENTIC_SOURCE_ROOT")
    if override:
        return Path(override).expanduser()
    central = install_dir()
    if _has_content(central):
        return central
    return dev_source_root()


def source_version(root: Path) -> str:
    version = root / "VERSION"
    return version.read_text("utf-8").strip() if version.is_file() else __version__


# Dirs that feed rendering; a change in any of them is a content change.
_FINGERPRINT_DIRS = ("standards", "skills", "profiles", "upstream-skills")


def content_fingerprint(root: Path) -> str:
    """A short content hash of the canonical source.

    Based on file contents (not mtimes) so it only changes when the
    standards/skills/profiles actually change — this lets `agentic sync`
    skip work when nothing moved.
    """
    digest = hashlib.sha256()
    for name in _FINGERPRINT_DIRS:
        base = root / name
        if not base.is_dir():
            continue
        for path in sorted(base.rglob("*")):
            relative = path.relative_to(root)
            if "__pycache__" in relative.parts or path.suffix in {".pyc", ".pyo"}:
                continue
            if path.is_file() and not path.is_symlink():
                digest.update(relative.as_posix().encode("utf-8"))
                digest.update(b"\0")
                digest.update(path.read_bytes())
                digest.update(b"\0")
    return digest.hexdigest()[:16]


def _validate_snapshot(root: Path) -> None:
    if not _has_content(root):
        raise SourceError(f"no canonical content under {root}")
    snapshot = root / "upstream-skills"
    if snapshot.is_symlink():
        raise SourceError("upstream skill snapshot is a symlink")
    if not snapshot.exists():
        return
    catalog = root / UPSTREAM_APPROVAL
    try:
        approved = json.loads(catalog.read_text("utf-8"))["files"] if not catalog.is_symlink() else None
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise SourceError("upstream skill snapshot has no valid approval record") from exc
    files = {}
    for path in snapshot.rglob("*"):
        relative = path.relative_to(snapshot)
        if "__pycache__" in relative.parts or path.suffix in {".pyc", ".pyo"}:
            continue
        if path.is_symlink():
            raise SourceError(f"symlink in upstream snapshot: {relative}")
        if path != catalog and path.is_file():
            files[relative.as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    if files != approved:
        raise SourceError("upstream skill files differ from the approved snapshot")


def start_source_root() -> Path:
    """Start from the checkout or bundled content without a central copy."""
    override = os.environ.get("AGENTIC_SOURCE_ROOT")
    root = Path(override).expanduser() if override else dev_source_root()
    _validate_snapshot(root)
    return root


def _sync_upstream(source: Path, dest: Path) -> None:
    """Replace the generated snapshot so retired resources cannot linger."""
    if not source.is_dir():
        return
    with tempfile.TemporaryDirectory(dir=dest.parent, prefix=".upstream-skills-") as temp:
        staging = Path(temp) / "upstream-skills"
        shutil.copytree(source, staging, symlinks=True, ignore=_IGNORED)
        backup = Path(temp) / "previous"
        if dest.exists() or dest.is_symlink():
            os.replace(dest, backup)
        try:
            os.replace(staging, dest)
        except OSError:
            if backup.exists() or backup.is_symlink():
                os.replace(backup, dest)
            raise


def install(source: Path | None = None, dest: Path | None = None) -> Path:
    """Copy canonical content for users of the optional install command."""
    source = source or dev_source_root()
    dest = dest or install_dir()
    _validate_snapshot(source)
    if source.resolve() == dest.resolve():
        return dest
    dest.mkdir(parents=True, exist_ok=True)
    _sync_upstream(source / "upstream-skills", dest / "upstream-skills")
    for name in CONTENT_DIRS:
        if (source / name).is_dir():
            shutil.copytree(source / name, dest / name, dirs_exist_ok=True)
    (dest / "VERSION").write_text(source_version(source) + "\n", encoding="utf-8")
    return dest
