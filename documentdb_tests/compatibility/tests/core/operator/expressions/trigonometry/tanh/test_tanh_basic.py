"""
$tanh results.

Tests $tanh results, grouped by property: Numeric Types, Zero and Sign, Null and
Missing, Non-Finite, Precision Boundaries and Expression Types.
"""

import pytest
from bson import Decimal128, Int64

from documentdb_tests.compatibility.tests.core.operator.expressions.utils.expression_test_case import (  # noqa: E501
    ExpressionTestCase,
)
from documentdb_tests.compatibility.tests.core.operator.expressions.utils.utils import (
    assert_expression_result,
    execute_expression_with_insert,
)
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_constants import (
    DECIMAL128_HALF,
    DECIMAL128_INFINITY,
    DECIMAL128_MAX,
    DECIMAL128_MAX_NEGATIVE,
    DECIMAL128_MIN,
    DECIMAL128_MIN_POSITIVE,
    DECIMAL128_NAN,
    DECIMAL128_NEGATIVE_INFINITY,
    DECIMAL128_NEGATIVE_ZERO,
    DECIMAL128_ZERO,
    DOUBLE_HALF,
    DOUBLE_MAX,
    DOUBLE_MIN_SUBNORMAL,
    DOUBLE_NEGATIVE_ZERO,
    DOUBLE_ZERO,
    FLOAT_INFINITY,
    FLOAT_NAN,
    FLOAT_NEGATIVE_INFINITY,
    MISSING,
)

# Property [Numeric Types]: each numeric input type returns the operator's result type.
TANH_NUMERIC_TYPES_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "int_one",
        expression={"$tanh": 1},
        expected=0.7615941559557649,
        msg="Should return the double result for an int input",
    ),
    ExpressionTestCase(
        "long_one",
        expression={"$tanh": Int64(1)},
        expected=0.7615941559557649,
        msg="Should return the double result for a long input",
    ),
    ExpressionTestCase(
        "double_half",
        expression={"$tanh": DOUBLE_HALF},
        expected=0.46211715726000974,
        msg="Should return the double result for a double input",
    ),
    ExpressionTestCase(
        "double_two",
        expression={"$tanh": 2.0},
        expected=0.9640275800758169,
        msg="Should return the double result for a double input of 2",
    ),
    ExpressionTestCase(
        "decimal128_half",
        expression={"$tanh": DECIMAL128_HALF},
        expected=Decimal128("0.4621171572600097585023184836436726"),
        msg="Should return the Decimal128 result for a Decimal128 input",
    ),
    ExpressionTestCase(
        "decimal128_negative_two",
        expression={"$tanh": Decimal128("-2")},
        expected=Decimal128("-0.9640275800758168839464137241009232"),
        msg="Should return the Decimal128 result for a Decimal128 input of -2",
    ),
]

# Property [Zero and Sign]: positive and negative zero inputs, as double and Decimal128.
TANH_ZERO_AND_SIGN_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "double_zero",
        expression={"$tanh": DOUBLE_ZERO},
        expected=DOUBLE_ZERO,
        msg="Should return 0.0 for a double zero",
    ),
    ExpressionTestCase(
        "negative_zero",
        expression={"$tanh": DOUBLE_NEGATIVE_ZERO},
        expected=DOUBLE_NEGATIVE_ZERO,
        msg="Should return -0.0 for -0.0",
    ),
    ExpressionTestCase(
        "decimal128_zero",
        expression={"$tanh": DECIMAL128_ZERO},
        expected=DECIMAL128_ZERO,
        msg="Should return a Decimal128 zero for Decimal128 zero",
    ),
    ExpressionTestCase(
        "decimal128_negative_zero",
        expression={"$tanh": DECIMAL128_NEGATIVE_ZERO},
        expected=DECIMAL128_NEGATIVE_ZERO,
        msg="Should return a Decimal128 zero for Decimal128 -0",
    ),
]

# Property [Null and Missing]: a null or missing input returns null.
TANH_NULL_AND_MISSING_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "null",
        expression={"$tanh": None},
        expected=None,
        msg="Should return null for null input",
    ),
    ExpressionTestCase(
        "missing",
        expression={"$tanh": MISSING},
        expected=None,
        msg="Should return null for a missing field",
    ),
]

