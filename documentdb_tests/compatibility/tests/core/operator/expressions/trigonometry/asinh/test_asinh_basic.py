"""
$asinh results.

Tests $asinh results for int, long, double and Decimal128 input, null and missing input,
NaN, -0.0 and infinite input. Expected values are MongoDB's.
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
    DECIMAL128_NAN,
    DECIMAL128_NEGATIVE_INFINITY,
    DECIMAL128_ZERO,
    DOUBLE_HALF,
    DOUBLE_MAX,
    DOUBLE_NEGATIVE_ZERO,
    FLOAT_INFINITY,
    FLOAT_NAN,
    FLOAT_NEGATIVE_INFINITY,
    MISSING,
)

ASINH_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "int_one",
        expression={"$asinh": 1},
        expected=0.881373587019543,
        msg="Should return the double result for an int input",
    ),
    ExpressionTestCase(
        "long_one",
        expression={"$asinh": Int64(1)},
        expected=0.881373587019543,
        msg="Should return the double result for a long input",
    ),
    ExpressionTestCase(
        "double_half",
        expression={"$asinh": DOUBLE_HALF},
        expected=0.48121182505960347,
        msg="Should return the double result for a double input",
    ),
    ExpressionTestCase(
        "double_two",
        expression={"$asinh": 2.0},
        expected=1.4436354751788103,
        msg="Should return the double result for a double input of 2",
    ),
    ExpressionTestCase(
        "decimal128_half",
        expression={"$asinh": DECIMAL128_HALF},
        expected=Decimal128("0.4812118250596034474977589134243684"),
        msg="Should return the Decimal128 result for a Decimal128 input",
    ),
    ExpressionTestCase(
        "decimal128_negative_two",
        expression={"$asinh": Decimal128("-2")},
        expected=Decimal128("-1.443635475178810342493276740273105"),
        msg="Should return the Decimal128 result for a Decimal128 input of -2",
    ),
    ExpressionTestCase(
        "decimal128_zero",
        expression={"$asinh": DECIMAL128_ZERO},
        expected=Decimal128("0E-6176"),
        msg="Should return a Decimal128 zero for Decimal128 zero",
    ),
    ExpressionTestCase(
        "double_max",
        expression={"$asinh": DOUBLE_MAX},
        expected=710.4758600739439,
        msg="Should return the double result for the largest double",
    ),
    ExpressionTestCase(
        "null",
        expression={"$asinh": None},
        expected=None,
        msg="Should return null for null input",
    ),
    ExpressionTestCase(
        "missing",
        expression={"$asinh": MISSING},
        expected=None,
        msg="Should return null for a missing field",
    ),
    ExpressionTestCase(
        "double_nan",
        expression={"$asinh": FLOAT_NAN},
        expected=pytest.approx(FLOAT_NAN, nan_ok=True),
        msg="Should return NaN for double NaN",
    ),
    ExpressionTestCase(
        "decimal128_nan",
        expression={"$asinh": DECIMAL128_NAN},
        expected=DECIMAL128_NAN,
        msg="Should return Decimal128 NaN for Decimal128 NaN",
    ),
    ExpressionTestCase(
        "negative_zero",
        expression={"$asinh": DOUBLE_NEGATIVE_ZERO},
        expected=-0.0,
        msg="Should return -0.0 for -0.0",
    ),
    ExpressionTestCase(
        "double_infinity",
        expression={"$asinh": FLOAT_INFINITY},
        expected=FLOAT_INFINITY,
        msg="Should return Infinity for double Infinity",
    ),
    ExpressionTestCase(
        "double_negative_infinity",
        expression={"$asinh": FLOAT_NEGATIVE_INFINITY},
        expected=FLOAT_NEGATIVE_INFINITY,
        msg="Should return -Infinity for double -Infinity",
    ),
    ExpressionTestCase(
        "decimal128_infinity",
        expression={"$asinh": DECIMAL128_INFINITY},
        expected=DECIMAL128_INFINITY,
        msg="Should return Decimal128 Infinity for Decimal128 Infinity",
    ),
    ExpressionTestCase(
        "decimal128_negative_infinity",
        expression={"$asinh": DECIMAL128_NEGATIVE_INFINITY},
        expected=DECIMAL128_NEGATIVE_INFINITY,
        msg="Should return Decimal128 -Infinity for Decimal128 -Infinity",
    ),
    ExpressionTestCase(
        "double_infinity_field",
        expression={"$asinh": "$v"},
        doc={"v": FLOAT_INFINITY},
        expected=FLOAT_INFINITY,
        msg="Should return Infinity for double Infinity read from a field",
    ),
    ExpressionTestCase(
        "decimal128_infinity_field",
        expression={"$asinh": "$v"},
        doc={"v": DECIMAL128_INFINITY},
        expected=DECIMAL128_INFINITY,
        msg="Should return Decimal128 Infinity for Decimal128 Infinity read from a field",
    ),
    ExpressionTestCase(
        "single_element_array",
        expression={"$asinh": [DOUBLE_HALF]},
        expected=0.48121182505960347,
        msg="Should return the double result for a single-element argument array",
    ),
]


@pytest.mark.parametrize("test", pytest_params(ASINH_BASIC_TESTS))
def test_asinh_basic(collection, test):
    """Test $asinh results for literal and field-path arguments."""
    result = execute_expression_with_insert(collection, test.expression, test.doc)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
