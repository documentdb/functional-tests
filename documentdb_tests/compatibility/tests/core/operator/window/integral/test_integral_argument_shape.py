"""
Tests for the $integral argument, the sortBy it needs and its 'unit'.

The argument is a document with a required 'input' and an optional 'unit', each
once. The stage's sortBy is exactly one field, in either direction, and not a $meta
key. 'unit' is a time unit of a week or less. Each malformed case fails at parse
time.
"""

import pytest
from bson import Int64

from documentdb_tests.compatibility.tests.core.operator.window.integral.utils.integral import (
    UNSET,
    IntegralCase,
    at_seconds,
    integral_command,
    results,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.bson_helpers import build_raw_bson_doc
from documentdb_tests.framework.error_codes import (
    FAILED_TO_PARSE_ERROR,
    INTEGRAL_UNIT_NOT_FIXED_ERROR,
)
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

POINTS = [(0, 10), (10, 20), (20, 30)]
DATES = [(at_seconds(0), 10), (at_seconds(10), 20), (at_seconds(20), 30)]

ARGUMENT_TESTS: list[IntegralCase] = [
    IntegralCase(
        "string", points=POINTS, spec="$y", error_code=FAILED_TO_PARSE_ERROR, msg="not a document"
    ),
    IntegralCase(
        "number", points=POINTS, spec=5, error_code=FAILED_TO_PARSE_ERROR, msg="not a document"
    ),
    IntegralCase(
        "null", points=POINTS, spec=None, error_code=FAILED_TO_PARSE_ERROR, msg="not a document"
    ),
    IntegralCase(
        "array", points=POINTS, spec=[1], error_code=FAILED_TO_PARSE_ERROR, msg="not a document"
    ),
    IntegralCase(
        "empty", points=POINTS, spec={}, error_code=FAILED_TO_PARSE_ERROR, msg="'input' is required"
    ),
    IntegralCase(
        "unit_only",
        points=DATES,
        spec={"unit": "second"},
        error_code=FAILED_TO_PARSE_ERROR,
        msg="'input' is required",
    ),
    IntegralCase(
        "unknown_field",
        points=POINTS,
        spec={"input": "$y", "foo": 1},
        error_code=FAILED_TO_PARSE_ERROR,
        msg="a field other than input and unit",
    ),
    IntegralCase(
        "duplicate_unit",
        points=DATES,
        spec=build_raw_bson_doc([("input", "$y"), ("unit", "second"), ("unit", "second")]),
        error_code=FAILED_TO_PARSE_ERROR,
        msg="'unit' twice",
    ),
    IntegralCase(
        "window_not_document",
        points=POINTS,
        window=None,
        error_code=FAILED_TO_PARSE_ERROR,
        msg="a window that is not a document",
    ),
    IntegralCase(
        "key_next_to_operator",
        points=POINTS,
        output_extra={"foo": 1},
        error_code=FAILED_TO_PARSE_ERROR,
        msg="a key next to $integral",
    ),
    IntegralCase(
        "no_sort_by",
        points=POINTS,
        sort_by=UNSET,
        error_code=FAILED_TO_PARSE_ERROR,
        msg="a sortBy is required",
    ),
    IntegralCase(
        "sort_by_null",
        points=POINTS,
        sort_by=None,
        error_code=FAILED_TO_PARSE_ERROR,
        msg="a null sortBy is no sortBy",
    ),
    IntegralCase(
        "sort_by_empty",
        points=POINTS,
        sort_by={},
        error_code=FAILED_TO_PARSE_ERROR,
        msg="an empty sortBy names no field",
    ),
    IntegralCase(
        "sort_by_two_fields",
        points=POINTS,
        sort_by={"x": 1, "_id": 1},
        error_code=FAILED_TO_PARSE_ERROR,
        msg="a sortBy of two fields",
    ),
    IntegralCase(
        "sort_by_meta",
        points=POINTS,
        sort_by={"s": {"$meta": "textScore"}},
        error_code=FAILED_TO_PARSE_ERROR,
        msg="a $meta key is not a field",
    ),
    IntegralCase(
        "unit_month",
        points=DATES,
        spec={"input": "$y", "unit": "month"},
        error_code=INTEGRAL_UNIT_NOT_FIXED_ERROR,
        msg="a month has no fixed length",
    ),
    IntegralCase(
        "unit_quarter",
        points=DATES,
        spec={"input": "$y", "unit": "quarter"},
        error_code=INTEGRAL_UNIT_NOT_FIXED_ERROR,
        msg="a quarter has no fixed length",
    ),
    IntegralCase(
        "unit_year",
        points=DATES,
        spec={"input": "$y", "unit": "year"},
        error_code=INTEGRAL_UNIT_NOT_FIXED_ERROR,
        msg="a year has no fixed length",
    ),
    IntegralCase(
        "unit_upper_case",
        points=DATES,
        spec={"input": "$y", "unit": "SECOND"},
        error_code=FAILED_TO_PARSE_ERROR,
        msg="unit names are case-sensitive",
    ),
    IntegralCase(
        "unit_empty_string",
        points=DATES,
        spec={"input": "$y", "unit": ""},
        error_code=FAILED_TO_PARSE_ERROR,
        msg="an empty unit",
    ),
    IntegralCase(
        "unit_other_string",
        points=DATES,
        spec={"input": "$y", "unit": "fortnight"},
        error_code=FAILED_TO_PARSE_ERROR,
        msg="not a time unit",
    ),
    IntegralCase(
        "unit_number",
        points=DATES,
        spec={"input": "$y", "unit": 5},
        error_code=FAILED_TO_PARSE_ERROR,
        msg="a unit that is not a string",
    ),
    IntegralCase(
        "unit_null",
        points=DATES,
        spec={"input": "$y", "unit": None},
        error_code=FAILED_TO_PARSE_ERROR,
        msg="a null unit",
    ),
    IntegralCase(
        "unit_document",
        points=DATES,
        spec={"input": "$y", "unit": {}},
        error_code=FAILED_TO_PARSE_ERROR,
        msg="a document unit",
    ),
    # A string with an embedded NUL byte is not "second": error 9.
    IntegralCase(
        "unit_embedded_nul",
        points=DATES,
        spec={"input": "$y", "unit": "second\x00x"},
        error_code=FAILED_TO_PARSE_ERROR,
        msg="a unit name with an embedded NUL is not a time unit",
    ),
    IntegralCase(
        "unit_trailing_nul",
        points=DATES,
        spec={"input": "$y", "unit": "week\x00"},
        error_code=FAILED_TO_PARSE_ERROR,
        msg="a unit name with a trailing NUL is not a time unit",
    ),
]

# Two points one week apart, y 1 and 1: the area is 604,800,000 ms, so the result is
# 604800000 / <length of the unit>, a double.
WEEK_POINTS = [(at_seconds(0), 1), (at_seconds(604800), 1)]

UNIT_TESTS: list[IntegralCase] = [
    IntegralCase(
        "unit_week",
        points=WEEK_POINTS,
        spec={"input": "$y", "unit": "week"},
        expected=results(1.0, 1.0),
        msg="a week is 604,800,000 ms",
    ),
    IntegralCase(
        "unit_day",
        points=WEEK_POINTS,
        spec={"input": "$y", "unit": "day"},
        expected=results(7.0, 7.0),
        msg="a day is 86,400,000 ms",
    ),
    IntegralCase(
        "unit_hour",
        points=WEEK_POINTS,
        spec={"input": "$y", "unit": "hour"},
        expected=results(168.0, 168.0),
        msg="an hour is 3,600,000 ms",
    ),
    IntegralCase(
        "unit_minute",
        points=WEEK_POINTS,
        spec={"input": "$y", "unit": "minute"},
        expected=results(10080.0, 10080.0),
        msg="a minute is 60,000 ms",
    ),
    IntegralCase(
        "unit_second",
        points=WEEK_POINTS,
        spec={"input": "$y", "unit": "second"},
        expected=results(604800.0, 604800.0),
        msg="a second is 1,000 ms",
    ),
    IntegralCase(
        "unit_millisecond",
        points=WEEK_POINTS,
        spec={"input": "$y", "unit": "millisecond"},
        expected=results(604800000.0, 604800000.0),
        msg="a millisecond is 1 ms",
    ),
    # A descending sortBy: x falls, each width is negative, and the result is the
    # negative of the ascending one. Row 3 (x 20) is first: its frame holds one point.
    IntegralCase(
        "sort_by_descending",
        points=POINTS,
        sort_by={"x": -1},
        window={"documents": ["unbounded", "current"]},
        expected=results(-400.0, -250.0, 0),
        msg="a descending sortBy is valid and gives negative widths",
    ),
    IntegralCase(
        "sort_by_descending_long",
        points=[(Int64(0), 10), (Int64(10), 20), (Int64(20), 30)],
        sort_by={"x": -1},
        expected=results(-400.0, -400.0, -400.0),
        msg="the whole partition, descending",
    ),
]


@pytest.mark.parametrize("test", pytest_params(ARGUMENT_TESTS + UNIT_TESTS))
def test_integral_argument_shape(collection, test):
    """Test the argument, the sortBy and the unit of $integral."""
    result = execute_command(collection, integral_command(collection, test))
    assertResult(result, expected=test.expected, error_code=test.error_code, msg=test.msg)
