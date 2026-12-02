"""
$cosh results.

Tests $cosh results for int, long, double and Decimal128 input, null and missing input,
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

COSH_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "int_one",
        expression={"$cosh": 1},
        expected=1.5430806348152437,
        msg="Should return the double result for an int input",
    ),
    ExpressionTestCase(
        "long_one",
        expression={"$cosh": Int64(1)},
        expected=1.5430806348152437,
        msg="Should return the double result for a long input",
    ),
    ExpressionTestCase(
        "double_half",
        expression={"$cosh": DOUBLE_HALF},
        expected=1.1276259652063807,
        msg="Should return the double result for a double input",
    ),
    ExpressionTestCase(
        "double_two",
        expression={"$cosh": 2.0},
        expected=3.7621956910836314,
        msg="Should return the double result for a double input of 2",
    ),
    ExpressionTestCase(
        "decimal128_half",
        expression={"$cosh": DECIMAL128_HALF},
        expected=Decimal128("1.127625965206380785226225161402672"),
        msg="Should return the Decimal128 result for a Decimal128 input",
    ),
    ExpressionTestCase(
        "decimal128_negative_two",
        expression={"$cosh": Decimal128("-2")},
        expected=Decimal128("3.762195691083631459562213477773746"),
        msg="Should return the Decimal128 result for a Decimal128 input of -2",
    ),
    ExpressionTestCase(
        "decimal128_zero",
        expression={"$cosh": DECIMAL128_ZERO},
        expected=Decimal128("1.000000000000000000000000000000000"),
        msg="Should return the Decimal128 result for Decimal128 zero",
    ),
    ExpressionTestCase(
        "double_max",
        expression={"$cosh": DOUBLE_MAX},
        expected=FLOAT_INFINITY,
        msg="Should return Infinity for the largest double",
    ),
    ExpressionTestCase(
        "null",
        expression={"$cosh": None},
        expected=None,
        msg="Should return null for null input",
    ),
    ExpressionTestCase(
        "missing",
        expression={"$cosh": MISSING},
        expected=None,
        msg="Should return null for a missing field",
    ),
    ExpressionTestCase(
        "double_nan",
        expression={"$cosh": FLOAT_NAN},
        expected=pytest.approx(FLOAT_NAN, nan_ok=True),
        msg="Should return NaN for double NaN",
    ),
    ExpressionTestCase(
        "decimal128_nan",
        expression={"$cosh": DECIMAL128_NAN},
        expected=DECIMAL128_NAN,
        msg="Should return Decimal128 NaN for Decimal128 NaN",
    ),
    ExpressionTestCase(
        "negative_zero",
        expression={"$cosh": DOUBLE_NEGATIVE_ZERO},
        expected=1.0,
        msg="Should return the double result for -0.0",
    ),
    ExpressionTestCase(
        "double_infinity",
        expression={"$cosh": FLOAT_INFINITY},
        expected=FLOAT_INFINITY,
        msg="Should return Infinity for double Infinity",
    ),
    ExpressionTestCase(
        "double_negative_infinity",
        expression={"$cosh": FLOAT_NEGATIVE_INFINITY},
        expected=FLOAT_INFINITY,
        msg="Should return Infinity for double -Infinity",
    ),
    ExpressionTestCase(
        "decimal128_infinity",
        expression={"$cosh": DECIMAL128_INFINITY},
        expected=DECIMAL128_INFINITY,
        msg="Should return Decimal128 Infinity for Decimal128 Infinity",
    ),
    ExpressionTestCase(
        "decimal128_negative_infinity",
        expression={"$cosh": DECIMAL128_NEGATIVE_INFINITY},
        expected=DECIMAL128_INFINITY,
        msg="Should return Decimal128 Infinity for Decimal128 -Infinity",
    ),
    ExpressionTestCase(
        "double_infinity_field",
        expression={"$cosh": "$v"},
        doc={"v": FLOAT_INFINITY},
        expected=FLOAT_INFINITY,
        msg="Should return Infinity for double Infinity read from a field",
    ),
    ExpressionTestCase(
        "decimal128_infinity_field",
        expression={"$cosh": "$v"},
        doc={"v": DECIMAL128_INFINITY},
        expected=DECIMAL128_INFINITY,
        msg="Should return Decimal128 Infinity for Decimal128 Infinity read from a field",
    ),
    ExpressionTestCase(
        "single_element_array",
        expression={"$cosh": [DOUBLE_HALF]},
        expected=1.1276259652063807,
        msg="Should return the double result for a single-element argument array",
    ),
]


@pytest.mark.parametrize("test", pytest_params(COSH_BASIC_TESTS))
def test_cosh_basic(collection, test):
    """Test $cosh results for literal and field-path arguments."""
    result = execute_expression_with_insert(collection, test.expression, test.doc)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
