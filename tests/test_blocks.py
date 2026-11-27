"""Tests for the managed-block engine (agentic.blocks)."""

from __future__ import annotations

from agentic import blocks


def test_render_and_parse_roundtrip():
    doc = blocks.render_block("core", "hello\nworld")
    found = blocks.parse(doc)
    assert len(found) == 1
    b = found[0]
    assert b.id == "core"
    assert b.body == "hello\nworld"
    assert not b.tampered


def test_hash_detects_manual_edit_inside_block():
    doc = blocks.render_block("core", "original")
    tampered = doc.replace("original", "hand-edited")
    b = blocks.find(tampered, "core")
    assert b is not None
    assert b.tampered  # declared hash no longer matches body


def test_upsert_preserves_content_outside_block():
    text = "# My AGENTS.md\n\nHand-written intro.\n"
    out = blocks.upsert(text, "core", "generated rules")
    assert out.startswith("# My AGENTS.md\n\nHand-written intro.\n")
    assert "generated rules" in out
    assert blocks.find(out, "core") is not None


def test_upsert_replaces_existing_block_only():
    text = "intro\n" + blocks.render_block("core", "v1") + "\noutro\n"
    out = blocks.upsert(text, "core", "v2")
    assert "intro" in out and "outro" in out
    assert blocks.find(out, "core").body == "v2"
    assert out.count("agentic:begin core") == 1


def test_multiple_blocks_independent():
    text = blocks.upsert("", "a", "aa")
    text = blocks.upsert(text, "b", "bb")
    parsed = {b.id: b.body for b in blocks.parse(text)}
    assert parsed == {"a": "aa", "b": "bb"}


def test_idempotent_upsert_same_body_is_stable():
    first = blocks.upsert("head\n", "core", "same")
    second = blocks.upsert(first, "core", "same")
    assert first == second


def test_invalid_block_id_rejected():
    import pytest

    with pytest.raises(ValueError):
        blocks.render_block("bad id!", "x")
