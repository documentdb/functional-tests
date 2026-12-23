"""Unit tests for the BSON command helpers (no database needed)."""

import pytest

from documentdb_tests.framework.bson_helpers import body_command


@pytest.mark.unit
def test_body_command_keeps_batch_field():
    """body_command refuses pop() so the driver leaves the batch in the command."""
    command = body_command([("insert", "coll"), ("documents", [{"_id": 1}])])
    with pytest.raises(KeyError):
        command.pop("documents")
    assert list(command.items()) == [("insert", "coll"), ("documents", [{"_id": 1}])]
