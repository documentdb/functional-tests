"""Tests for partial filter expressions whose comparison values are dates,
timestamps, ObjectIds, doubles and regular expressions.

Each case creates the partial index and reads it back with listIndexes, which
returns the filter with every value kept at its own BSON type.
"""

from datetime import datetime, timezone

import pytest
from bson import ObjectId, Regex, Timestamp

from documentdb_tests.compatibility.tests.core.indexes.commands.utils.index_test_case import (
    IndexTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.property_checks import Eq

pytestmark = pytest.mark.index

FILTER_DATE = datetime(2021, 6, 15, 8, 30, tzinfo=timezone.utc)
FILTER_OBJECTID = ObjectId("65a1b2c3d4e5f60718293a4b")

# Property [Comparison Value Types]: a range comparison on a date or a
# timestamp value is accepted and listed back with the same value.
PARTIAL_COMPARISON_VALUE_TESTS: list[IndexTestCase] = [
    IndexTestCase(
        id="gt_date",
        indexes=(
            {
                "key": {"a": 1},
                "name": "a_partial",
                "partialFilterExpression": {"v": {"$gt": FILTER_DATE}},
            },
        ),
        msg="listIndexes should return the $gt date filter unchanged",
    ),
    IndexTestCase(
        id="gte_timestamp",
        indexes=(
            {
                "key": {"a": 1},
                "name": "a_partial",
                "partialFilterExpression": {"v": {"$gte": Timestamp(5, 1)}},
            },
        ),
        msg="listIndexes should return the $gte timestamp filter unchanged",
    ),
]

# Property [Equality Value Types]: an implicit equality on an ObjectId value
# is accepted and listed back with the same value.
PARTIAL_EQUALITY_VALUE_TESTS: list[IndexTestCase] = [
    IndexTestCase(
        id="eq_objectid",
        indexes=(
            {
                "key": {"a": 1},
                "name": "a_partial",
                "partialFilterExpression": {"v": FILTER_OBJECTID},
            },
        ),
        msg="listIndexes should return the ObjectId equality filter unchanged",
    ),
]

# Property [$in Element Types]: $in lists that hold a double or a regular
# expression are accepted and listed back with each element at its own type.
PARTIAL_IN_ELEMENT_TESTS: list[IndexTestCase] = [
    IndexTestCase(
        id="in_double",
        indexes=(
            {
                "key": {"a": 1},
                "name": "a_partial",
                "partialFilterExpression": {"v": {"$in": [1.5, 2]}},
            },
        ),
        msg="listIndexes should return the $in list with the double and the int unchanged",
    ),
    IndexTestCase(
        id="in_regex",
        indexes=(
            {
                "key": {"a": 1},
                "name": "a_partial",
                "partialFilterExpression": {"v": {"$in": [Regex("^a", "i")]}},
            },
        ),
        msg="listIndexes should return the $in list with the regex and its options unchanged",
    ),
]

PARTIAL_VALUE_TYPE_TESTS = (
    PARTIAL_COMPARISON_VALUE_TESTS + PARTIAL_EQUALITY_VALUE_TESTS + PARTIAL_IN_ELEMENT_TESTS
)


@pytest.mark.parametrize("test", pytest_params(PARTIAL_VALUE_TYPE_TESTS))
def test_partial_filter_value_types(collection, test):
    """Test listIndexes returns a partial filter's values at their own types."""
    execute_command(collection, {"createIndexes": collection.name, "indexes": list(test.indexes)})
    result = execute_command(collection, {"listIndexes": collection.name})
    assertResult(
        result,
        expected={
            "cursor.firstBatch.1.name": Eq(test.indexes[0]["name"]),
            "cursor.firstBatch.1.partialFilterExpression": Eq(
                test.indexes[0]["partialFilterExpression"]
            ),
        },
        raw_res=True,
        msg=test.msg,
    )
