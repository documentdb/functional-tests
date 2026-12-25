"""
Tests for the $integral point check.

y must be a number. Without 'unit' x must be a number; with 'unit' x must be a date.
A bad point fails the query when a computed frame holds it, with the code of the
first row that fits: 5423900 (y not a number, or x neither a number nor a date),
5423901 (x a number next to 'unit'), 5423902 (x a date without 'unit'). A bad point
in no computed frame does not fail the query.
"""

from datetime import datetime, timezone

import pytest
from bson import Binary, ObjectId, Regex, Timestamp

from documentdb_tests.compatibility.tests.core.operator.window.integral.utils.integral import (
    MISSING,
    IntegralCase,
    at_seconds,
    integral_command,
    results,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import (
    INTEGRAL_DATE_WITHOUT_UNIT_ERROR,
    INTEGRAL_NON_NUMERIC_POINT_ERROR,
    INTEGRAL_NUMBER_WITH_UNIT_ERROR,
)
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

DATE = datetime(2024, 1, 1, tzinfo=timezone.utc)
UNIT = {"input": "$y", "unit": "second"}


def _bad_y(value, **kwargs):
    """The arguments of a case whose middle point has the y `value`."""
    return dict(
        points=[(0, 1), (1, value), (2, 3)],
        error_code=INTEGRAL_NON_NUMERIC_POINT_ERROR,
        msg="y must be a number",
        **kwargs,
    )


def _bad_x(value):
    """The arguments of a case whose second point has the x `value`."""
    return dict(
        points=[(0, 1), (value, 2)],
        error_code=INTEGRAL_NON_NUMERIC_POINT_ERROR,
        msg="x must be a number or a date",
    )


POINT_ERROR_TESTS: list[IntegralCase] = [
    IntegralCase("y_null", **_bad_y(None)),
    IntegralCase("y_missing", **_bad_y(MISSING)),
    IntegralCase("y_string", **_bad_y("a")),
    IntegralCase("y_bool", **_bad_y(True)),
    IntegralCase("y_date", **_bad_y(DATE)),
    IntegralCase("y_array", **_bad_y([1])),
    IntegralCase("y_object", **_bad_y({"a": 1})),
    IntegralCase("y_object_id", **_bad_y(ObjectId("000000000000000000000001"))),
    IntegralCase("y_binary", **_bad_y(Binary(b"\x01"))),
    IntegralCase("y_regex", **_bad_y(Regex("a"))),
    IntegralCase("y_bad_in_sliding_frame", **_bad_y("a", window={"documents": [-1, 0]})),
    IntegralCase("y_bad_in_range_frame", **_bad_y("a", window={"range": [-1, 0]})),
    IntegralCase(
        "y_bad_first",
        points=[(0, "a"), (1, 2)],
        error_code=INTEGRAL_NON_NUMERIC_POINT_ERROR,
        msg="a bad first point fails too",
    ),
    IntegralCase("x_string", **_bad_x("a")),
    IntegralCase("x_null", **_bad_x(None)),
    IntegralCase("x_missing", **_bad_x(MISSING)),
    IntegralCase("x_bool", **_bad_x(True)),
    IntegralCase("x_timestamp", **_bad_x(Timestamp(1, 1))),
    IntegralCase("x_object_id", **_bad_x(ObjectId("000000000000000000000001"))),
    IntegralCase("x_array", **_bad_x([1])),
    IntegralCase("x_empty_array", **_bad_x([])),
    IntegralCase(
        "x_number_with_unit",
        points=[(0, 1), (1, 2)],
        spec=UNIT,
        error_code=INTEGRAL_NUMBER_WITH_UNIT_ERROR,
        msg="'unit' needs a date x",
    ),
    IntegralCase(
        "x_date_without_unit",
        points=[(at_seconds(0), 1), (at_seconds(1), 2)],
        error_code=INTEGRAL_DATE_WITHOUT_UNIT_ERROR,
        msg="a date x needs 'unit'",
    ),
    # The rows go top down: a null x next to 'unit' is not a number or a date (5423900),
    # before the unit check.
    IntegralCase(
        "x_null_with_unit",
        points=[(at_seconds(0), 1), (None, 2)],
        spec=UNIT,
        error_code=INTEGRAL_NON_NUMERIC_POINT_ERROR,
        msg="the first row that fits gives the error",
    ),
    # A bad y and a date x without 'unit' in one point: the y row comes first.
    IntegralCase(
        "y_string_and_date_x",
        points=[(at_seconds(0), "a")],
        error_code=INTEGRAL_NON_NUMERIC_POINT_ERROR,
        msg="the y check comes before the x checks",
    ),
    # A bad y in no computed frame: the frame [1, 1] of each row holds the next
    # document, and no row's frame holds the first one.
    IntegralCase(
        "bad_point_outside_frames",
        points=[(0, "a"), (1, 1)],
        window={"documents": [1, 1]},
        expected=results(0, None),
        msg="a point no frame holds does not fail the query",
    ),
]


@pytest.mark.parametrize("test", pytest_params(POINT_ERROR_TESTS))
def test_integral_point_errors(collection, test):
    """Test the point check of $integral."""
    result = execute_command(collection, integral_command(collection, test))
    assertResult(result, expected=test.expected, error_code=test.error_code, msg=test.msg)
