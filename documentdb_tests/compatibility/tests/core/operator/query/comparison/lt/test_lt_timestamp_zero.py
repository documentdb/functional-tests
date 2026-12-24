"""Tests for $lt with a Timestamp(0, 0) operand on a nested field."""

import pytest
from bson import Timestamp

from documentdb_tests.compatibility.tests.core.operator.query.utils.query_test_case import (
    QueryTestCase,
)
from documentdb_tests.framework.assertions import assertSuccess
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

DOCS = [
    {"_id": 1, "a": {"t": Timestamp(0, 0)}},
    {"_id": 2, "a": {"t": Timestamp(1, 1)}},
]

# Property [Zero Timestamp Value]: a Timestamp(0, 0) operand is compared as given, and no
# timestamp is smaller than it, so $lt matches nothing.
LT_TIMESTAMP_ZERO_TESTS: list[QueryTestCase] = [
    QueryTestCase(
        id="lt_zero_timestamp",
        filter={"a.t": {"$lt": Timestamp(0, 0)}},
        doc=DOCS,
        expected=[],
        msg="$lt Timestamp(0, 0) should match no document",
    ),
]


@pytest.mark.parametrize("test", pytest_params(LT_TIMESTAMP_ZERO_TESTS))
def test_lt_timestamp_zero(collection, test):
    """Verifies $lt keeps a Timestamp(0, 0) operand as given."""
    collection.insert_many(test.doc)
    result = execute_command(
        collection,
        {
            "find": collection.name,
            "filter": test.filter,
            "projection": {"_id": 1},
            "sort": {"_id": 1},
        },
    )
    assertSuccess(result, test.expected, msg=test.msg)
