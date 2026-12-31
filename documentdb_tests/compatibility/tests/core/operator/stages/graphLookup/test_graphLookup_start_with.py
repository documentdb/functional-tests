"""Tests for a $graphLookup startWith that gives no value to search for.

Covers a missing field, an empty array, and the expressions that produce
either, and a document with no start value followed by one that has it.
"""

from __future__ import annotations

from typing import Any

import pytest

from documentdb_tests.compatibility.tests.core.operator.stages.utils.stage_test_case import (
    StageTestCase,
    populate_collection,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

# Documents whose connectToField is null or absent. A search that treated a missing start
# value as null or as missing would reach them, so they make "no search" observable.
_NULL_K: dict[str, Any] = {"_id": 8, "k": None}
_NO_K: dict[str, Any] = {"_id": 9}


def _spec(start: Any = "$s") -> list[dict[str, Any]]:
    """Return a one-stage pipeline; the test adds "from" as the test collection."""
    return [
        {
            "$graphLookup": {
                "startWith": start,
                "connectFromField": "up",
                "connectToField": "k",
                "as": "o",
            }
        }
    ]


# Property [startWith No Value]: a startWith that evaluates to a missing value or to an
# empty array starts no traversal and gives an empty "as" array, and does not stop the
# traversal of the next document.
GRAPH_LOOKUP_START_NO_VALUE_TESTS: list[StageTestCase] = [
    StageTestCase(
        "start_missing_field",
        docs=[{"_id": 1, "k": 1}, _NULL_K, _NO_K],
        pipeline=_spec(),
        expected=[{"_id": 1, "k": 1, "o": []}, {**_NULL_K, "o": []}, {**_NO_K, "o": []}],
        msg="$graphLookup should return an empty array when the start field is missing",
    ),
    StageTestCase(
        "start_empty_array_field",
        docs=[{"_id": 1, "k": 1, "s": []}],
        pipeline=_spec(),
        expected=[{"_id": 1, "k": 1, "s": [], "o": []}],
        msg="$graphLookup should return an empty array when the start field is an empty array",
    ),
    StageTestCase(
        "start_literal_empty_array",
        docs=[{"_id": 1, "k": 1, "s": 1}],
        pipeline=_spec({"$literal": []}),
        expected=[{"_id": 1, "k": 1, "s": 1, "o": []}],
        msg="$graphLookup should return an empty array for a literal empty array start value",
    ),
    StageTestCase(
        "start_remove_variable",
        docs=[{"_id": 1, "k": 1, "s": 1}, _NULL_K, _NO_K],
        pipeline=_spec("$$REMOVE"),
        expected=[{"_id": 1, "k": 1, "s": 1, "o": []}, {**_NULL_K, "o": []}, {**_NO_K, "o": []}],
        msg="$graphLookup should return an empty array when the start value is removed",
    ),
    StageTestCase(
        "start_path_through_array_without_subfield",
        docs=[{"_id": 1, "k": 1, "s": [{"y": 1}, {"y": 2}]}],
        pipeline=_spec("$s.x"),
        expected=[{"_id": 1, "k": 1, "s": [{"y": 1}, {"y": 2}], "o": []}],
        msg="$graphLookup should return an empty array when no array element has the subfield",
    ),
    StageTestCase(
        "start_no_value_then_value_next_document",
        docs=[
            {"_id": 1, "k": 1},
            {"_id": 2, "k": 2, "s": []},
            {"_id": 3, "k": 3, "s": 1},
            _NULL_K,
            _NO_K,
        ],
        pipeline=_spec(),
        expected=[
            {"_id": 1, "k": 1, "o": []},
            {"_id": 2, "k": 2, "s": [], "o": []},
            {"_id": 3, "k": 3, "s": 1, "o": [{"_id": 1, "k": 1}]},
            {**_NULL_K, "o": []},
            {**_NO_K, "o": []},
        ],
        msg="$graphLookup should search for the next document after one with no start value",
    ),
]


@pytest.mark.aggregate
@pytest.mark.parametrize("test_case", pytest_params(GRAPH_LOOKUP_START_NO_VALUE_TESTS))
def test_graphLookup_start_with(collection, test_case: StageTestCase):
    """Test $graphLookup with a startWith that gives no value."""
    coll = populate_collection(collection, test_case)
    stage = {"from": coll.name, **test_case.pipeline[0]["$graphLookup"]}
    result = execute_command(
        coll,
        {"aggregate": coll.name, "pipeline": [{"$graphLookup": stage}], "cursor": {}},
    )
    assertResult(
        result,
        expected=test_case.expected,
        msg=test_case.msg,
        ignore_doc_order=True,
        ignore_order_in=["o"],
    )
