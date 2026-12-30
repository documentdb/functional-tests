"""Tests for $lookup with a numeric path component that reaches a nested array."""

from __future__ import annotations

from typing import Any

import pytest
from pymongo import IndexModel

from documentdb_tests.compatibility.tests.core.operator.stages.lookup.utils.lookup_common import (
    FOREIGN,
    LookupTestCase,
    build_lookup_command,
    setup_lookup,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params


def _join_ids(local_field: str, foreign_field: str) -> list[dict[str, Any]]:
    """A $lookup on the two fields, sorted by the local _id."""
    return [
        {
            "$lookup": {
                "from": FOREIGN,
                "localField": local_field,
                "foreignField": foreign_field,
                "as": "j",
            }
        },
        {"$sort": {"_id": 1}},
    ]


_DOCS_THROUGH_DOCUMENTS = [
    {"_id": 1, "p": [{"q": ["m", ["n", "o"]]}]},
    {"_id": 2, "p": [{"q": ["m"]}]},
]
_FOREIGN_ARRAYS = [
    {"_id": 10, "t": ["o", "k"]},
    {"_id": 12, "t": ["m"]},
    {"_id": 13, "t": "o"},
]

# Property [Numeric Path Into A Nested Array]: a numeric localField component that selects
# an array element which is itself an array joins on each element of that array, not on the
# array as one value; a numeric foreignField component compares the foreign element at that
# index, with or without an index on that path.
LOOKUP_NESTED_ARRAY_INDEX_TESTS: list[LookupTestCase] = [
    LookupTestCase(
        "numeric_local_index_selects_nested_array_element",
        docs=[{"_id": 1, "arr": ["x", ["y", "z"]]}],
        foreign_docs=[{"_id": 10, "ff": "z"}, {"_id": 11, "ff": "x"}],
        pipeline=_join_ids("arr.1", "ff"),
        expected=[{"_id": 1, "arr": ["x", ["y", "z"]], "j": [{"_id": 10, "ff": "z"}]}],
        msg=(
            "$lookup should join on an element of the nested array a numeric localField"
            " component selects"
        ),
    ),
    LookupTestCase(
        "numeric_local_index_nested_array_not_joined_whole",
        docs=[{"_id": 1, "arr": ["x", ["y", "z"]]}],
        foreign_docs=[
            {"_id": 10, "ff": ["y", "q"]},
            {"_id": 11, "ff": [["y", "z"]]},
            {"_id": 12, "ff": "x"},
        ],
        pipeline=_join_ids("arr.1", "ff"),
        expected=[{"_id": 1, "arr": ["x", ["y", "z"]], "j": [{"_id": 10, "ff": ["y", "q"]}]}],
        msg=(
            "$lookup should not join a foreign value holding the selected nested array"
            " as one element"
        ),
    ),
    LookupTestCase(
        "nested_array_via_documents_numeric_foreign_path",
        docs=_DOCS_THROUGH_DOCUMENTS,
        foreign_docs=_FOREIGN_ARRAYS,
        pipeline=_join_ids("p.q.1", "t.0"),
        expected=[
            {"_id": 1, "p": [{"q": ["m", ["n", "o"]]}], "j": [{"_id": 10, "t": ["o", "k"]}]},
            {"_id": 2, "p": [{"q": ["m"]}], "j": [{"_id": 13, "t": "o"}]},
        ],
        msg=(
            "$lookup should compare the foreign element at a numeric foreignField index"
            " with each element of the local nested array"
        ),
    ),
    LookupTestCase(
        "nested_array_via_documents_numeric_foreign_path_indexed",
        docs=_DOCS_THROUGH_DOCUMENTS,
        foreign_docs=_FOREIGN_ARRAYS,
        foreign_indexes=[IndexModel([("t.0", 1)])],
        pipeline=_join_ids("p.q.1", "t.0"),
        expected=[
            {"_id": 1, "p": [{"q": ["m", ["n", "o"]]}], "j": [{"_id": 10, "t": ["o", "k"]}]},
            {"_id": 2, "p": [{"q": ["m"]}], "j": [{"_id": 13, "t": "o"}]},
        ],
        msg=(
            "$lookup should give the same join through an index on the numeric" " foreignField path"
        ),
    ),
]


@pytest.mark.parametrize("test_case", pytest_params(LOOKUP_NESTED_ARRAY_INDEX_TESTS))
def test_lookup_nested_array_index(collection, test_case: LookupTestCase):
    """Test $lookup with a numeric path component that reaches a nested array."""
    with setup_lookup(collection, test_case) as foreign_name:
        command = build_lookup_command(collection, test_case, foreign_name)
        result = execute_command(collection, command)
        assertResult(
            result,
            expected=test_case.expected,
            error_code=test_case.error_code,
            msg=test_case.msg,
        )
