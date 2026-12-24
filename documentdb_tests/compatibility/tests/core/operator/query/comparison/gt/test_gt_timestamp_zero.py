"""Tests for $gt with a Timestamp(0, 0) operand on a nested field."""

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

# Property [Zero Timestamp Value]: a Timestamp(0, 0) operand is compared as given, so
# $gt matches every larger timestamp and not the zero timestamp itself.
GT_TIMESTAMP_ZERO_TESTS: list[QueryTestCase] = [
    QueryTestCase(
        id="gt_zero_timestamp",
        filter={"a.t": {"$gt": Timestamp(0, 0)}},
        doc=DOCS,
        expected=[{"_id": 2}],
        msg="$gt Timestamp(0, 0) should match only the larger timestamp",
    ),
]


@pytest.mark.parametrize("test", pytest_params(GT_TIMESTAMP_ZERO_TESTS))
def test_gt_timestamp_zero(collection, test):
    """Verifies $gt keeps a Timestamp(0, 0) operand as given."""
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
