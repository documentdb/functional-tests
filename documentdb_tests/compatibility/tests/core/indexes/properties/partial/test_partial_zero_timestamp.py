"""Tests for partial indexes whose filter holds a Timestamp(0, 0) value."""

import pytest
from bson import Timestamp

from documentdb_tests.compatibility.tests.core.indexes.commands.utils.index_test_case import (
    IndexQueryTestCase,
)
from documentdb_tests.framework.assertions import assertSuccess
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

pytestmark = pytest.mark.index

# Property [Zero Timestamp In Partial Filter]: a partial index whose filter holds a
# Timestamp(0, 0) is created, and the value is kept as given: listIndexes shows it
# unchanged, and a query for the same nested zero timestamp can use the index.
PARTIAL_ZERO_TIMESTAMP_LIST_TESTS: list[IndexQueryTestCase] = [
    IndexQueryTestCase(
        id="partial_filter_zero_timestamp_equality",
        indexes=(
            {
                "key": {"x": 1},
                "name": "x_1",
                "partialFilterExpression": {"x": {"$eq": Timestamp(0, 0)}},
            },
        ),
        expected=[
            {"v": 2, "key": {"_id": 1}, "name": "_id_"},
            {
                "v": 2,
                "key": {"x": 1},
                "name": "x_1",
                "partialFilterExpression": {"x": {"$eq": Timestamp(0, 0)}},
            },
        ],
        msg="A partial filter with $eq Timestamp(0, 0) should be listed unchanged",
    ),
]

PARTIAL_ZERO_TIMESTAMP_QUERY_TESTS: list[IndexQueryTestCase] = [
    IndexQueryTestCase(
        id="partial_filter_zero_timestamp_nested_document",
        doc=(
            {"_id": 1, "x": {"y": Timestamp(0, 0)}},
            {"_id": 2, "x": {"y": Timestamp(1, 1)}},
        ),
        indexes=(
            {
                "key": {"x": 1},
                "name": "x_1",
                "partialFilterExpression": {"x": {"$eq": {"y": Timestamp(0, 0)}}},
            },
        ),
        filter={"x": {"y": Timestamp(0, 0)}},
        hint={"x": 1},
        sort={"_id": 1},
        expected=[{"_id": 1, "x": {"y": Timestamp(0, 0)}}],
        msg="A query for the nested zero timestamp should use the partial index and match it",
    ),
]


@pytest.mark.parametrize("test", pytest_params(PARTIAL_ZERO_TIMESTAMP_LIST_TESTS))
def test_partial_zero_timestamp_listed(collection, test):
    """Test that listIndexes shows a zero-timestamp partial filter as created."""
    created = execute_command(
        collection, {"createIndexes": collection.name, "indexes": list(test.indexes)}
    )
    # A rejected createIndexes is the result under test; otherwise the listing is.
    result = (
        created
        if isinstance(created, Exception)
        else execute_command(collection, {"listIndexes": collection.name})
    )
    assertSuccess(result, test.expected, msg=test.msg)


@pytest.mark.parametrize("test", pytest_params(PARTIAL_ZERO_TIMESTAMP_QUERY_TESTS))
def test_partial_zero_timestamp_query(collection, test):
    """Test a hinted query on a partial index with a nested zero-timestamp filter."""
    collection.insert_many(list(test.doc))
    created = execute_command(
        collection, {"createIndexes": collection.name, "indexes": list(test.indexes)}
    )
    # A rejected createIndexes is the result under test; otherwise the hinted query is.
    result = (
        created
        if isinstance(created, Exception)
        else execute_command(
            collection,
            {"find": collection.name, "filter": test.filter, "hint": test.hint, "sort": test.sort},
        )
    )
    assertSuccess(result, test.expected, msg=test.msg)
