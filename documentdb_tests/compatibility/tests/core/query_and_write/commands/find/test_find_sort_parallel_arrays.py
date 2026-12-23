"""Tests for sorting on more than one array-valued key."""

from dataclasses import dataclass
from typing import Any

import pytest

from documentdb_tests.framework.assertions import assertFailureCode
from documentdb_tests.framework.error_codes import BAD_VALUE_ERROR
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_case import BaseTestCase


@dataclass(frozen=True)
class SortParallelArraysTestCase(BaseTestCase):
    """Test case for a find sort over documents holding several arrays."""

    docs: Any = None
    sort: Any = None


_TOP_LEVEL_DOCS = [
    {"_id": 1, "p": [], "q": 1},
    {"_id": 2, "p": 1, "q": []},
    {"_id": 3, "p": [], "q": []},
]

# Property [Errors]: a sort whose keys are arrays in the same document fails.
SORT_PARALLEL_ARRAYS_TESTS: list[SortParallelArraysTestCase] = [
    SortParallelArraysTestCase(
        id="two_array_fields",
        docs=_TOP_LEVEL_DOCS,
        sort={"p": 1, "q": 1},
        error_code=BAD_VALUE_ERROR,
        msg="Sorting on two top-level array fields should be rejected",
    ),
    SortParallelArraysTestCase(
        id="two_array_fields_after_id",
        docs=_TOP_LEVEL_DOCS,
        sort={"_id": 1, "p": 1, "q": 1},
        error_code=BAD_VALUE_ERROR,
        msg="A leading _id key should not hide two array fields",
    ),
    SortParallelArraysTestCase(
        id="two_array_fields_around_id",
        docs=_TOP_LEVEL_DOCS,
        sort={"p": 1, "_id": 1, "q": 1},
        error_code=BAD_VALUE_ERROR,
        msg="An _id key between two array fields should not hide them",
    ),
    SortParallelArraysTestCase(
        id="two_array_fields_before_id",
        docs=_TOP_LEVEL_DOCS,
        sort={"p": 1, "q": 1, "_id": 1},
        error_code=BAD_VALUE_ERROR,
        msg="A trailing _id key should not hide two array fields",
    ),
    SortParallelArraysTestCase(
        id="two_array_subpaths_same_parent",
        docs=[{"_id": 1, "m": {"u": [1, 2], "v": [3, 4]}}],
        sort={"m.u": 1, "m.v": 1},
        error_code=BAD_VALUE_ERROR,
        msg="Sorting on two array subpaths of one parent should be rejected",
    ),
    SortParallelArraysTestCase(
        id="two_array_subpaths_different_parents",
        docs=[{"_id": 1, "m": {"u": [1, 2]}, "n": {"w": [3, 4]}}],
        sort={"m.u": 1, "n.w": 1},
        error_code=BAD_VALUE_ERROR,
        msg="Sorting on array subpaths of different parents should be rejected",
    ),
]


@pytest.mark.parametrize("test", pytest_params(SORT_PARALLEL_ARRAYS_TESTS))
def test_find_sort_parallel_arrays(collection, test):
    """Test that a sort over several array-valued keys is rejected."""
    collection.insert_many(list(test.docs))
    result = execute_command(collection, {"find": collection.name, "filter": {}, "sort": test.sort})
    assertFailureCode(result, test.error_code, msg=test.msg)
