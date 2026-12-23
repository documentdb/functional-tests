"""Tests for compound index key generation over array and subdocument values.

Documents are inserted first and the index is built over them, so the keys
come from the index build. Each query is hinted to the index and returns the
matching documents sorted by _id.
"""

from dataclasses import dataclass
from typing import Optional

import pytest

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


def _find_ids(collection, flt, hint="idx", sort=None):
    result = execute_command(
        collection,
        {
            "find": collection.name,
            "filter": flt,
            "hint": hint,
            "sort": sort or {"_id": 1},
            "projection": {"_id": 1},
        },
    )
    return result


_SAME_ARRAY_DOCS = [
    {"_id": 1, "a": [{"x": 1, "y": 2}, {"x": 3, "y": 4}], "b": 5},
    {"_id": 2, "a": [{"x": 1, "y": 9}], "b": 6},
]
_SAME_ARRAY_INDEX = ({"key": {"a.x": 1, "a.y": 1, "b": 1}, "name": "idx"},)
_SCALAR_ARRAY_DOCS = [
    {"_id": 1, "a": [1, 2, 3], "b": "p", "c": 7},
    {"_id": 2, "a": [4], "b": "q", "c": 7},
    {"_id": 3, "a": 2, "b": "p", "c": 8},
]
_DOTTED_DOCS = [
    {"_id": 1, "a": {"b": [1, 2]}, "c": 1},
    {"_id": 2, "a": [{"b": [2, 3]}, {"b": [4]}], "c": 1},
    {"_id": 3, "a": {"b": 5}, "c": 2},
]