# Property [Non-Finite]: non-finite inputs.
TANH_NON_FINITE_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "double_nan",
        expression={"$tanh": FLOAT_NAN},
        expected=pytest.approx(FLOAT_NAN, nan_ok=True),
        msg="Should return NaN for double NaN",
    ),
    ExpressionTestCase(
        "decimal128_nan",
        expression={"$tanh": DECIMAL128_NAN},
        expected=DECIMAL128_NAN,
        msg="Should return Decimal128 NaN for Decimal128 NaN",
    ),
    ExpressionTestCase(
        "double_infinity",
        expression={"$tanh": FLOAT_INFINITY},
        expected=1.0,
        msg="Should return the double result for double Infinity",
    ),
    ExpressionTestCase(
        "double_negative_infinity",
        expression={"$tanh": FLOAT_NEGATIVE_INFINITY},
        expected=-1.0,
        msg="Should return the double result for double -Infinity",
    ),
    ExpressionTestCase(
        "decimal128_infinity",
        expression={"$tanh": DECIMAL128_INFINITY},
        expected=Decimal128("1"),
        msg="Should return the Decimal128 result for Decimal128 Infinity",
    ),
    ExpressionTestCase(
        "decimal128_negative_infinity",
        expression={"$tanh": DECIMAL128_NEGATIVE_INFINITY},
        expected=Decimal128("-1"),
        msg="Should return the Decimal128 result for Decimal128 -Infinity",
    ),
    ExpressionTestCase(
        "double_infinity_field",
        expression={"$tanh": "$v"},
        doc={"v": FLOAT_INFINITY},
        expected=1.0,
        msg="Should return the double result for double Infinity read from a field",
    ),
    ExpressionTestCase(
        "decimal128_infinity_field",
        expression={"$tanh": "$v"},
        doc={"v": DECIMAL128_INFINITY},
        expected=Decimal128("1"),
        msg="Should return the Decimal128 result for Decimal128 Infinity read from a field",
    ),
]

# Property [Precision Boundaries]: inputs at the double and Decimal128 representable limits.
TANH_PRECISION_BOUNDARIES_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "double_max",
        expression={"$tanh": DOUBLE_MAX},
        expected=1.0,
        msg="Should return the double result for the largest double",
    ),
    ExpressionTestCase(
        "double_min_subnormal",
        expression={"$tanh": DOUBLE_MIN_SUBNORMAL},
        expected=5e-324,
        msg="Should return the double result for the smallest subnormal double",
    ),
    ExpressionTestCase(
        "decimal128_max",
        expression={"$tanh": DECIMAL128_MAX},
        expected=Decimal128("1"),
        msg="Should return the Decimal128 result for the largest Decimal128",
    ),
    ExpressionTestCase(
        "decimal128_min",
        expression={"$tanh": DECIMAL128_MIN},
        expected=Decimal128("-1"),
        msg="Should return the Decimal128 result for the most negative Decimal128",
    ),
    ExpressionTestCase(
        "decimal128_min_positive",
        expression={"$tanh": DECIMAL128_MIN_POSITIVE},
        expected=Decimal128("1E-6176"),
        msg="Should return the Decimal128 result for the smallest positive Decimal128",
    ),
    ExpressionTestCase(
        "decimal128_max_negative",
        expression={"$tanh": DECIMAL128_MAX_NEGATIVE},
        expected=Decimal128("-1E-6176"),
        msg="Should return the Decimal128 result for the negative Decimal128 closest to zero",
    ),
]

# Property [Expression Types]: field paths, self-nesting, object and array expressions as input.
TANH_EXPRESSION_TYPES_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "field_input",
        expression={"$tanh": "$v"},
        doc={"v": DOUBLE_HALF},
        expected=0.46211715726000974,
        msg="Should return the double result for a value read from a field",
    ),
    ExpressionTestCase(
        "nested_expression",
        expression={"$tanh": {"$tanh": DOUBLE_HALF}},
        expected=0.4318081805950961,
        msg="Should return the double result for the operator nested in itself",
    ),
    ExpressionTestCase(
        "single_element_array",
        expression={"$tanh": [DOUBLE_HALF]},
        expected=0.46211715726000974,
        msg="Should return the double result for a single-element argument array",
    ),
]

TANH_BASIC_TESTS = (
    TANH_NUMERIC_TYPES_BASIC_TESTS
    + TANH_ZERO_AND_SIGN_BASIC_TESTS
    + TANH_NULL_AND_MISSING_BASIC_TESTS
    + TANH_NON_FINITE_BASIC_TESTS
    + TANH_PRECISION_BOUNDARIES_BASIC_TESTS
    + TANH_EXPRESSION_TYPES_BASIC_TESTS
)


@pytest.mark.parametrize("test", pytest_params(TANH_BASIC_TESTS))
def test_tanh_basic(collection, test):
    """Test $tanh results for literal and field-path arguments."""
    result = execute_expression_with_insert(collection, test.expression, test.doc)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
