"""Tests for $addFields with a new field name that holds a backspace character."""

import pytest

from documentdb_tests.framework.assertions import assertSuccess
from documentdb_tests.framework.executor import execute_command


# Property [Backspace In Field Names]: a new field whose name holds a
# backspace character is added under that name unchanged.
@pytest.mark.aggregate
def test_addFields_new_field_name_with_backspace(collection):
    """Test $addFields adds a field whose name holds a backspace character."""
    collection.insert_one({"_id": 1, "x": 5})
    result = execute_command(
        collection,
        {
            "aggregate": collection.name,
            "pipeline": [{"$addFields": {"n\bm": "$x"}}],
            "cursor": {},
        },
    )
    assertSuccess(
        result,
        [{"_id": 1, "x": 5, "n\bm": 5}],
        msg="$addFields should add a field whose name holds a backspace unchanged",
    )
