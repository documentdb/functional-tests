"""Tests for single-field index queries over documents the index was built on.

Documents are inserted first and the index is built over them. Each query is
hinted to the index.
"""

from dataclasses import dataclass
from typing import Optional

import pytest
from bson import MaxKey

from documentdb_tests.compatibility.tests.core.indexes.commands.utils.index_test_case import (
    IndexTestCase,
)
from documentdb_tests.framework.assertions import assertSuccess
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

pytestmark = pytest.mark.index


@dataclass(frozen=True)
class IndexDocsTestCase(IndexTestCase):
    """Index test case that stores `docs` before the index is built."""

    docs: Optional[list] = None


_NO_SORT = {"_id": 1}

# Property [Query]: a hinted query over a built single-field index returns the
# documents in range, in the requested order.
SINGLE_BUILD_QUERY_TESTS: list[IndexDocsTestCase] = [
    IndexDocsTestCase(
        id="range_over_mixed_scalar_types",
        indexes=({"key": {"n": 1}, "name": "idx"},),
        docs=[{"_id": 1, "n": 1}, {"_id": 2, "n": 2}, {"_id": 3, "n": 3}, {"_id": 4, "n": "z"}],
        input=(
            ({"n": {"$lt": 2}}, _NO_SORT, [1]),
            ({"n": {"$gt": 2}}, _NO_SORT, [3]),
        ),
        msg="A numeric range should exclude the string value",
    ),
    IndexDocsTestCase(
        id="text_range_over_docs_missing_field",
        indexes=({"key": {"w": 1}, "name": "idx"},),
        docs=(
            {"_id": 1, "w": "a"},
            *({"_id": 10 + i} for i in range(10)),
            {"_id": 2, "w": "b"},
        ),
        input=(
            ({"w": {"$gte": "a"}}, _NO_SORT, [1, 2]),
            ({"w": {"$gte": "a", "$lt": MaxKey()}}, {"w": -1}, [2, 1]),
        ),
        msg="A string range should skip documents missing the field",
    ),
    IndexDocsTestCase(
        id="sort_on_subdocument_values_with_index",
        indexes=({"key": {"z": 1}, "name": "idx"},),
        docs=[
            {"_id": 0, "z": {"a": 17}},
            {"_id": 1, "z": {"a": 17}},
            {"_id": 2, "z": {"a": 18}},
            {"_id": 3, "z": {"k": "q", "L": [1, 2]}},
        ],
        input=(
            ({}, {"z": 1, "_id": 1}, [0, 1, 2, 3]),
            ({}, {"z": -1, "_id": 1}, [3, 2, 0, 1]),
        ),
        msg="Sorting on subdocument values should follow field-by-field comparison",
    ),
]


@pytest.mark.parametrize("test", pytest_params(SINGLE_BUILD_QUERY_TESTS))
def test_single_index_build_queries(collection, test):
    """Test hinted queries over a single-field index built on stored documents."""
    collection.insert_many(list(test.docs))
    execute_command(collection, {"createIndexes": collection.name, "indexes": list(test.indexes)})
    for flt, sort, ids in test.input:
        result = execute_command(
            collection,
            {
                "find": collection.name,
                "filter": flt,
                "hint": "idx",
                "sort": sort,
                "projection": {"_id": 1},
            },
        )
        assertSuccess(result, [{"_id": v} for v in ids], msg=f"{test.msg}: filter {flt}")
