"""Tests for $eq with a Timestamp(0, 0) value nested in a document."""

import pytest
from bson import Timestamp

from documentdb_tests.compatibility.tests.core.operator.query.utils.query_test_case import (
    QueryTestCase,
)
from documentdb_tests.framework.assertions import assertSuccess
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

# A nested Timestamp(0, 0) is stored as given (only a top-level zero timestamp is
# replaced on insert).
DOCS = [
    {"_id": 1, "a": {"t": Timestamp(0, 0)}},
    {"_id": 2, "a": {"t": Timestamp(1, 1)}},
]

# Property [Zero Timestamp Value]: a Timestamp(0, 0) query value is compared as given and
# matches only the stored zero timestamp, through a dotted path or inside an embedded
# document.
EQ_TIMESTAMP_ZERO_TESTS: list[QueryTestCase] = [
    QueryTestCase(
        id="zero_timestamp_dotted_path",
        filter={"a.t": Timestamp(0, 0)},
        doc=DOCS,
        expected=[{"_id": 1}],
        msg="Timestamp(0, 0) on a dotted path should match only the zero timestamp",
    ),
    QueryTestCase(
        id="zero_timestamp_embedded_document",
        filter={"a": {"t": Timestamp(0, 0)}},
        doc=DOCS,
        expected=[{"_id": 1}],
        msg="Timestamp(0, 0) inside an embedded document should match only the zero timestamp",
    ),
]


@pytest.mark.parametrize("test", pytest_params(EQ_TIMESTAMP_ZERO_TESTS))
def test_eq_timestamp_zero(collection, test):
    """Verifies $eq keeps a nested Timestamp(0, 0) query value as given."""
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
