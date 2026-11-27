"""Project manifest and update journal (ARCHITECTURE AD-4, AD-12).

The **manifest** (`.agentic/manifest.json`) is the authoritative record
of what the toolkit owns in a project: fully-owned files and managed
blocks inside shared files, each with the content hash last written.

The **journal** (`.agentic/journal.json`) exists only *during* an
update. It records the intended end-state (and the state before the
update) so that, after an interruption, recovery can classify every
target as ``done`` / ``pending`` / ``manually-modified`` instead of
guessing — which is how we distinguish a partial toolkit update from a
hand edit (REQUIREMENTS FR-S3/S7).
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path

MANIFEST_NAME = "manifest.json"
SCHEMA_VERSION = 1


@dataclass(frozen=True)
class Target:
    """A single toolkit-managed artefact.

    ``kind`` is ``"owned"`` (the whole file) or ``"block"`` (a managed
    region inside a shared file identified by ``block_id``). ``hash`` is
    the content hash the toolkit wrote (file content for owned targets,
    block body for block targets).
    """

    path: str
    kind: str
    hash: str
    block_id: str | None = None

    def key(self) -> str:
        return self.path if self.kind == "owned" else f"{self.path}::{self.block_id}"


@dataclass
class Manifest:
    source_version: str = "0.0.0"
    schema_version: int = SCHEMA_VERSION
    targets: list[Target] = field(default_factory=list)

    # -- persistence -------------------------------------------------
    @classmethod
    def load(cls, path: Path) -> "Manifest":
        if not path.exists():
            return cls()
        data = json.loads(path.read_text(encoding="utf-8"))
        return cls(
            source_version=data.get("source_version", "0.0.0"),
            schema_version=data.get("schema_version", SCHEMA_VERSION),
            targets=[Target(**t) for t in data.get("targets", [])],
        )

    def to_json(self) -> str:
        payload = {
            "schema_version": self.schema_version,
            "source_version": self.source_version,
            "targets": [asdict(t) for t in self.targets],
        }
        return json.dumps(payload, indent=2, sort_keys=True) + "\n"

    # -- lookup ------------------------------------------------------
    def by_key(self) -> dict[str, Target]:
        return {t.key(): t for t in self.targets}
