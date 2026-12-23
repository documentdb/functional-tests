"""Tests for range operators with an array operand on an indexed field.

Documents are inserted first and the index is built over them.
"""

from dataclasses import dataclass
from typing import Optional

import pytest
from bson import MaxKey, MinKey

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


def _ids(*values):
    return [{"_id": v} for v in values]


def _find_ids(collection, flt, hint="idx"):
    return execute_command(
        collection,
        {
            "find": collection.name,
            "filter": flt,
            "hint": hint,
            "sort": {"_id": 1},
            "projection": {"_id": 1},
        },
    )


_DOCS = [
    {"_id": 1, "a": [1, 2]},
    {"_id": 2, "a": [0]},
    {"_id": 3, "a": 3},
    {"_id": 4, "a": [[1, 2], 3]},
    {"_id": 5, "a": [1]},
    {"_id": 6, "a": []},
]

# Property [Query]: a range or membership operator with an array operand
# returns the documents the array comparison order selects.
ARRAY_OPERAND_TESTS: list[IndexDocsTestCase] = [
    IndexDocsTestCase(
        id="lt_array_operand",
        indexes=({"key": {"a": 1}, "name": "idx"},),
        docs=_DOCS,
        input=(({"a": {"$lt": [1, 2]}}, [2, 5, 6]),),
        msg="$lt with an array operand should compare arrays as a whole and element-wise",
    ),
    IndexDocsTestCase(
        id="lte_array_operand",
        indexes=({"key": {"a": 1}, "name": "idx"},),
        docs=_DOCS,
        input=(({"a": {"$lte": [1, 2]}}, [1, 2, 4, 5, 6]),),
        msg="$lte with an array operand should include the equal array",
    ),
    IndexDocsTestCase(
        id="lte_empty_array_operand",
        indexes=({"key": {"a": 1}, "name": "idx"},),
        docs=_DOCS,
        input=(({"a": {"$lte": []}}, [6]),),
        msg="$lte with an empty array should match only the empty array",
    ),
    IndexDocsTestCase(
        id="lt_nested_array_operand",
        indexes=({"key": {"a": 1}, "name": "idx"},),
        docs=_DOCS,
        input=(({"a": {"$lt": [[1, 2]]}}, [1, 2, 4, 5, 6]),),
        msg="$lt with a nested array operand should match smaller arrays and elements",
    ),
    IndexDocsTestCase(
        id="gt_array_operand",
        indexes=({"key": {"a": 1}, "name": "idx"},),
        docs=_DOCS,
        input=(({"a": {"$gt": [1, 2]}}, [4]),),
        msg="$gt with an array operand should match only the greater array",
    ),
    IndexDocsTestCase(
        id="gte_array_operand",
        indexes=({"key": {"a": 1}, "name": "idx"},),
        docs=_DOCS,
        input=(({"a": {"$gte": [1, 2]}}, [1, 4]),),
        msg="$gte with an array operand should include the equal array",
    ),
    IndexDocsTestCase(
        id="in_list_with_array_member",
        indexes=({"key": {"a": 1}, "name": "idx"},),
        docs=_DOCS,
        input=(({"a": {"$in": [[1, 2], 3]}}, [1, 3, 4]),),
        msg="$in with an array member should match the array and the scalar",
    ),
    IndexDocsTestCase(
        id="nin_array_operand",
        indexes=({"key": {"a": 1}, "name": "idx"},),
        docs=_DOCS,
        input=(({"a": {"$nin": [[1, 2], 3]}}, [2, 5, 6]),),
        msg="$nin with an array member should exclude matching documents",
    ),
    IndexDocsTestCase(
        id="lt_operand_holding_top_sentinel",
        indexes=({"key": {"a": 1}, "name": "idx"},),
        docs=_DOCS,
        input=(({"a": {"$lt": [MaxKey()]}}, [1, 2, 4, 5, 6]),),
        msg="$lt with an array holding MaxKey should match every array",
    ),
    IndexDocsTestCase(
        id="gt_operand_holding_bottom_sentinel",
        indexes=({"key": {"a": 1}, "name": "idx"},),
        docs=_DOCS,
        input=(({"a": {"$gt": [MinKey()]}}, [1, 2, 4, 5]),),
        msg="$gt with an array holding MinKey should match non-empty arrays",
    ),
]


@pytest.mark.parametrize("test", pytest_params(ARRAY_OPERAND_TESTS))
def test_multikey_array_operand_range(collection, test):
    """Test range operators with an array operand over a hinted multikey index."""
    collection.insert_many(list(test.docs))
    execute_command(collection, {"createIndexes": collection.name, "indexes": list(test.indexes)})
    for flt, ids in test.input:
        result = _find_ids(collection, flt)
        assertSuccess(result, _ids(*ids), msg=f"{test.msg}: filter {flt}")
