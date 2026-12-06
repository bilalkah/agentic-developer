"""Find the project and select an existing profile from its source tree."""

from __future__ import annotations

import os
import re
from pathlib import Path

_SKIP = {
    "build", "dist", "node_modules", "target", "vendor", "third_party",
    "__pycache__", "upstream-skills",
}
_CPP = {".cc", ".cpp", ".cxx", ".c++", ".hh", ".hpp", ".hxx", ".ixx", ".cppm", ".C", ".H"}
_SCAN_LIMIT = 15_000
_BUILD_FILES = {
    "Makefile", "GNUmakefile", "makefile", "Cargo.toml", "CMakeLists.txt", "meson.build",
}
# A React or Next.js dependency in any package.json outside node_modules.
_WEB_DEPENDENCY = re.compile(rb'"(?:next|react)"\s*:')


def project_root(path: Path) -> Path:
    if not path.is_dir():
        return path
    other_root = None
    for directory in (path, *path.parents):
        if _is_repository(directory):
            return directory
        if other_root is None and (directory / ".agentic/config.toml").is_file():
            other_root = directory
    return other_root or path


def _is_repository(path: Path) -> bool:
    # Linked worktrees and submodules use a gitdir file in place of .git/.
    git = path / ".git"
    try:
        if git.is_file():
            with git.open("rb") as stream:
                if stream.read(8) == b"gitdir: ":
                    return True
        return ((git / "HEAD").is_file() or (path / ".hg/requires").is_file()
                or (path / ".svn/wc.db").is_file())
    except OSError:
        return False


def _read_marker(path: Path) -> bytes:
    if path.is_symlink() or not path.is_file():
        return b""
    try:
        with path.open("rb") as stream:
            return stream.read(64 * 1024).lower()
    except OSError:
        return b""


def detect_profile(project: Path) -> tuple[str, bool]:
    """Return the detected profile and whether PostgreSQL also needs C++."""
    postgres = (
        (project / "src/include/postgres.h").is_file()
        and (project / "src/backend").is_dir()
    )
    cpp = native = extension = web = False
    inspected = 0
    for root, directories, filenames in os.walk(project):
        directory = Path(root)
        directories[:] = sorted(
            name for name in directories
            if not name.startswith(".") and name not in _SKIP
            and not (directory / name).is_symlink()
            and not _is_repository(directory / name)
        )
        inspected += 1
        for name in sorted(filenames):
            suffix = Path(name).suffix
            cpp = cpp or suffix in _CPP
            native = native or suffix in {".c", ".s", ".S"} or name in {"CMakeLists.txt", "meson.build"}
            if name in _BUILD_FILES:
                text = _read_marker(directory / name)
                extension = extension or b"pgxs" in text or (name == "Cargo.toml" and b"pgrx" in text)
                if name in {"CMakeLists.txt", "meson.build"}:
                    cpp = cpp or bool(re.search(rb"\b(?:cxx|cpp)\b|\bcmake_cxx_", text))
            elif name == "package.json" and not web:
                web = bool(_WEB_DEPENDENCY.search(_read_marker(directory / name)))
            elif not extension and suffix == ".control":
                text = _read_marker(directory / name)
                extension = bool(re.search(rb"(?m)^\s*default_version\s*=", text))
            inspected += 1
            if inspected >= _SCAN_LIMIT:
                break
        if (cpp and (postgres or extension)) or inspected >= _SCAN_LIMIT:
            break
    if postgres or extension:
        return "postgresql", cpp
    if cpp:
        return "cpp", False
    if native:
        return "systems", False
    return ("web" if web else "generic"), False