# Property [Query]: a compound index over array values returns the documents
# whose expanded keys match the query.
COMPOUND_ARRAY_QUERY_TESTS: list[IndexDocsTestCase] = [
    IndexDocsTestCase(
        id="same_array_path_pair_and_scalar_first_element_pair",
        indexes=_SAME_ARRAY_INDEX,
        docs=_SAME_ARRAY_DOCS,
        input=(({"a.x": 1, "a.y": 2, "b": 5}, [1]),),
        msg="Two paths through one array plus a scalar should match the first document",
    ),
    IndexDocsTestCase(
        id="same_array_path_pair_and_scalar_second_doc",
        indexes=_SAME_ARRAY_INDEX,
        docs=_SAME_ARRAY_DOCS,
        input=(({"a.x": 1, "b": 6}, [2]),),
        msg="A path through the array and a scalar should match the second document",
    ),
    IndexDocsTestCase(
        id="same_array_path_pair_fields_from_different_elements",
        indexes=_SAME_ARRAY_INDEX,
        docs=_SAME_ARRAY_DOCS,
        input=(({"a.x": 3, "a.y": 2, "b": 5}, [1]),),
        msg="Values taken from different array elements should still match",
    ),
    IndexDocsTestCase(
        id="array_field_first_scalar_second",
        indexes=({"key": {"a": 1, "b": 1}, "name": "idx"},),
        docs=_SCALAR_ARRAY_DOCS,
        input=(({"a": 2, "b": "p"}, [1, 3]),),
        msg="An array first field with a scalar second field should match by element",
    ),
    IndexDocsTestCase(
        id="array_field_second_scalar_first",
        indexes=({"key": {"b": 1, "a": 1}, "name": "idx"},),
        docs=_SCALAR_ARRAY_DOCS,
        input=(({"a": 2, "b": "p"}, [1, 3]),),
        msg="A scalar first field with an array second field should match by element",
    ),
    IndexDocsTestCase(
        id="array_field_in_middle_of_three",
        indexes=({"key": {"b": 1, "a": 1, "c": 1}, "name": "idx"},),
        docs=_SCALAR_ARRAY_DOCS,
        input=(({"a": 2, "b": "p", "c": 7}, [1]),),
        msg="An array field between two scalar fields should match by element",
    ),
    IndexDocsTestCase(
        id="subdocument_array_leaf_and_scalar",
        indexes=({"key": {"a.b": 1, "c": 1}, "name": "idx"},),
        docs=_DOTTED_DOCS,
        input=(({"a.b": 2, "c": 1}, [1, 2]),),
        msg="A dotted path ending in an array should match by element",
    ),
    IndexDocsTestCase(
        id="array_of_subdocuments_with_array_leaf_and_scalar",
        indexes=({"key": {"a.b": 1, "c": 1}, "name": "idx"},),
        docs=_DOTTED_DOCS,
        input=(({"a.b": 4, "c": 1}, [2]),),
        msg="A dotted path through an array of subdocuments should match the later element",
    ),
    IndexDocsTestCase(
        id="three_level_path_array_leaf_first_value",
        indexes=({"key": {"a.b.c": 1}, "name": "idx"},),
        docs=[
            {"_id": 1, "a": {"b": {"c": [1, 2]}}},
            {"_id": 2, "a": [{"b": {"c": [2]}}, {"b": {"c": [3]}}]},
        ],
        input=(({"a.b.c": 2}, [1, 2]),),
        msg="A three-level path with an array leaf should match the first value",
    ),
    IndexDocsTestCase(
        id="three_level_path_array_of_subdocuments_second_value",
        indexes=({"key": {"a.b.c": 1}, "name": "idx"},),
        docs=[
            {"_id": 1, "a": {"b": {"c": [1, 2]}}},
            {"_id": 2, "a": [{"b": {"c": [2]}}, {"b": {"c": [3]}}]},
        ],
        input=(({"a.b.c": 3}, [2]),),
        msg="A three-level path through an array of subdocuments should match the later value",
    ),
    IndexDocsTestCase(
        id="empty_and_missing_subdocument_array_second_field",
        indexes=({"key": {"p": 1, "q.r": 1}, "name": "idx"},),
        docs=[
            {"_id": 1, "p": 7, "q": [{"r": 1}]},
            {"_id": 2, "p": 7, "q": []},
            {"_id": 3, "p": 7},
        ],
        input=(({"p": 7}, [1, 2, 3]), ({"p": 7, "q.r": None}, [3])),
        msg="Empty and missing arrays in the second field should not hide the document",
    ),
    IndexDocsTestCase(
        id="elemmatch_on_same_array_compound_paths",
        indexes=({"key": {"m.u": 1, "m.v": 1}, "name": "idx"},),
        docs=[
            {"_id": 1, "m": [{"u": 1}, {"v": 1}]},
            {"_id": 2, "m": [{"u": 1, "v": 1}]},
        ],
        input=(
            ({"m.u": 1, "m.v": 1}, [1, 2]),
            ({"m": {"$elemMatch": {"u": 1, "v": 1}}}, [2]),
        ),
        msg="$elemMatch should require both paths in one element, plain equality should not",
    ),
    IndexDocsTestCase(
        id="four_field_index_two_parents_array_in_either",
        indexes=({"key": {"m.u": 1, "m.v": 1, "n.e": 1, "n.f": 1}, "name": "idx"},),
        docs=[
            {"_id": 1, "m": [{"u": 1}, {"v": 1}], "n": {"e": 1, "f": 1}},
            {"_id": 2, "m": [{"u": 1, "v": 1}], "n": {"e": 1, "f": 1}},
            {"_id": 3, "m": {"u": 1, "v": 1}, "n": [{"e": 1, "f": 1}]},
            {"_id": 4, "m": {"u": 1, "v": 1}, "n": [{"e": 1}, {"f": 1}]},
        ],
        input=(
            ({"m.u": 1, "m.v": 1, "n.e": 1, "n.f": 1}, [1, 2, 3, 4]),
            (
                {
                    "m": {"$elemMatch": {"u": 1, "v": 1}},
                    "n": {"$elemMatch": {"e": 1, "f": 1}},
                },
                [],
            ),
        ),
        msg="Four-path index with an array under either parent should match by plain equality",
    ),
    IndexDocsTestCase(
        id="same_array_paths_repeated_element_pairs",
        indexes=({"key": {"m.u": 1, "m.v": 1}, "name": "idx"},),
        docs=[
            {"_id": 1, "m": [{"u": 1, "v": 2}, {"u": 1, "v": 2}, {"u": 3, "v": 4}]},
            {"_id": 2, "m": [{"u": 1, "v": 5}]},
        ],
        input=(({"m.u": 1, "m.v": 2}, [1]), ({"m.u": 1}, [1, 2])),
        msg="Repeated element pairs under two paths of one array should match the document once",
    ),
    IndexDocsTestCase(
        id="same_array_paths_list_inside_element",
        indexes=({"key": {"m.u": 1, "m.v": 1}, "name": "idx"},),
        docs=[
            {"_id": 1, "m": [{"u": [1, 2], "v": 3}]},
            {"_id": 2, "m": [{"u": [2], "v": 4}, {"u": 5, "v": 3}]},
        ],
        input=(
            ({"m.u": 2, "m.v": 3}, [1, 2]),
            ({"m": {"$elemMatch": {"u": 2, "v": 3}}}, [1]),
        ),
        msg="A list inside an element should be expanded next to the sibling path value",
    ),
    IndexDocsTestCase(
        id="same_array_paths_repeated_list_leaf",
        indexes=({"key": {"m.u": 1, "m.v": 1}, "name": "idx"},),
        docs=[{"_id": 1, "m": [{"u": "x", "v": [1, 1]}, {"u": "x", "v": [1]}]}],
        input=(({"m.u": "x", "m.v": 1}, [1]),),
        msg="Repeated values in lists inside elements should match the document once",
    ),
    IndexDocsTestCase(
        id="nested_arrays_two_levels_compound",
        indexes=({"key": {"m.w.u": 1, "m.w.v": 1}, "name": "idx"},),
        docs=[
            {"_id": 1, "m": [{"w": [{"u": 1, "v": 1}]}]},
            {"_id": 2, "m": [{"w": [{"u": 1}, {"v": 1}]}]},
        ],
        input=(
            ({"m.w.u": 1, "m.w.v": 1}, [1, 2]),
            ({"m": {"$elemMatch": {"w": {"$elemMatch": {"u": 1, "v": 1}}}}}, [1]),
        ),
        msg="Nested $elemMatch should require both paths in one inner element",
    ),
]


