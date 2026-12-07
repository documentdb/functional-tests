"""
$radiansToDegrees results.

Tests $radiansToDegrees results, grouped by property: Numeric Types, Zero and Sign, Null
and Missing, Non-Finite, Precision Boundaries and Expression Types.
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
    DOUBLE_NEAR_MAX,
    DOUBLE_NEGATIVE_ZERO,
    DOUBLE_ZERO,
    FLOAT_INFINITY,
    FLOAT_NAN,
    FLOAT_NEGATIVE_INFINITY,
    MISSING,
)

# Property [Numeric Types]: each numeric input type returns the operator's result type.
RADIANSTODEGREES_NUMERIC_TYPES_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "int_one",
        expression={"$radiansToDegrees": 1},
        expected=57.29577951308232,
        msg="Should return the double result for an int input",
    ),
    ExpressionTestCase(
        "long_one",
        expression={"$radiansToDegrees": Int64(1)},
        expected=57.29577951308232,
        msg="Should return the double result for a long input",
    ),
    ExpressionTestCase(
        "double_half",
        expression={"$radiansToDegrees": DOUBLE_HALF},
        expected=28.64788975654116,
        msg="Should return the double result for a double input",
    ),
    ExpressionTestCase(
        "double_two",
        expression={"$radiansToDegrees": 2.0},
        expected=114.59155902616465,
        msg="Should return the double result for a double input of 2",
    ),
    ExpressionTestCase(
        "decimal128_half",
        expression={"$radiansToDegrees": DECIMAL128_HALF},
        expected=Decimal128("28.64788975654116043839907740705258"),
        msg="Should return the Decimal128 result for a Decimal128 input",
    ),
    ExpressionTestCase(
        "decimal128_negative_two",
        expression={"$radiansToDegrees": Decimal128("-2")},
        expected=Decimal128("-114.5915590261646417535963096282103"),
        msg="Should return the Decimal128 result for a Decimal128 input of -2",
    ),
]

# Property [Zero and Sign]: positive and negative zero inputs, as double and Decimal128.
RADIANSTODEGREES_ZERO_AND_SIGN_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "double_zero",
        expression={"$radiansToDegrees": DOUBLE_ZERO},
        expected=DOUBLE_ZERO,
        msg="Should return 0.0 for a double zero",
    ),
    ExpressionTestCase(
        "negative_zero",
        expression={"$radiansToDegrees": DOUBLE_NEGATIVE_ZERO},
        expected=DOUBLE_NEGATIVE_ZERO,
        msg="Should return -0.0 for -0.0",
    ),
    ExpressionTestCase(
        "decimal128_zero",
        expression={"$radiansToDegrees": DECIMAL128_ZERO},
        expected=Decimal128("0E-32"),
        msg="Should return a Decimal128 zero for Decimal128 zero",
    ),
    ExpressionTestCase(
        "decimal128_negative_zero",
        expression={"$radiansToDegrees": DECIMAL128_NEGATIVE_ZERO},
        expected=Decimal128("-0E-32"),
        msg="Should return a Decimal128 zero for Decimal128 -0",
    ),
]

# Property [Null and Missing]: a null or missing input returns null.
RADIANSTODEGREES_NULL_AND_MISSING_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "null",
        expression={"$radiansToDegrees": None},
        expected=None,
        msg="Should return null for null input",
    ),
    ExpressionTestCase(
        "missing",
        expression={"$radiansToDegrees": MISSING},
        expected=None,
        msg="Should return null for a missing field",
    ),
]

# Property [Non-Finite]: non-finite inputs.
RADIANSTODEGREES_NON_FINITE_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "double_nan",
        expression={"$radiansToDegrees": FLOAT_NAN},
        expected=pytest.approx(FLOAT_NAN, nan_ok=True),
        msg="Should return NaN for double NaN",
    ),
    ExpressionTestCase(
        "decimal128_nan",
        expression={"$radiansToDegrees": DECIMAL128_NAN},
        expected=DECIMAL128_NAN,
        msg="Should return Decimal128 NaN for Decimal128 NaN",
    ),
    ExpressionTestCase(
        "double_infinity",
        expression={"$radiansToDegrees": FLOAT_INFINITY},
        expected=FLOAT_INFINITY,
        msg="Should return Infinity for double Infinity",
    ),
    ExpressionTestCase(
        "double_negative_infinity",
        expression={"$radiansToDegrees": FLOAT_NEGATIVE_INFINITY},
        expected=FLOAT_NEGATIVE_INFINITY,
        msg="Should return -Infinity for double -Infinity",
    ),
    ExpressionTestCase(
        "decimal128_infinity",
        expression={"$radiansToDegrees": DECIMAL128_INFINITY},
        expected=DECIMAL128_INFINITY,
        msg="Should return Decimal128 Infinity for Decimal128 Infinity",
    ),
    ExpressionTestCase(
        "decimal128_negative_infinity",
        expression={"$radiansToDegrees": DECIMAL128_NEGATIVE_INFINITY},
        expected=DECIMAL128_NEGATIVE_INFINITY,
        msg="Should return Decimal128 -Infinity for Decimal128 -Infinity",
    ),
    ExpressionTestCase(
        "double_infinity_field",
        expression={"$radiansToDegrees": "$v"},
        doc={"v": FLOAT_INFINITY},
        expected=FLOAT_INFINITY,
        msg="Should return Infinity for double Infinity read from a field",
    ),
    ExpressionTestCase(
        "decimal128_infinity_field",
        expression={"$radiansToDegrees": "$v"},
        doc={"v": DECIMAL128_INFINITY},
        expected=DECIMAL128_INFINITY,
        msg="Should return Decimal128 Infinity for Decimal128 Infinity read from a field",
    ),
]

# Property [Precision Boundaries]: inputs at the double and Decimal128 representable limits.
RADIANSTODEGREES_PRECISION_BOUNDARIES_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "double_max",
        expression={"$radiansToDegrees": DOUBLE_MAX},
        expected=FLOAT_INFINITY,
        msg="Should return Infinity for the largest double",
    ),
    ExpressionTestCase(
        "double_min_subnormal",
        expression={"$radiansToDegrees": DOUBLE_MIN_SUBNORMAL},
        expected=2.8e-322,
        msg="Should return the double result for the smallest subnormal double",
    ),
    ExpressionTestCase(
        "decimal128_max",
        expression={"$radiansToDegrees": DECIMAL128_MAX},
        expected=DECIMAL128_INFINITY,
        msg="Should return Decimal128 Infinity for the largest Decimal128",
    ),
    ExpressionTestCase(
        "decimal128_min",
        expression={"$radiansToDegrees": DECIMAL128_MIN},
        expected=DECIMAL128_NEGATIVE_INFINITY,
        msg="Should return Decimal128 -Infinity for the most negative Decimal128",
    ),
    ExpressionTestCase(
        "decimal128_min_positive",
        expression={"$radiansToDegrees": DECIMAL128_MIN_POSITIVE},
        expected=Decimal128("5.7E-6175"),
        msg="Should return the Decimal128 result for the smallest positive Decimal128",
    ),
    ExpressionTestCase(
        "decimal128_max_negative",
        expression={"$radiansToDegrees": DECIMAL128_MAX_NEGATIVE},
        expected=Decimal128("-5.7E-6175"),
        msg="Should return the Decimal128 result for the negative Decimal128 closest to zero",
    ),
    ExpressionTestCase(
        "double_near_max",
        expression={"$radiansToDegrees": DOUBLE_NEAR_MAX},
        expected=FLOAT_INFINITY,
        msg="Should return Infinity for a double near the largest double",
    ),
]

# Property [Expression Types]: field paths, self-nesting, object and array expressions as input.
RADIANSTODEGREES_EXPRESSION_TYPES_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "field_input",
        expression={"$radiansToDegrees": "$v"},
        doc={"v": DOUBLE_HALF},
        expected=28.64788975654116,
        msg="Should return the double result for a value read from a field",
    ),
    ExpressionTestCase(
        "nested_expression",
        expression={"$radiansToDegrees": {"$radiansToDegrees": DOUBLE_HALF}},
        expected=1641.403175005872,
        msg="Should return the double result for the operator nested in itself",
    ),
    ExpressionTestCase(
        "single_element_array",
        expression={"$radiansToDegrees": [DOUBLE_HALF]},
        expected=28.64788975654116,
        msg="Should return the double result for a single-element argument array",
    ),
]

RADIANSTODEGREES_BASIC_TESTS = (
    RADIANSTODEGREES_NUMERIC_TYPES_BASIC_TESTS
    + RADIANSTODEGREES_ZERO_AND_SIGN_BASIC_TESTS
    + RADIANSTODEGREES_NULL_AND_MISSING_BASIC_TESTS
    + RADIANSTODEGREES_NON_FINITE_BASIC_TESTS
    + RADIANSTODEGREES_PRECISION_BOUNDARIES_BASIC_TESTS
    + RADIANSTODEGREES_EXPRESSION_TYPES_BASIC_TESTS
)


@pytest.mark.parametrize("test", pytest_params(RADIANSTODEGREES_BASIC_TESTS))
def test_radiansToDegrees_basic(collection, test):
    """Test $radiansToDegrees results for literal and field-path arguments."""
    result = execute_expression_with_insert(collection, test.expression, test.doc)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
