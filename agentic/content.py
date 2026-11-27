"""Canonical content loading (ARCHITECTURE AD-2, AD-3).

The single source of truth is markdown under ``standards/``, ``skills/``
and ``profiles/``. This module loads and validates it with the stdlib
only — a tiny frontmatter parser for the ``name``/``description`` subset
both providers require, and ``tomllib`` for profile selection.
"""

from __future__ import annotations

import re
import tomllib
from dataclasses import dataclass
from pathlib import Path


class ContentError(Exception):
    """Raised when canonical content is missing or malformed."""


def _content_id(name: str) -> str:
    if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9_-]+", name):
        raise ContentError(f"invalid content name: {name!r}")
    return name


def _dedup(items: tuple[str, ...]) -> tuple[str, ...]:
    """Drop duplicates while preserving first-seen order."""
    seen: set[str] = set()
    out: list[str] = []
    for item in items:
        if item not in seen:
            seen.add(item)
            out.append(item)
    return tuple(out)


def parse_frontmatter(text: str) -> tuple[dict[str, str], str]:
    """Split ``---`` YAML-subset frontmatter from the markdown body.

    Only ``key: value`` scalar lines are supported (all we need). Returns
    ``({}, text)`` when there is no frontmatter.
    """
    if not text.startswith("---\n"):
        return {}, text
    end = text.find("\n---", 4)
    if end == -1:
        return {}, text
    header = text[4:end]
    rest = text[end + 4 :]
    if rest.startswith("\n"):
        rest = rest[1:]
    meta: dict[str, str] = {}
    for line in header.splitlines():
        line = line.rstrip()
        if not line or line.lstrip().startswith("#") or line.startswith(" "):
            continue  # skip blanks, comments, nested keys (unused in M1)
        if ":" not in line:
            continue
        key, _, value = line.partition(":")
        meta[key.strip()] = value.strip()
    return meta, rest


@dataclass(frozen=True)
class Standard:
    id: str
    body: str


@dataclass(frozen=True)
class Skill:
    name: str
    description: str
    raw: str  # full SKILL.md text, copied verbatim to each provider
    source_dir: Path
    # Every file under the skill directory (SKILL.md plus any references/
    # scripts/assets), as (relative posix path, text). Deployed verbatim
    # so a skill's resources travel with it.
    files: tuple[tuple[str, str], ...] = ()


@dataclass(frozen=True)
class Profile:
    name: str
    description: str
    standards: tuple[str, ...]
    skills: tuple[str, ...]


class ContentRepository:
    def __init__(self, source_root: Path):
        self.root = Path(source_root)
        self.standards_dir = self.root / "standards"
        self.skills_dir = self.root / "skills"
        self.profiles_dir = self.root / "profiles"

    # -- standards ---------------------------------------------------
    def load_standard(self, standard_id: str) -> Standard:
        path = self.standards_dir / f"{_content_id(standard_id)}.md"
        if not path.exists():
            raise ContentError(f"standard not found: {standard_id} ({path})")
        _, body = parse_frontmatter(path.read_text("utf-8"))
        return Standard(id=standard_id, body=body.strip())

    # -- skills ------------------------------------------------------
    def load_skill(self, name: str) -> Skill:
        name = _content_id(name)
        path = self.root / "upstream-skills" / name / "SKILL.md"
        if not path.is_file():
            path = self.skills_dir / name / "SKILL.md"
        if not path.exists():
            raise ContentError(f"skill not found: {name} ({path})")
        raw = path.read_text("utf-8")
        meta, _ = parse_frontmatter(raw)
        if meta.get("name") != name:
            raise ContentError(
                f"skill {name}: frontmatter name={meta.get('name')!r} "
                f"must match directory name"
            )
        if not meta.get("description"):
            raise ContentError(f"skill {name}: missing 'description'")
        files = self._read_skill_files(path.parent, name)
        return Skill(
            name=name,
            description=meta["description"],
            raw=raw,
            source_dir=path.parent,
            files=files,
        )

    @staticmethod
    def _read_skill_files(skill_dir: Path, name: str) -> tuple[tuple[str, str], ...]:
        """Read every file under a skill directory, sorted, as text."""
        out: list[tuple[str, str]] = []
        for f in sorted(skill_dir.rglob("*")):
            relative = f.relative_to(skill_dir)
            # A regular pip install may compile bundled Python helpers.
            if "__pycache__" in relative.parts or f.suffix in {".pyc", ".pyo"} or not f.is_file():
                continue
            rel = relative.as_posix()
            try:
                out.append((rel, f.read_text("utf-8")))
            except UnicodeDecodeError as exc:
                raise ContentError(
                    f"skill {name}: non-text file {rel} is not supported"
                ) from exc
        return tuple(out)

    # -- profiles ----------------------------------------------------
    def load_profile(self, name: str, _seen: tuple[str, ...] = ()) -> Profile:
        path = self.profiles_dir / _content_id(name) / "profile.toml"
        if not path.exists():
            raise ContentError(f"profile not found: {name} ({path})")
        if name in _seen:
            raise ContentError(f"profile extends cycle: {' -> '.join((*_seen, name))}")
        data = tomllib.loads(path.read_text("utf-8"))

        base_standards: tuple[str, ...] = ()
        base_skills: tuple[str, ...] = ()
        parent = data.get("extends")
        if parent:
            base = self.load_profile(parent, (*_seen, name))
            base_standards, base_skills = base.standards, base.skills

        return Profile(
            name=data.get("name", name),
            description=data.get("description", ""),
            standards=_dedup(base_standards + tuple(data.get("standards", []))),
            skills=_dedup(base_skills + tuple(data.get("skills", []))),
        )

    # -- composition -------------------------------------------------
    def assemble_standards(self, profile: Profile) -> str:
        """Concatenate the profile's standards into the AGENTS core body."""
        bodies = [self.load_standard(sid).body for sid in profile.standards]
        return "\n\n".join(bodies).strip()

    def load_skills(self, profile: Profile) -> list[Skill]:
        return [self.load_skill(n) for n in profile.skills]
