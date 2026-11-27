"""Managed-block engine (ARCHITECTURE AD-4).

A *shared* file (e.g. AGENTS.md) may mix hand-written content with
toolkit-owned regions. The toolkit only ever rewrites the regions it
marks; everything outside is preserved exactly.

Marker format::

    <!-- agentic:begin <id> sha256=<12hex> -->
    <body>
    <!-- agentic:end <id> -->

The 12-hex digest is ``sha256(body)`` truncated. On update we recompute
the digest of the on-disk body: if it differs from the declared digest,
the body was edited by hand and must not be silently overwritten
(FR-S3).
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass

_HASH_LEN = 12

# An id is a dotted/kebab token; keep it simple and strict.
_ID = r"[A-Za-z0-9._-]+"
_BEGIN = r"<!-- agentic:begin (?P<id>%s) sha256=(?P<hash>[0-9a-f]{%d}) -->" % (
    _ID,
    _HASH_LEN,
)
_END_TMPL = "<!-- agentic:end {id} -->"

# One compiled pattern that captures a full block and its body.
_BLOCK_RE = re.compile(
    _BEGIN + r"\n(?P<body>.*?)\n<!-- agentic:end (?P=id) -->",
    re.DOTALL,
)


def content_hash(body: str) -> str:
    """Return the 12-hex truncated sha256 of ``body``."""
    return hashlib.sha256(body.encode("utf-8")).hexdigest()[:_HASH_LEN]


@dataclass(frozen=True)
class Block:
    """A managed block found in a document."""

    id: str
    body: str
    declared_hash: str
    start: int  # char offset of the begin marker
    end: int  # char offset just past the end marker

    @property
    def tampered(self) -> bool:
        """True if the on-disk body no longer matches its declared hash."""
        return content_hash(self.body) != self.declared_hash


def render_block(block_id: str, body: str) -> str:
    """Render a managed block with a freshly computed digest."""
    if not re.fullmatch(_ID, block_id):
        raise ValueError(f"invalid block id: {block_id!r}")
    return (
        f"<!-- agentic:begin {block_id} sha256={content_hash(body)} -->\n"
        f"{body}\n"
        f"<!-- agentic:end {block_id} -->"
    )


def parse(text: str) -> list[Block]:
    """Return all managed blocks in document order."""
    blocks: list[Block] = []
    for m in _BLOCK_RE.finditer(text):
        blocks.append(
            Block(
                id=m.group("id"),
                body=m.group("body"),
                declared_hash=m.group("hash"),
                start=m.start(),
                end=m.end(),
            )
        )
    return blocks


def find(text: str, block_id: str) -> Block | None:
    """Return the block with ``block_id`` or ``None``."""
    for b in parse(text):
        if b.id == block_id:
            return b
    return None


def upsert(text: str, block_id: str, body: str) -> str:
    """Insert or replace a managed block, preserving all other content.

    If the block exists its region is replaced; otherwise the block is
    appended (separated by a blank line when the document is non-empty).
    """
    existing = find(text, block_id)
    rendered = render_block(block_id, body)
    if existing is not None:
        return text[: existing.start] + rendered + text[existing.end :]
    if text and not text.endswith("\n"):
        text += "\n"
    sep = "\n" if text else ""
    return f"{text}{sep}{rendered}\n"
