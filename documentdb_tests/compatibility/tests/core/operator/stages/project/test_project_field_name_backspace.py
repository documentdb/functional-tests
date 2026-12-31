"""Tests for $project with field names that hold a backspace character."""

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

BACKSPACE_NAME = "a\bb"

# Property [Backspace In Field Names]: a field name holding a backspace
# character comes back unchanged, whether it names a computed field, an
# included stored field, or a key of an object expression.
PROJECT_BACKSPACE_TESTS: list[StageTestCase] = [
    StageTestCase(
        "computed_field_name_with_backspace",
        docs=[{"_id": 1, "x": 5}],
        pipeline=[{"$project": {"_id": 0, BACKSPACE_NAME: {"$add": ["$x", 1]}}}],
        expected=[{BACKSPACE_NAME: 6}],
        msg="$project should return a computed field whose name holds a backspace unchanged",
    ),
    StageTestCase(
        "stored_field_name_with_backspace_included",
        docs=[{"_id": 1, "x": 5, BACKSPACE_NAME: "kept"}],
        pipeline=[{"$project": {"_id": 0, BACKSPACE_NAME: 1}}],
        expected=[{BACKSPACE_NAME: "kept"}],
        msg="$project should include a stored field whose name holds a backspace",
    ),
    StageTestCase(
        "literal_object_key_with_backspace",
        docs=[{"_id": 1, "x": 5}],
        pipeline=[{"$project": {"_id": 0, "o": {"$literal": {BACKSPACE_NAME: 1}}}}],
        expected=[{"o": {BACKSPACE_NAME: 1}}],
        msg="$project should return a $literal object key holding a backspace unchanged",
    ),
    StageTestCase(
        "expression_object_key_with_backspace",
        docs=[{"_id": 1, "x": 5}],
        pipeline=[{"$project": {"_id": 0, "o": {BACKSPACE_NAME: "$x"}}}],
        expected=[{"o": {BACKSPACE_NAME: 5}}],
        msg="$project should return an object expression key holding a backspace unchanged",
    ),
]


@pytest.mark.aggregate
@pytest.mark.parametrize("test_case", pytest_params(PROJECT_BACKSPACE_TESTS))
def test_project_field_name_backspace(collection: Any, test_case: StageTestCase) -> None:
    """Test $project field names holding a backspace character."""
    populate_collection(collection, test_case)
    result = execute_command(
        collection,
        {"aggregate": collection.name, "pipeline": test_case.pipeline, "cursor": {}},
    )
    assertResult(
        result,
        expected=test_case.expected,
        error_code=test_case.error_code,
        msg=test_case.msg,
    )