@pytest.mark.parametrize("test", pytest_params(COMPOUND_ARRAY_QUERY_TESTS))
def test_compound_multikey_keys(collection, test):
    """Test compound index queries over array and subdocument values built on stored data."""
    collection.insert_many(list(test.docs))
    execute_command(collection, {"createIndexes": collection.name, "indexes": list(test.indexes)})
    for flt, ids in test.input:
        result = _find_ids(collection, flt)
        assertSuccess(result, _ids(*ids), msg=f"{test.msg}: filter {flt}")


def test_compound_sort_over_docs_missing_fields(collection):
    """Test that a compound index sort orders documents missing indexed fields first."""
    collection.insert_many([{"_id": 1, "x": 1, "y": 1}, {"_id": 2, "x": 2}, {"_id": 3}])
    execute_command(
        collection,
        {
            "createIndexes": collection.name,
            "indexes": [{"key": {"x": 1, "y": 1}, "name": "idx"}],
        },
    )
    result = _find_ids(collection, {}, sort={"x": 1, "y": 1})
    assertSuccess(
        result,
        _ids(3, 1, 2),
        msg="Documents missing the indexed fields should sort first",
    )


_WHOLE_SUBDOC_LAYOUTS = [
    pytest.param({"a": 1}, {"_id": 1, "a": [{"b": 3}]}, id="single_index_over_array"),
    pytest.param({"a": 1, "a.b": 1}, {"_id": 1, "a": {"b": 3}}, id="compound_prefix_over_document"),
    pytest.param({"a": 1, "a.b": 1}, {"_id": 1, "a": [{"b": 3}]}, id="compound_prefix_over_array"),
]


@pytest.mark.parametrize("key,doc", _WHOLE_SUBDOC_LAYOUTS)
def test_compound_whole_subdocument_match_through_array_and_compound_prefix(collection, key, doc):
    """Test that a whole-subdocument equality matches under each index layout."""
    collection.insert_one(doc)
    execute_command(
        collection,
        {"createIndexes": collection.name, "indexes": [{"key": key, "name": "idx"}]},
    )
    result = _find_ids(collection, {"a": {"b": 3}})
    assertSuccess(result, _ids(1), msg="Whole-subdocument equality should match the document")


def test_compound_thirty_two_field_index_maintained_by_updates(collection):
    """Test that a 32-field index holds every value set by later updates."""
    key = {f"f{i}": (1 if i % 2 == 0 else -1) for i in range(32)}
    collection.insert_one({"_id": 0})
    execute_command(
        collection, {"createIndexes": collection.name, "indexes": [{"key": key, "name": "idx"}]}
    )
    for i in range(32):
        collection.update_one({"_id": 0}, {"$set": {f"f{i}": 1}})
    for i in range(32):
        result = _find_ids(collection, {f"f{i}": 1})
        assertSuccess(result, _ids(0), msg=f"Field f{i} set by an update should be found")
