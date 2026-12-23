"""Unit tests for the BSON command helpers (no database needed)."""

import pytest

from documentdb_tests.framework.bson_helpers import (
    BSON_UNDEFINED,
    body_command,
    build_raw_bson_undefined_doc,
)


@pytest.mark.unit
def test_body_command_keeps_batch_field():
    """body_command refuses pop() so the driver leaves the batch in the command."""
    command = body_command([("insert", "coll"), ("documents", [{"_id": 1}])])
    with pytest.raises(KeyError):
        command.pop("documents")
    assert list(command.items()) == [("insert", "coll"), ("documents", [{"_id": 1}])]


@pytest.mark.unit
def test_build_raw_bson_undefined_doc_writes_undefined_elements():
    """build_raw_bson_undefined_doc writes element type 0x06 for a field and for an array item."""
    doc = build_raw_bson_undefined_doc(
        [("a", BSON_UNDEFINED), ("b", [1, BSON_UNDEFINED]), ("c", 5)]
    )
    raw = doc.raw
    assert raw[4:7] == b"\x06a\x00"
    assert b"\x041b" not in raw and b"\x06" + b"1\x00" in raw
    assert doc["c"] == 5
