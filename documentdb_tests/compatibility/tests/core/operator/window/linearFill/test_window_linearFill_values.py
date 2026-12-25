"""
Tests for the values $linearFill gives.

A document with a non-null input keeps that input and its type. A document with a null or
missing input and a point on each side gets y1 + ((y2 - y1) / (x2 - x1)) * (x - x1), with the
steps and result types of $subtract, $divide, $multiply and $add: a double, or a decimal128
when any of y1, y2, x1, x2 or x is a decimal128. A document with no point before it or none
after it gets null. The output field is present in every document.
"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Any

import pytest
from bson import Decimal128, Int64

from documentdb_tests.compatibility.tests.core.operator.window.linearFill.utils.linear_fill import (
    MISSING,
    aggregate_command,
    linear_fill_pipeline,
    numbered,
    results,
    rows,
)
from documentdb_tests.framework.assertions import assertResult, mark_nan_types
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_case import BaseTestCase
from documentdb_tests.framework.test_constants import (
    FLOAT_INFINITY,
    FLOAT_NAN,
    FLOAT_NEGATIVE_INFINITY,
)

EPOCH = datetime(2024, 1, 1, tzinfo=timezone.utc)


def run_linear_fill(collection, docs: list[dict[str, Any]], **kwargs: Any) -> Any:
    """Insert the documents and run $linearFill over them (kwargs: see linear_fill_pipeline)."""
    collection.insert_many(docs)
    pipeline = linear_fill_pipeline(**kwargs)
    return execute_command(collection, aggregate_command(collection, pipeline))


def at_ms(ms: int) -> datetime:
    """A date `ms` milliseconds after EPOCH."""
    return EPOCH + timedelta(milliseconds=ms)


@dataclass(frozen=True)
class ValueTest(BaseTestCase):
    """Documents in sort order, the argument of the operator, and the output of each."""

    docs: list = field(default_factory=list)
    expression: Any = "$v"


VALUE_TESTS: list[ValueTest] = [
    # Property [Example]: the example table in the $linearFill documentation.
    ValueTest(
        "spec_example",
        docs=rows((1, 500), (2, MISSING), (4, 515), (5, MISSING)),
        expected=results(500, 505.0, 515, None),
        msg="a gap between two points is filled, and a trailing gap is null",
    ),
    # Property [Result Type]: int inputs give a double, and a point keeps its type.
    ValueTest(
        "int32_midpoint",
        docs=numbered(10, None, 20),
        expected=results(10, 15.0, 20),
        msg="int32 inputs give a double and the points stay int32",
    ),
    ValueTest(
        "int32_fraction",
        docs=numbered(10, None, 21),
        expected=results(10, 15.5, 21),
        msg="the filled value is not rounded to an integer",
    ),
    ValueTest(
        "int64",
        docs=numbered(Int64(10), None, Int64(20)),
        expected=results(Int64(10), 15.0, Int64(20)),
        msg="int64 inputs give a double and the points stay int64",
    ),
    ValueTest(
        "double",
        docs=numbered(1.5, None, 2.5),
        expected=results(1.5, 2.0, 2.5),
        msg="double inputs give a double",
    ),
    ValueTest(
        "int_and_double",
        docs=numbered(10, None, 2.5),
        expected=results(10, 6.25, 2.5),
        msg="an int and a double input give a double",
    ),
    ValueTest(
        "decimal128",
        docs=numbered(Decimal128("1"), None, Decimal128("3")),
        expected=results(Decimal128("1"), Decimal128("2"), Decimal128("3")),
        msg="decimal128 inputs give a decimal128 and the points stay decimal128",
    ),
    ValueTest(
        "decimal128_rounds_at_each_step",
        docs=rows((0, Decimal128("0")), (1, None), (3, Decimal128("1"))),
        expected=results(
            Decimal128("0"), Decimal128("0.3333333333333333333333333333333333"), Decimal128("1")
        ),
        msg="the slope is rounded to 34 digits, as $divide rounds it",
    ),
    ValueTest(
        "decimal128_sort_value",
        docs=rows((Decimal128("1"), 10), (Decimal128("2"), None), (Decimal128("3"), 20)),
        expected=results(10, Decimal128("15"), 20),
        msg="a decimal128 x makes the filled value a decimal128",
    ),
    ValueTest(
        "double_sort_value",
        docs=rows((0.5, 10), (1.0, None), (1.5, 20)),
        expected=results(10, 15.0, 20),
        msg="a double x gives a double",
    ),
    ValueTest(
        "int64_sort_value",
        docs=rows((Int64(1), 10), (Int64(2), None), (Int64(3), 20)),
        expected=results(10, 15.0, 20),
        msg="an int64 x gives a double",
    ),
    ValueTest(
        "date_sort_value",
        docs=rows((at_ms(0), 10), (at_ms(1), None), (at_ms(4), 18)),
        expected=results(10, 12.0, 18),
        msg="a date x is its value in milliseconds: slope 8 / 4 at x - x1 = 1",
    ),
    # Property [Slope]: the value follows x, not the position of the document.
    ValueTest(
        "uneven_sort_values",
        docs=rows((1, 10), (2, None), (4, 40)),
        expected=results(10, 20.0, 40),
        msg="the filled value follows x: one third of the way from 10 to 40 is 20",
    ),
    ValueTest(
        "negative_slope",
        docs=numbered(20, None, 10),
        expected=results(20, 15.0, 10),
        msg="a falling line is filled",
    ),
    ValueTest(
        "flat_line",
        docs=numbered(5.0, None, 5.0),
        expected=results(5.0, 5.0, 5.0),
        msg="equal points give that value",
    ),
    ValueTest(
        "negative_sort_values",
        docs=rows((-3, 0), (-2, None), (-1, 4)),
        expected=results(0, 2.0, 4),
        msg="negative x work as positive x",
    ),
    ValueTest(
        "mixed_point_types",
        docs=numbered(1, None, Int64(5), None, 7.0),
        expected=results(1, 3.0, Int64(5), 6.0, 7.0),
        msg="each point keeps its own type, and each fill follows the points around it",
    ),
    # Property [Runs]: a run of nulls is filled by the two points around it.
    ValueTest(
        "run_of_nulls",
        docs=numbered(0, None, None, None, 4),
        expected=results(0, 1.0, 2.0, 3.0, 4),
        msg="every document of a run gets its own value on the line",
    ),
    ValueTest(
        "run_with_uneven_sort_values",
        docs=rows((0, 0), (1, None), (2, None), (10, 10)),
        expected=results(0, 1.0, 2.0, 10),
        msg="a run is filled along x",
    ),
    ValueTest(
        "two_runs",
        docs=numbered(1, None, 3, None, 5),
        expected=results(1, 2.0, 3, 4.0, 5),
        msg="each run uses the points next to it",
    ),
    ValueTest(
        "missing_and_null_in_one_run",
        docs=numbered(0, None, MISSING, None, 4),
        expected=results(0, 1.0, 2.0, 3.0, 4),
        msg="null and missing inputs make one run",
    ),
    # Property [No Extrapolation]: no point on one side gives null.
    ValueTest(
        "leading_nulls",
        docs=numbered(None, None, 5, None, 7),
        expected=results(None, None, 5, 6.0, 7),
        msg="a document with no point before it gets null",
    ),
    ValueTest(
        "trailing_nulls",
        docs=numbered(1, None, 3, None, None),
        expected=results(1, 2.0, 3, None, None),
        msg="a document with no point after it gets null",
    ),
    ValueTest(
        "missing_at_both_ends",
        docs=numbered(MISSING, 5, MISSING),
        expected=results(None, 5, None),
        msg="a missing input gives null, so the output field is present",
    ),
    ValueTest(
        "all_null",
        docs=numbered(None, None, None),
        expected=results(None, None, None),
        msg="no point gives null everywhere",
    ),
    ValueTest(
        "all_missing",
        docs=numbered(MISSING, MISSING),
        expected=results(None, None),
        msg="no point gives null everywhere, for a missing input too",
    ),
    ValueTest(
        "one_document_null",
        docs=numbered(None),
        expected=results(None),
        msg="a lone null input gives null",
    ),
    ValueTest(
        "one_document_point",
        docs=numbered(7),
        expected=results(7),
        msg="a lone point keeps its value",
    ),
    ValueTest(
        "one_point_among_nulls",
        docs=numbered(None, 7, None),
        expected=results(None, 7, None),
        msg="one point fills nothing",
    ),
    # Property [Argument]: the input is the value of the expression, for each document.
    ValueTest(
        "constant_number",
        docs=numbered(None, 1, None),
        expression=5,
        expected=results(5, 5, 5),
        msg="a constant that is not null is every document's input, so each is a point",
    ),
    ValueTest(
        "constant_null",
        docs=numbered(1, 2, 3),
        expression=None,
        expected=results(None, None, None),
        msg="a constant null gives null",
    ),
    ValueTest(
        "computed_input",
        docs=numbered(10, None, 20),
        expression={"$multiply": ["$v", 2]},
        expected=results(20, 30.0, 40),
        msg="the input is the value of the expression: null times 2 is null, and is filled",
    ),
    ValueTest(
        "computed_null_input",
        docs=numbered(1, 2, 3),
        expression={"$cond": [{"$eq": ["$t", 2]}, None, "$v"]},
        expected=results(1, 2.0, 3),
        msg="an expression that gives null at one document is filled there",
    ),
    ValueTest(
        "nested_path",
        docs=[
            {"_id": 1, "t": 1, "a": {"b": 1}},
            {"_id": 2, "t": 2, "a": {}},
            {"_id": 3, "t": 3, "a": {"b": 5}},
        ],
        expression="$a.b",
        expected=results(1, 3.0, 5),
        msg="a dotted input path is read from the document",
    ),
    # Property [Special Values]: NaN and ±Infinity are numbers. The steps follow IEEE 754.
    ValueTest(
        "nan_input_point",
        docs=numbered(FLOAT_NAN, 1, None, 3),
        expected=results(FLOAT_NAN, 1, 2.0, 3),
        msg="a NaN point keeps its value, and does not change the fill between other points",
    ),
    ValueTest(
        "nan_input_fills_nan",
        docs=numbered(FLOAT_NAN, None, 3),
        expected=results(FLOAT_NAN, FLOAT_NAN, 3),
        msg="a NaN point makes the gap NaN",
    ),
    ValueTest(
        "infinite_input_point",
        docs=numbered(FLOAT_INFINITY, None, 3),
        expected=results(FLOAT_INFINITY, FLOAT_NAN, 3),
        msg="Infinity + (-Infinity) is NaN, and the point keeps Infinity",
    ),
    ValueTest(
        "step_overflows",
        docs=numbered(1e308, None, -1e308),
        expected=results(1e308, FLOAT_NEGATIVE_INFINITY, -1e308),
        msg="y2 - y1 overflows to -Infinity, as $subtract does, and the line is -Infinity",
    ),
    ValueTest(
        "infinite_distance_before",
        docs=rows((FLOAT_NEGATIVE_INFINITY, 1), (0, None), (2, 3)),
        expected=results(1, FLOAT_NAN, 3),
        msg="x - x1 is Infinity and the slope is 0: 0 * Infinity is NaN",
    ),
    ValueTest(
        "infinite_distance_after",
        docs=rows((1, 1), (2, None), (FLOAT_INFINITY, 3)),
        expected=results(1, 1.0, 3),
        msg="a slope of 0 gives the left point's value",
    ),
    ValueTest(
        "nan_sort_value_has_no_left_point",
        docs=rows((FLOAT_NAN, None), (1, 1), (2, 2)),
        expected=results(None, 1, 2),
        msg="NaN sorts first, so its document has no left point and gets null",
    ),
    ValueTest(
        "infinite_sort_value_has_no_right_point",
        docs=rows((1, 1), (2, 2), (FLOAT_INFINITY, None)),
        expected=results(1, 2, None),
        msg="Infinity sorts last, so its document has no right point and gets null",
    ),
]


@pytest.mark.parametrize("test", pytest_params(VALUE_TESTS))
def test_linearFill_values(collection, test):
    """Test the value and the type of each output of $linearFill."""
    result = run_linear_fill(collection, test.docs, expression=test.expression)
    assertResult(
        result,
        expected=mark_nan_types(test.expected),
        transform=mark_nan_types,
        msg=test.msg,
    )
