"""
$median results.

Tests $median results, grouped by property: Scalar Input and Operand Value Classes.
"""

import datetime

import pytest
from bson import Binary, Code, Decimal128, Int64, MaxKey, MinKey, ObjectId, Regex, Timestamp

from documentdb_tests.compatibility.tests.core.operator.expressions.utils.expression_test_case import (  # noqa: E501
    ExpressionTestCase,
)
from documentdb_tests.compatibility.tests.core.operator.expressions.utils.utils import (
    assert_expression_result,
    execute_expression_with_insert,
)
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_constants import (
    DOUBLE_ZERO,
    FLOAT_INFINITY,
    FLOAT_NAN,
    FLOAT_NEGATIVE_INFINITY,
)

# Property [Scalar Input]: a scalar input is one value, and non-numeric input gives null.
MEDIAN_SCALAR_INPUT_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "numeric_scalar",
        expression={"$median": {"input": 5, "method": "approximate"}},
        expected=5.0,
        msg="Should return the double result for an int32 scalar",
    ),
    ExpressionTestCase(
        "string_scalar",
        expression={"$median": {"input": "a", "method": "approximate"}},
        expected=None,
        msg="Should return null for a string scalar",
    ),
    ExpressionTestCase(
        "mixed_array",
        expression={"$median": {"input": [1, "a", 3], "method": "approximate"}},
        expected=1.0,
        msg=(
            "Should return the double result for an array with a non-numeric element between "
            "numbers"
        ),
    ),
    ExpressionTestCase(
        "empty_array",
        expression={"$median": {"input": [], "method": "approximate"}},
        expected=None,
        msg="Should return null for an empty array",
    ),
]

