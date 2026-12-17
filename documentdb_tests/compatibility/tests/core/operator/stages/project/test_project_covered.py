"""Tests for $project over fields that an index can serve without reading the documents."""

from __future__ import annotations

from typing import Any

import pytest
from pymongo import IndexModel

from documentdb_tests.compatibility.tests.core.operator.stages.utils.stage_test_case import (
    StageTestCase,
    populate_collection,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

_ROWS = [
    {"_id": 1, "a": 1, "b": 2},
    {"_id": 2, "a": 2},
    {"_id": 3, "a": 3, "b": 4},
    {"_id": 4, "a": 7, "b": 1},
]

# Property [Covered Projection]: $project over indexed fields returns the indexed values.
PROJECT_COVERED_TESTS: list[StageTestCase] = [
    StageTestCase(
        "single_field",
        docs=_ROWS,
        indexes=[IndexModel([("a", 1)])],
        pipeline=[
            {"$match": {"a": {"$gte": 0}}},
            {"$sort": {"a": 1}},
            {"$project": {"_id": 0, "a": 1}},
        ],
        extra_command_fields={"hint": "a_1"},
        expected=[{"a": 1}, {"a": 2}, {"a": 3}, {"a": 7}],
        msg="$project should return only the indexed field for each matching document",
    ),
]

# Property [Dotted Paths]: dotted paths over an index return the nested values, with sibling
# paths of one parent in a single embedded document.
PROJECT_COVERED_DOTTED_TESTS: list[StageTestCase] = [
    StageTestCase(
        "dotted_single",
        docs=[{"_id": 1, "n": {"x": 1, "y": 2}}, {"_id": 2, "n": {"x": 5, "y": 9}}],
        indexes=[IndexModel([("n.x", 1)])],
        pipeline=[
            {"$match": {"n.x": {"$gte": 0}}},
            {"$sort": {"n.x": 1}},
            {"$project": {"_id": 0, "n.x": 1}},
        ],
        extra_command_fields={"hint": "n.x_1"},
        expected=[{"n": {"x": 1}}, {"n": {"x": 5}}],
        msg="$project should return the nested field of a dotted path over an index",
    ),
    StageTestCase(
        "dotted_split_by_plain",
        docs=[
            {"_id": 1, "a": 1, "n": {"x": 1, "y": 2}},
            {"_id": 2, "a": 2, "n": {"x": 5, "y": 6}},
        ],
        indexes=[IndexModel([("n.x", 1), ("a", 1), ("n.y", 1)])],
        pipeline=[
            {"$match": {"n.x": {"$gte": 0}}},
            {"$sort": {"n.x": 1}},
            {"$project": {"_id": 0, "a": 1, "n.x": 1, "n.y": 1}},
        ],
        extra_command_fields={"hint": "n.x_1_a_1_n.y_1"},
        expected=[{"a": 1, "n": {"x": 1, "y": 2}}, {"a": 2, "n": {"x": 5, "y": 6}}],
        msg="$project should return both paths of one parent in one embedded document",
    ),
]

# Property [Fetch Counterpart]: a projected field outside the index, or a multikey index,
# is read from the documents and an absent field stays absent.
PROJECT_FETCH_TESTS: list[StageTestCase] = [
    StageTestCase(
        "fetch_field_outside_index",
        docs=[{"_id": 1, "a": 1, "b": 2, "c": 3}, {"_id": 2, "a": 2}],
        indexes=[IndexModel([("a", 1), ("b", 1)])],
        pipeline=[
            {"$match": {"a": {"$gte": 0}}},
            {"$sort": {"a": 1}},
            {"$project": {"_id": 0, "a": 1, "b": 1, "c": 1}},
        ],
        extra_command_fields={"hint": "a_1_b_1"},
        expected=[{"a": 1, "b": 2, "c": 3}, {"a": 2}],
        msg="$project should omit an absent field when a projected field lies outside the index",
    ),
    StageTestCase(
        "multikey_fetch",
        docs=[{"_id": 1, "a": [1, 2], "b": 1}, {"_id": 2, "a": 3, "b": 2}],
        indexes=[IndexModel([("a", 1), ("b", 1)])],
        pipeline=[
            {"$match": {"a": {"$gte": 0}}},
            {"$sort": {"b": 1}},
            {"$project": {"_id": 0, "a": 1, "b": 1}},
        ],
        extra_command_fields={"hint": "a_1_b_1"},
        expected=[{"a": [1, 2], "b": 1}, {"a": 3, "b": 2}],
        msg="$project should return array values as stored when the index is multikey",
    ),
]

ALL_TESTS = PROJECT_COVERED_TESTS + PROJECT_COVERED_DOTTED_TESTS + PROJECT_FETCH_TESTS


@pytest.mark.aggregate
@pytest.mark.parametrize("test_case", pytest_params(ALL_TESTS))
def test_project_covered(collection: Any, test_case: StageTestCase) -> None:
    """Test $project over indexed fields."""
    populate_collection(collection, test_case)
    result = execute_command(
        collection,
        {
            "aggregate": collection.name,
            "pipeline": test_case.pipeline,
            "cursor": {},
            **test_case.extra_command_fields,
        },
    )
    assertResult(
        result,
        expected=test_case.expected,
        error_code=test_case.error_code,
        msg=test_case.msg,
    )
