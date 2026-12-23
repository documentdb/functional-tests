"""Tests for repeated values inside one array under a multikey index.

Documents are inserted first and the index is built over them, so repeated
values reach the index build.
"""

from dataclasses import dataclass
from typing import Optional

import pytest

from documentdb_tests.compatibility.tests.core.indexes.commands.utils.index_test_case import (
    IndexTestCase,
)
from documentdb_tests.framework.assertions import assertFailureCode, assertNotError, assertSuccess
from documentdb_tests.framework.error_codes import DUPLICATE_KEY_ERROR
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


_REPEATED_DOCS = [
    {"_id": 1, "a": [1, 1, 2, 2, 1]},
    {"_id": 2, "a": [[1, 2], [1, 2], 1]},
    {"_id": 3, "a": [{"x": 1}, {"x": 1}]},
    {"_id": 4, "a": 1},
]
_A_INDEX = ({"key": {"a": 1}, "name": "idx"},)

# Property [Query]: a value repeated inside one array matches the document once.
REPEATED_VALUE_TESTS: list[IndexDocsTestCase] = [
    IndexDocsTestCase(
        id="repeated_scalar_in_one_array",
        indexes=_A_INDEX,
        docs=_REPEATED_DOCS,
        input=(({"a": 1}, [1, 2, 4]),),
        msg="A scalar repeated in one array should match each document once",
    ),
    IndexDocsTestCase(
        id="repeated_inner_arrays",
        indexes=_A_INDEX,
        docs=_REPEATED_DOCS,
        input=(({"a": [1, 2]}, [2]),),
        msg="An inner array repeated in one array should match its document",
    ),
    IndexDocsTestCase(
        id="repeated_subdocuments",
        indexes=_A_INDEX,
        docs=_REPEATED_DOCS,
        input=(({"a": {"x": 1}}, [3]),),
        msg="A subdocument repeated in one array should match its document",
    ),
    IndexDocsTestCase(
        id="repeated_scalar_compound_second_field",
        indexes=({"key": {"a": 1, "b": 1}, "name": "idx"},),
        docs=[
            {"_id": 1, "a": [1, 1, 2], "b": "x"},
            {"_id": 2, "a": [1, 1], "b": "x"},
            {"_id": 3, "a": [1], "b": "y"},
        ],
        input=(({"a": 1, "b": "x"}, [1, 2]),),
        msg="A repeated value in a compound index should match each document once",
    ),
    IndexDocsTestCase(
        id="repeated_numerically_equal_values",
        indexes=_A_INDEX,
        docs=[
            {"_id": 1, "a": [1.0, 1, 1]},
        ],
        input=(({"a": 1}, [1]),),
        msg="Numerically equal repeated values should match the document once",
    ),
    IndexDocsTestCase(
        id="repeated_strings",
        indexes=_A_INDEX,
        docs=[{"_id": 1, "a": ["y"]}, {"_id": 2, "a": ["x", "x"]}],
        input=(({"a": "x"}, [2]),),
        msg="A repeated string should match its document",
    ),
]


@pytest.mark.parametrize("test", pytest_params(REPEATED_VALUE_TESTS))
def test_multikey_repeated_values(collection, test):
    """Test queries over arrays that repeat values."""
    collection.insert_many(list(test.docs))
    execute_command(collection, {"createIndexes": collection.name, "indexes": list(test.indexes)})
    for flt, ids in test.input:
        result = _find_ids(collection, flt)
        assertSuccess(result, _ids(*ids), msg=f"{test.msg}: filter {flt}")


def test_multikey_unique_build_repeated_value_in_one_array(collection):
    """Test that a unique build accepts a value repeated inside one array."""
    collection.insert_one({"_id": 1, "a": [1, 1]})
    result = execute_command(
        collection,
        {
            "createIndexes": collection.name,
            "indexes": [{"key": {"a": 1}, "name": "idx", "unique": True}],
        },
    )
    assertNotError(result, msg="Repeated value in one array should not violate uniqueness")


def test_multikey_unique_build_shared_value_between_docs(collection):
    """Test that a unique build rejects a value shared by two documents' arrays."""
    collection.insert_many([{"_id": 1, "a": [1, 2]}, {"_id": 2, "a": [2, 3]}])
    result = execute_command(
        collection,
        {
            "createIndexes": collection.name,
            "indexes": [{"key": {"a": 1}, "name": "idx", "unique": True}],
        },
    )
    assertFailureCode(
        result, DUPLICATE_KEY_ERROR, msg="A value shared between documents should be rejected"
    )
