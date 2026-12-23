"""
Tests for distinct over keys that pass through arrays.

Covers a positional key (an array index in the path) over arrays of scalars and
arrays of documents, a key that descends through an array of documents, and the
same keys under an _id document, each with and without a multikey index on the
array field.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import pytest

from documentdb_tests.framework.assertions import assertSuccess
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_case import BaseTestCase

# Arrays of lengths 2, 1 and 3 that share the element 7, and one string scalar.
SCALAR_ARRAY_DOCS: list[dict[str, Any]] = [
    {"_id": 1, "f": [40, 7]},
    {"_id": 2, "f": [25]},
    {"_id": 3, "f": [7, 31, 58]},
    {"_id": 4, "f": "z"},
]

# Arrays of documents of lengths 3, 1 and 2 with a repeated g, and one plain
# document; every element has g.
DOCUMENT_ARRAY_DOCS: list[dict[str, Any]] = [
    {"_id": 1, "f": [{"g": "m"}, {"g": "n"}, {"g": "m"}]},
    {"_id": 2, "f": [{"g": "w"}]},
    {"_id": 3, "f": {"g": "k"}},
    {"_id": 4, "f": [{"g": "n"}, {"g": "v"}]},
]

# The scalar arrays and the string of SCALAR_ARRAY_DOCS, held under an _id document.
ID_ARRAY_DOCS: list[dict[str, Any]] = [
    {"_id": {"f": [40, 7]}},
    {"_id": {"f": [25]}},
    {"_id": {"f": [7, 31, 58]}},
    {"_id": {"f": "z"}},
]


@dataclass(frozen=True)
class DistinctArrayPathTest(BaseTestCase):
    """A distinct over docs by key, with an optional index created first."""

    docs: Any = None
    key: str = ""
    index: Any = None


# Property [Distinct Array Paths]: a numeric path component selects that array
# element, a field after an array reads each element document, and an index on
# the array field gives the same values as a collection scan.
DISTINCT_ARRAY_PATH_TESTS: list[DistinctArrayPathTest] = [
    DistinctArrayPathTest(
        "distinct_positional_first_element",
        docs=SCALAR_ARRAY_DOCS,
        key="f.0",
        expected={"values": [7, 25, 40], "ok": 1.0},
        msg="Should return the first element of each array and skip the string",
    ),
    DistinctArrayPathTest(
        "distinct_positional_second_element",
        docs=SCALAR_ARRAY_DOCS,
        key="f.1",
        expected={"values": [7, 31], "ok": 1.0},
        msg="Should return the second element of each array that has one",
    ),
    DistinctArrayPathTest(
        "distinct_multikey_index_scalar_arrays",
        docs=SCALAR_ARRAY_DOCS,
        key="f",
        index={"f": 1},
        expected={"values": [7, 25, 31, 40, 58, "z"], "ok": 1.0},
        msg="Should return every array element once and the string with a multikey index",
    ),
    DistinctArrayPathTest(
        "distinct_positional_first_with_multikey_index",
        docs=SCALAR_ARRAY_DOCS,
        key="f.0",
        index={"f": 1},
        expected={"values": [7, 25, 40], "ok": 1.0},
        msg="Should return the first element of each array with a multikey index on the array",
    ),
    DistinctArrayPathTest(
        "distinct_positional_second_with_multikey_index",
        docs=SCALAR_ARRAY_DOCS,
        key="f.1",
        index={"f": 1},
        expected={"values": [7, 31], "ok": 1.0},
        msg="Should return the second element of each array with a multikey index on the array",
    ),
    DistinctArrayPathTest(
        "distinct_positional_first_then_field",
        docs=DOCUMENT_ARRAY_DOCS,
        key="f.0.g",
        expected={"values": ["m", "n", "w"], "ok": 1.0},
        msg="Should return g of the first element document of each array",
    ),
    DistinctArrayPathTest(
        "distinct_multikey_index_document_arrays",
        docs=DOCUMENT_ARRAY_DOCS,
        key="f.g",
        index={"f.g": 1},
        expected={"values": ["k", "m", "n", "v", "w"], "ok": 1.0},
        msg="Should return g of every element document once with a multikey index on f.g",
    ),
    DistinctArrayPathTest(
        "distinct_id_subfield_arrays",
        docs=ID_ARRAY_DOCS,
        key="_id.f",
        expected={"values": [7, 25, 31, 40, 58, "z"], "ok": 1.0},
        msg="Should return every element of the arrays in the _id documents once",
    ),
    DistinctArrayPathTest(
        "distinct_id_subfield_positional_first",
        docs=ID_ARRAY_DOCS,
        key="_id.f.0",
        expected={"values": [7, 25, 40], "ok": 1.0},
        msg="Should return the first element of each array in the _id documents",
    ),
    DistinctArrayPathTest(
        "distinct_id_subfield_positional_second",
        docs=ID_ARRAY_DOCS,
        key="_id.f.1",
        expected={"values": [7, 31], "ok": 1.0},
        msg="Should return the second element of each array in the _id documents",
    ),
    DistinctArrayPathTest(
        "distinct_id_subfield_with_index",
        docs=ID_ARRAY_DOCS,
        key="_id.f",
        index={"_id.f": 1},
        expected={"values": [7, 25, 31, 40, 58, "z"], "ok": 1.0},
        msg="Should return every element of the _id arrays once with a multikey index on _id.f",
    ),
    DistinctArrayPathTest(
        "distinct_id_subfield_positional_first_with_index",
        docs=ID_ARRAY_DOCS,
        key="_id.f.0",
        index={"_id.f": 1},
        expected={"values": [7, 25, 40], "ok": 1.0},
        msg="Should return the first element of each _id array with a multikey index on _id.f",
    ),
    DistinctArrayPathTest(
        "distinct_id_subfield_positional_second_with_index",
        docs=ID_ARRAY_DOCS,
        key="_id.f.1",
        index={"_id.f": 1},
        expected={"values": [7, 31], "ok": 1.0},
        msg="Should return the second element of each _id array with a multikey index on _id.f",
    ),
]


@pytest.mark.parametrize("test", pytest_params(DISTINCT_ARRAY_PATH_TESTS))
def test_distinct_array_paths(collection, test: DistinctArrayPathTest):
    """Test distinct values of a key that passes through arrays."""
    collection.insert_many(test.docs)
    if test.index:
        collection.create_index(list(test.index.items()))
    result = execute_command(collection, {"distinct": collection.name, "key": test.key})
    assertSuccess(result, test.expected, raw_res=True, ignore_order_in=["values"], msg=test.msg)