# Property [Operand Value Classes]: each operand and result value class gives its result type and
# value.
MEDIAN_OPERAND_VALUE_CLASSES_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "array_of_int32_fields_gives_double",
        expression={"$median": {"input": ["$a", "$b", "$c"], "method": "approximate"}},
        doc={"a": 20, "b": 30, "c": 40},
        expected=30.0,
        msg="Should return the double result for an array of int32 field paths",
    ),
    ExpressionTestCase(
        "array_of_int32_gives_double",
        expression={"$median": {"input": [1, 12, 13, 14, 15], "method": "approximate"}},
        expected=13.0,
        msg="Should return the double result for an array of int32",
    ),
    ExpressionTestCase(
        "array_of_int32_fields_gives_double_zero",
        expression={"$median": {"input": ["$a", "$b", "$c"], "method": "approximate"}},
        doc={"a": -15, "b": 0, "c": 15},
        expected=DOUBLE_ZERO,
        msg="Should return 0.0 for an array of int32 field paths with a zero median",
    ),
    ExpressionTestCase(
        "array_of_string_boolean_null_fields_gives_null",
        expression={"$median": {"input": ["$a", "$b", "$c"], "method": "approximate"}},
        doc={"a": "uryyb", "b": True, "c": None},
        expected=None,
        msg="Should return null for an array of field paths holding string, boolean and null",
    ),
    ExpressionTestCase(
        "null_field_gives_null",
        expression={"$median": {"input": "$a", "method": "approximate"}},
        doc={"a": None},
        expected=None,
        msg="Should return null for a null field",
    ),
    ExpressionTestCase(
        "missing_field_gives_null",
        expression={"$median": {"input": "$a_absent", "method": "approximate"}},
        expected=None,
        msg="Should return null for a missing field",
    ),
    ExpressionTestCase(
        "array_of_nan_and_int32_gives_double",
        expression={"$median": {"input": [FLOAT_NAN, 1, 12], "method": "approximate"}},
        expected=1.0,
        msg="Should return the double result for an array of NaN and int32",
    ),
    ExpressionTestCase(
        "array_of_infinity_and_int32_gives_double",
        expression={"$median": {"input": [FLOAT_INFINITY, 1, 12], "method": "approximate"}},
        expected=12.0,
        msg="Should return the double result for an array of Infinity and int32",
    ),
    ExpressionTestCase(
        "array_of_negative_infinity_and_int32_gives_double",
        expression={
            "$median": {"input": [FLOAT_NEGATIVE_INFINITY, 1, 12], "method": "approximate"}
        },
        expected=1.0,
        msg="Should return the double result for an array of -Infinity and int32",
    ),
    ExpressionTestCase(
        "array_of_nan_gives_null",
        expression={"$median": {"input": [FLOAT_NAN, FLOAT_NAN], "method": "approximate"}},
        expected=None,
        msg="Should return null for an array of NaN only",
    ),
    ExpressionTestCase(
        "nan_scalar_gives_nan",
        expression={"$median": {"input": FLOAT_NAN, "method": "approximate"}},
        expected=pytest.approx(FLOAT_NAN, nan_ok=True),
        msg="Should return NaN for a NaN scalar",
    ),
    ExpressionTestCase(
        "decimal128_field_gives_double",
        expression={"$median": {"input": "$a", "method": "approximate"}},
        doc={"a": Decimal128("1.5")},
        expected=1.5,
        msg="Should return the double result for a Decimal128 field",
    ),
    ExpressionTestCase(
        "long_field_gives_double",
        expression={"$median": {"input": "$a", "method": "approximate"}},
        doc={"a": Int64(52)},
        expected=52.0,
        msg="Should return the double result for a long field",
    ),
    ExpressionTestCase(
        "array_of_decimal128_gives_double",
        expression={
            "$median": {
                "input": [Decimal128("10.5"), Decimal128("20.5"), Decimal128("30.5")],
                "method": "approximate",
            }
        },
        expected=20.5,
        msg="Should return the double result for an array of Decimal128",
    ),
    ExpressionTestCase(
        "array_of_int32_long_double_decimal128_gives_double",
        expression={
            "$median": {"input": [1, Int64(12), 3.0, Decimal128("4")], "method": "approximate"}
        },
        expected=3.0,
        msg="Should return the double result for an array of int32, long, double and Decimal128",
    ),
    ExpressionTestCase(
        "array_of_expression_and_fields_gives_double",
        expression={
            "$median": {"input": [{"$add": ["$a", 15]}, "$b", "$c"], "method": "approximate"}
        },
        doc={"a": 20, "b": 30, "c": 40},
        expected=35.0,
        msg="Should return the double result for an array of an expression and field paths",
    ),
    ExpressionTestCase(
        "array_of_three_zeros_and_three_sevens_gives_double_zero",
        expression={"$median": {"input": [0, 0, 0, 7, 7, 7], "method": "approximate"}},
        expected=DOUBLE_ZERO,
        msg="Should return 0.0 for an array of three zeros and three sevens",
    ),
    ExpressionTestCase(
        "array_of_two_zeros_and_three_sevens_gives_double",
        expression={"$median": {"input": [0, 0, 7, 7, 7], "method": "approximate"}},
        expected=7.0,
        msg="Should return the double result for an array of two zeros and three sevens",
    ),
]

# Property [Input Type]: a non-numeric input field gives null and a double field gives itself.
_INPUT_NULL_TYPE_VALUES = [
    ("date", datetime.datetime(2020, 1, 1)),
    ("objectid", ObjectId("000000000000000000000001")),
    ("bindata", Binary(b"ab")),
    ("regex", Regex("a")),
    ("javascript", Code("1")),
    ("timestamp", Timestamp(1, 1)),
    ("minkey", MinKey()),
    ("maxkey", MaxKey()),
    ("object", {"a": 1}),
]

MEDIAN_INPUT_TYPE_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "double_field_gives_double",
        expression={"$median": {"input": "$a", "method": "approximate"}},
        doc={"a": 1.5},
        expected=1.5,
        msg="Should return the double result for a double field",
    ),
] + [
    ExpressionTestCase(
        f"{name}_field_gives_null",
        expression={"$median": {"input": "$a", "method": "approximate"}},
        doc={"a": value},
        expected=None,
        msg=f"Should return null for a {name} field",
    )
    for name, value in _INPUT_NULL_TYPE_VALUES
]

MEDIAN_BASIC_TESTS = (
    MEDIAN_SCALAR_INPUT_BASIC_TESTS
    + MEDIAN_OPERAND_VALUE_CLASSES_BASIC_TESTS
    + MEDIAN_INPUT_TYPE_BASIC_TESTS
)


@pytest.mark.parametrize("test", pytest_params(MEDIAN_BASIC_TESTS))
def test_median_basic(collection, test):
    """Test $median results for literal and field-path arguments."""
    result = execute_expression_with_insert(collection, test.expression, test.doc)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
