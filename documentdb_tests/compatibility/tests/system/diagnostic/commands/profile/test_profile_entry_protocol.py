"""Tests for the wire protocol recorded in a profile entry.

Validates that a find sent as a regular command is recorded in system.profile
with the protocol it arrived on.
"""

from __future__ import annotations

import pytest

from documentdb_tests.framework.assertions import assertProperties
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.property_checks import Eq

pytestmark = [pytest.mark.no_parallel]


# Property [Profile Entry Protocol]: a profiled find sent as a command message is recorded with
# protocol "op_msg".
def test_profile_find_entry_records_op_msg_protocol(collection):
    """Test a profiled find is recorded with the op_msg protocol."""
    comment = f"profile_protocol_{collection.name}"
    collection.insert_one({"_id": 1})
    execute_command(collection, {"profile": 2})
    try:
        execute_command(collection, {"find": collection.name, "filter": {}, "comment": comment})
        entry = collection.database["system.profile"].find_one({"command.comment": comment})
    finally:
        execute_command(collection, {"profile": 0})
    assertProperties(
        entry or {},
        {"protocol": Eq("op_msg")},
        msg="A find sent as a command message should be profiled with protocol op_msg",
        raw_res=True,
    )
