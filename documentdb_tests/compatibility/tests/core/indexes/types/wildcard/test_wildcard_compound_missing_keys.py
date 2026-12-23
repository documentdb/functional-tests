"""Tests for compound wildcard indexes over documents with missing or empty wildcard values.

Documents are inserted first and the index is built over them, so the keys
for documents without wildcard values come from the index build.
"""

from dataclasses import dataclass
from typing import Optional

import pytest

from documentdb_tests.compatibility.tests.core.indexes.commands.utils.index_test_case import (
    IndexTestCase,
)
from documentdb_tests.framework.assertions import (
    assertFailureCode,
    assertSuccess,
    assertSuccessPartial,
)
from documentdb_tests.framework.error_codes import WILDCARD_COMPOUND_PREFIX_MULTIKEY_ERROR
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
    cmd = {"find": collection.name, "filter": flt, "sort": {"_id": 1}, "projection": {"_id": 1}}
    if hint:
        cmd["hint"] = hint
    return execute_command(collection, cmd)


_MISSING_DOCS = [
    {"_id": 1},
    {"_id": 2, "o": {}},
    {"_id": 3, "o": []},
    {"_id": 4, "o": 5},
    {"_id": 5, "a": 1},
    {"_id": 6, "a": 1, "o": {}},
    {"_id": 7, "a": 1, "o": []},
    {"_id": 8, "a": 1, "o": 5},
    {"_id": 9, "a": 2, "o": {"x": 1}},
    {"_id": 10, "b": 3},
    {"_id": 11, "a": None, "b": 3},
    {"_id": 12, "a": 1, "b": 3},
]
_ONE_PREFIX = ({"key": {"a": 1, "o.$**": 1}, "name": "idx"},)
_TWO_PREFIX = ({"key": {"a": 1, "b": 1, "o.$**": 1}, "name": "idx"},)

# Property [Query]: documents with no wildcard values still get index keys
# for the prefix fields and are found through them.
MISSING_KEY_TESTS: list[IndexDocsTestCase] = [
    IndexDocsTestCase(
        id="one_prefix_field_equality_with_empty_wildcard_values",
        indexes=_ONE_PREFIX,
        docs=_MISSING_DOCS,
        input=(({"a": 1}, [5, 6, 7, 8, 12]),),
        msg="Equality on the prefix field should find documents with empty wildcard values",
    ),
    IndexDocsTestCase(
        id="one_prefix_field_equality_with_wildcard_key",
        indexes=_ONE_PREFIX,
        docs=_MISSING_DOCS,
        input=(({"a": 2}, [9]),),
        msg="Equality on the prefix field should find a document with a wildcard key",
    ),
    IndexDocsTestCase(
        id="one_prefix_field_in_list",
        indexes=_ONE_PREFIX,
        docs=_MISSING_DOCS,
        input=(({"a": {"$in": [1, 2]}}, [5, 6, 7, 8, 9, 12]),),
        msg="$in on the prefix field should find documents with and without wildcard keys",
    ),
    IndexDocsTestCase(
        id="two_prefix_fields_equality",
        indexes=_TWO_PREFIX,
        docs=_MISSING_DOCS,
        input=(({"a": 1, "b": 3}, [12]),),
        msg="Equality on two prefix fields should find the matching document",
    ),
    IndexDocsTestCase(
        id="two_prefix_fields_range_and_equality",
        indexes=_TWO_PREFIX,
        docs=_MISSING_DOCS,
        input=(({"a": {"$gte": 0}, "b": 3}, [12]),),
        msg="A range then an equality on prefix fields should find the matching document",
    ),
    IndexDocsTestCase(
        id="wildcard_first_compound_index",
        indexes=({"key": {"o.$**": 1, "a": 1}, "name": "idx"},),
        docs=[{"_id": 1}, {"_id": 5, "a": 1}, {"_id": 9, "a": 2, "o": {"x": 1}}],
        input=(({"a": 2, "o.x": 1}, [9]),),
        msg="A wildcard-first compound index should find the document with both values",
    ),
]


@pytest.mark.parametrize("test", pytest_params(MISSING_KEY_TESTS))
def test_wildcard_compound_missing_keys(collection, test):
    """Test hinted queries over a compound wildcard index built on stored documents."""
    collection.insert_many(list(test.docs))
    execute_command(collection, {"createIndexes": collection.name, "indexes": list(test.indexes)})
    for flt, ids in test.input:
        result = _find_ids(collection, flt)
        assertSuccess(result, _ids(*ids), msg=f"{test.msg}: filter {flt}")


