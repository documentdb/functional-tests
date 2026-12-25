"""Tests for $match filters and a $project expression applied to $currentOp output.

Each success case takes one document of the $currentOp output, replaces it
with a single field holding a literal value, and filters it with one filter
form: equality on a double, an embedded document or a timestamp, $type with a
type code written as 2.0, $mod with a divisor written as 2.0, $in with an
empty array, and an empty $match stage. The error cases are filters the query
language rejects. One more case follows $currentOp with a $project whose
expression fails at run time on the documents $currentOp produces.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import pytest
from bson import Timestamp

from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import BAD_VALUE_ERROR, CONVERSION_FAILURE_ERROR
from documentdb_tests.framework.executor import execute_admin_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_case import BaseTestCase

pytestmark = pytest.mark.aggregate


@dataclass(frozen=True)
class CurrentOpStageTest(BaseTestCase):
    """Stages that follow $currentOp in the pipeline."""

    stages: list[dict[str, Any]] = field(default_factory=list)


def _value_then(value: Any, match: dict[str, Any]) -> list[dict[str, Any]]:
    """One $currentOp document reshaped to {v: value}, then filtered by match."""
    return [
        {"$limit": 1},
        {"$project": {"_id": 0, "v": {"$literal": value}}},
        {"$match": match},
    ]


# Property [Filter Forms On CurrentOp Output]: a $match after $currentOp keeps
# the document whose value satisfies the filter.
CURRENTOP_MATCH_SUCCESS_TESTS: list[CurrentOpStageTest] = [
    CurrentOpStageTest(
        "double_equality",
        stages=_value_then(1.5, {"v": 1.5}),
        expected=[{"v": 1.5}],
        msg="A double equality filter should keep the document holding that double",
    ),
    CurrentOpStageTest(
        "embedded_document_equality",
        stages=_value_then({"k": 1, "m": "a"}, {"v": {"k": 1, "m": "a"}}),
        expected=[{"v": {"k": 1, "m": "a"}}],
        msg="An embedded document equality filter should keep the document holding it",
    ),
    CurrentOpStageTest(
        "timestamp_equality",
        stages=_value_then(Timestamp(5, 1), {"v": Timestamp(5, 1)}),
        expected=[{"v": Timestamp(5, 1)}],
        msg="A timestamp equality filter should keep the document holding that timestamp",
    ),
    CurrentOpStageTest(
        "type_code_two_point_zero",
        stages=_value_then("text", {"v": {"$type": 2.0}}),
        expected=[{"v": "text"}],
        msg="$type with the string type code written as 2.0 should match a string value",
    ),
    CurrentOpStageTest(
        "mod_divisor_two_point_zero",
        stages=_value_then(7, {"v": {"$mod": [2.0, 1]}}),
        expected=[{"v": 7}],
        msg="$mod with a divisor written as 2.0 should match a value with that remainder",
    ),
    CurrentOpStageTest(
        "in_empty_array_matches_nothing",
        stages=_value_then("kept", {"$nor": [{"v": {"$in": []}}]}),
        expected=[{"v": "kept"}],
        msg="$in with an empty array should match nothing, so its $nor keeps the document",
    ),
    CurrentOpStageTest(
        "empty_match_stage",
        stages=[{"$match": {}}, *_value_then("kept", {"v": "kept"})],
        expected=[{"v": "kept"}],
        msg="An empty $match stage should pass the $currentOp output to the next stage",
    ),
]

# Property [Rejected Filters On CurrentOp Output]: a $match after $currentOp
# rejects a filter the query language does not accept.
CURRENTOP_MATCH_ERROR_TESTS: list[CurrentOpStageTest] = [
    CurrentOpStageTest(
        "elemMatch_operator_then_field",
        stages=[{"$match": {"command.comment.v": {"$elemMatch": {"$gt": 1, "x": 2}}}}],
        error_code=BAD_VALUE_ERROR,
        msg="$elemMatch mixing an operator key and a field key should be rejected with BadValue",
    ),
    CurrentOpStageTest(
        "unknown_field_operator",
        stages=[{"$match": {"command.comment.v": {"$notAnOperator": 1}}}],
        error_code=BAD_VALUE_ERROR,
        msg="An unknown operator on a field should be rejected with BadValue",
    ),
    CurrentOpStageTest(
        "unknown_top_level_operator",
        stages=[{"$match": {"$notAnOperator": 1}}],
        error_code=BAD_VALUE_ERROR,
        msg="An unknown top-level operator should be rejected with BadValue",
    ),
    CurrentOpStageTest(
        "and_non_array_argument",
        stages=[{"$match": {"$and": 1}}],
        error_code=BAD_VALUE_ERROR,
        msg="$and with a non-array argument should be rejected with BadValue",
    ),
]

CURRENTOP_MATCH_TESTS = CURRENTOP_MATCH_SUCCESS_TESTS + CURRENTOP_MATCH_ERROR_TESTS


@pytest.mark.parametrize("test", pytest_params(CURRENTOP_MATCH_TESTS))
def test_stages_combination_currentOp_match(collection, test):
    """Test $match filter forms on the output of $currentOp."""
    command = {
        "aggregate": 1,
        "pipeline": [{"$currentOp": {}}, *test.stages],
        "cursor": {},
    }
    result = execute_admin_command(collection, command)
    assertResult(result, expected=test.expected, error_code=test.error_code, msg=test.msg)


# Property [Run-Time Errors On CurrentOp Output]: an expression in a stage
# after $currentOp that fails on the documents $currentOp produces returns that
# expression's error.
CURRENTOP_PROJECT_ERROR_TESTS: list[CurrentOpStageTest] = [
    CurrentOpStageTest(
        "project_toInt_of_op_fails_at_run_time",
        stages=[{"$limit": 1}, {"$project": {"_id": 0, "v": {"$toInt": "$op"}}}],
        error_code=CONVERSION_FAILURE_ERROR,
        msg="$toInt of the non-numeric op string of a $currentOp document should fail "
        "with ConversionFailure",
    ),
]


@pytest.mark.parametrize("test", pytest_params(CURRENTOP_PROJECT_ERROR_TESTS))
def test_stages_combination_currentOp_project(collection, test):
    """Test a $project expression that fails at run time on the output of $currentOp."""
    command = {
        "aggregate": 1,
        "pipeline": [{"$currentOp": {}}, *test.stages],
        "cursor": {},
    }
    result = execute_admin_command(collection, command)
    assertResult(result, expected=test.expected, error_code=test.error_code, msg=test.msg)
