"""
Tests for the inputs of $linearFill.

An input is a number, null or missing. Any other value gives error 14, wherever the document
sits: before the first point, inside a gap or after the last point. NaN and ±Infinity are
numbers.
"""

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

import pytest
from bson import Decimal128, Int64, ObjectId, Regex

from documentdb_tests.compatibility.tests.core.operator.window.linearFill.utils.linear_fill import (
    aggregate_command,
    linear_fill_pipeline,
    numbered,
    results,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import TYPE_MISMATCH_ERROR
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_case import BaseTestCase


def run_linear_fill(collection, docs: list[dict[str, Any]], **kwargs: Any) -> Any:
    """Insert the documents and run $linearFill over them (kwargs: see linear_fill_pipeline)."""
    collection.insert_many(docs)
    pipeline = linear_fill_pipeline(**kwargs)
    return execute_command(collection, aggregate_command(collection, pipeline))


@dataclass(frozen=True)
class InputTest(BaseTestCase):
    """Documents in sort order and the argument of the operator."""

    docs: list = field(default_factory=list)
    expression: Any = "$v"


INPUT_ERROR_TESTS: list[InputTest] = [
    # Property [Input Type]: every kind of value that is not a number, null or missing.
    InputTest(
        "string_point",
        docs=numbered(1, "a", 3),
        error_code=TYPE_MISMATCH_ERROR,
        msg="a string input is not a number",
    ),
    InputTest(
        "empty_string_point",
        docs=numbered(1, "", 3),
        error_code=TYPE_MISMATCH_ERROR,
        msg="an empty string input is not a number",
    ),
    InputTest(
        "bool_point",
        docs=numbered(1, True, 3),
        error_code=TYPE_MISMATCH_ERROR,
        msg="a bool input is not a number",
    ),
    InputTest(
        "date_point",
        docs=numbered(1, datetime(2024, 1, 1, tzinfo=timezone.utc), 3),
        error_code=TYPE_MISMATCH_ERROR,
        msg="a date input is not a number",
    ),
    InputTest(
        "array_point",
        docs=numbered(1, [1], 3),
        error_code=TYPE_MISMATCH_ERROR,
        msg="an array input is not a number",
    ),
    InputTest(
        "empty_array_point",
        docs=numbered(1, [], 3),
        error_code=TYPE_MISMATCH_ERROR,
        msg="an empty array input is not a number",
    ),
    InputTest(
        "object_point",
        docs=numbered(1, {"a": 1}, 3),
        error_code=TYPE_MISMATCH_ERROR,
        msg="an object input is not a number",
    ),
    InputTest(
        "objectid_point",
        docs=numbered(1, ObjectId("000000000000000000000001"), 3),
        error_code=TYPE_MISMATCH_ERROR,
        msg="an objectid input is not a number",
    ),
    InputTest(
        "regex_point",
        docs=numbered(1, Regex("a"), 3),
        error_code=TYPE_MISMATCH_ERROR,
        msg="a regex input is not a number",
    ),
    # Property [Every Document]: the check does not depend on where the document sits.
    InputTest(
        "before_the_first_point",
        docs=numbered("a", None, 3),
        error_code=TYPE_MISMATCH_ERROR,
        msg="a bad input before the first point fails",
    ),
    InputTest(
        "after_the_last_point",
        docs=numbered(1, None, 3, "a"),
        error_code=TYPE_MISMATCH_ERROR,
        msg="a bad input after the last point fails",
    ),
    InputTest(
        "after_a_long_run_of_nulls",
        docs=numbered(1, None, None, None, None, "a"),
        error_code=TYPE_MISMATCH_ERROR,
        msg="a bad input that ends a run of nulls fails",
    ),
    InputTest(
        "no_point_at_all",
        docs=numbered(None, "a"),
        error_code=TYPE_MISMATCH_ERROR,
        msg="a bad input fails even when no document could be filled",
    ),
    InputTest(
        "one_document",
        docs=numbered("a"),
        error_code=TYPE_MISMATCH_ERROR,
        msg="a bad input fails with one document",
    ),
    InputTest(
        "array_through_array_of_documents",
        docs=[
            {"_id": 1, "t": 1, "a": {"b": 1}},
            {"_id": 2, "t": 2, "a": [{"b": 1}, {"b": 2}]},
            {"_id": 3, "t": 3, "a": {"b": 3}},
        ],
        expression="$a.b",
        error_code=TYPE_MISMATCH_ERROR,
        msg="a path through an array of documents gives an array, which is not a number",
    ),
    InputTest(
        "constant_string",
        docs=numbered(1, None, 3),
        expression="a",
        error_code=TYPE_MISMATCH_ERROR,
        msg="a constant string is not a number",
    ),
    InputTest(
        "expression_gives_a_string",
        docs=numbered(1, None, 3),
        expression={"$toString": "$v"},
        error_code=TYPE_MISMATCH_ERROR,
        msg="an expression that gives a string is not a number",
    ),
]


@pytest.mark.parametrize("test", pytest_params(INPUT_ERROR_TESTS))
def test_linearFill_input_errors(collection, test):
    """Test $linearFill rejects an input that is not a number, null or missing."""
    result = run_linear_fill(collection, test.docs, expression=test.expression)
    assertResult(result, error_code=test.error_code, msg=test.msg)


# Property [Number Types]: every numeric type is an input, and a point keeps its type.
NUMBER_TYPE_TESTS: list[InputTest] = [
    InputTest(
        "int32",
        docs=numbered(1, None, 3),
        expected=results(1, 2.0, 3),
        msg="int32 inputs are numbers",
    ),
    InputTest(
        "int64",
        docs=numbered(Int64(1), None, Int64(3)),
        expected=results(Int64(1), 2.0, Int64(3)),
        msg="int64 inputs are numbers",
    ),
    InputTest(
        "double",
        docs=numbered(1.0, None, 3.0),
        expected=results(1.0, 2.0, 3.0),
        msg="double inputs are numbers",
    ),
    InputTest(
        "decimal128",
        docs=numbered(Decimal128("1"), None, Decimal128("3")),
        expected=results(Decimal128("1"), Decimal128("2"), Decimal128("3")),
        msg="decimal128 inputs are numbers",
    ),
    InputTest(
        "all_types_in_one_partition",
        docs=numbered(1, Int64(2), 3.0, Decimal128("4"), None),
        expected=results(1, Int64(2), 3.0, Decimal128("4"), None),
        msg="each point keeps its own type, whatever the types around it",
    ),
]


@pytest.mark.parametrize("test", pytest_params(NUMBER_TYPE_TESTS))
def test_linearFill_number_types(collection, test):
    """Test $linearFill accepts every numeric type and keeps the type of a point."""
    result = run_linear_fill(collection, test.docs, expression=test.expression)
    assertResult(result, expected=test.expected, msg=test.msg)