_PREFIX_ARRAY_INDEX = [{"key": {"k": 1, "o.$**": 1}, "name": "idx"}]


def test_wildcard_compound_array_in_prefix_field_insert_rejected(collection):
    """Test that inserting an array into a compound wildcard prefix field is rejected."""
    collection.insert_one({"_id": 1, "k": 5, "o": {"s": 1}})
    execute_command(collection, {"createIndexes": collection.name, "indexes": _PREFIX_ARRAY_INDEX})
    result = execute_command(
        collection,
        {"insert": collection.name, "documents": [{"_id": 2, "k": [5, 6], "o": {"s": 1}}]},
    )
    assertSuccessPartial(
        result,
        {"writeErrors": [{"code": WILDCARD_COMPOUND_PREFIX_MULTIKEY_ERROR}]},
        msg="An array in the prefix field should be rejected on insert",
    )


def test_wildcard_compound_array_in_prefix_field_build_rejected(collection):
    """Test that building a compound wildcard index over a prefix array is rejected."""
    collection.insert_one({"_id": 2, "k": [5, 6], "o": {"s": 1}})
    result = execute_command(
        collection, {"createIndexes": collection.name, "indexes": _PREFIX_ARRAY_INDEX}
    )
    assertFailureCode(
        result,
        WILDCARD_COMPOUND_PREFIX_MULTIKEY_ERROR,
        msg="An array in the prefix field should be rejected on build",
    )


_PARTIAL_LAYOUTS = [
    pytest.param({"$**": 1}, {}, id="all_fields"),
    pytest.param({"x.$**": 1}, {}, id="subpath"),
    pytest.param({"$**": 1, "other": 1}, {"wildcardProjection": {"other": 0}}, id="wildcard_first"),
    pytest.param(
        {"a": 1, "$**": -1, "other": 1},
        {"wildcardProjection": {"a": 0, "other": 0}},
        id="prefix_wildcard_suffix",
    ),
    pytest.param({"a.$**": -1, "other": 1}, {}, id="subpath_on_filter_field"),
    pytest.param({"x.$**": 1, "other": 1}, {}, id="subpath_then_suffix"),
]


@pytest.mark.parametrize("key,options", _PARTIAL_LAYOUTS)
def test_wildcard_partial_index_returns_only_filtered_documents(collection, key, options):
    """Test that a partial wildcard index never changes which documents a query returns."""
    execute_command(
        collection,
        {
            "createIndexes": collection.name,
            "indexes": [
                {
                    "key": key,
                    "name": "idx",
                    "partialFilterExpression": {"a": {"$lte": 1.5}},
                    **options,
                }
            ],
        },
    )
    collection.insert_many([{"_id": 1, "x": 5, "a": 2}, {"_id": 2, "x": 6, "a": 1}])
    results = [
        execute_command(
            collection,
            {"find": collection.name, "filter": flt, "sort": {"_id": 1}, "projection": {"_id": 1}},
        )["cursor"]["firstBatch"]
        for flt in ({"x": 6, "a": 1}, {"x": {"$gt": 1}, "a": 1}, {"a": {"$gte": 0}})
    ]
    assertSuccess(
        results,
        [_ids(2), _ids(2), _ids(1, 2)],
        msg="Queries should return the same documents with or without the partial index",
        raw_res=True,
    )


def test_wildcard_partial_index_null_query(collection):
    """Test that a partial wildcard index treats an equality to null as a missing value."""
    execute_command(
        collection,
        {
            "createIndexes": collection.name,
            "indexes": [{"key": {"$**": 1}, "name": "idx", "partialFilterExpression": {"x": 1}}],
        },
    )
    collection.insert_one({"_id": 1, "x": 1})
    results = [
        execute_command(
            collection,
            {"find": collection.name, "filter": flt, "projection": {"_id": 1}},
        )["cursor"]["firstBatch"]
        for flt in ({"x": 1, "y": 1}, {"x": 1, "y": None})
    ]
    assertSuccess(
        results,
        [[], _ids(1)],
        msg="Equality to a missing field should match only the null query",
        raw_res=True,
    )
