"""
trigonometry $radiansToDegrees tests.

Tests $radiansToDegrees results for numeric input types, special values (null, missing, NaN,
-0.0, infinities where valid) and boundaries. Expected values are MongoDB's.
"""

import math

import pytest
from bson import Decimal128

from documentdb_tests.compatibility.tests.core.operator.expressions.utils.expression_test_case import (  # noqa: E501
    ExpressionTestCase,
)
from documentdb_tests.compatibility.tests.core.operator.expressions.utils.utils import (
    assert_expression_result,
    execute_expression,
)
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_constants import (
    DECIMAL128_INFINITY,
    DECIMAL128_NAN,
    DECIMAL128_NEGATIVE_INFINITY,
    DOUBLE_MAX,
    DOUBLE_NEGATIVE_ZERO,
    FLOAT_INFINITY,
    FLOAT_NAN,
    FLOAT_NEGATIVE_INFINITY,
    MISSING,
)

RADIANSTODEGREES_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "int_one",
        expression={"$radiansToDegrees": 1},
        expected=57.29577951308232,
        msg="$radiansToDegrees of int one",
    ),
    ExpressionTestCase(
        "double_half",
        expression={"$radiansToDegrees": 0.5},
        expected=28.64788975654116,
        msg="$radiansToDegrees of double half",
    ),
    ExpressionTestCase(
        "double_two",
        expression={"$radiansToDegrees": 2.0},
        expected=114.59155902616465,
        msg="$radiansToDegrees of double two",
    ),
    ExpressionTestCase(
        "decimal128_half",
        expression={"$radiansToDegrees": Decimal128("0.5")},
        expected=Decimal128("28.64788975654116043839907740705258"),
        msg="$radiansToDegrees of decimal128 half",
    ),
    ExpressionTestCase(
        "decimal128_negative_two",
        expression={"$radiansToDegrees": Decimal128("-2")},
        expected=Decimal128("-114.5915590261646417535963096282103"),
        msg="$radiansToDegrees of decimal128 negative two",
    ),
    ExpressionTestCase(
        "double_max",
        expression={"$radiansToDegrees": DOUBLE_MAX},
        expected=FLOAT_INFINITY,
        msg="$radiansToDegrees of double max",
    ),
    ExpressionTestCase(
        "null",
        expression={"$radiansToDegrees": None},
        expected=None,
        msg="$radiansToDegrees of null",
    ),
    ExpressionTestCase(
        "missing",
        expression={"$radiansToDegrees": MISSING},
        expected=None,
        msg="$radiansToDegrees of missing",
    ),
    ExpressionTestCase(
        "double_nan",
        expression={"$radiansToDegrees": FLOAT_NAN},
        expected=pytest.approx(math.nan, nan_ok=True),
        msg="$radiansToDegrees of double nan",
    ),
    ExpressionTestCase(
        "decimal128_nan",
        expression={"$radiansToDegrees": DECIMAL128_NAN},
        expected=DECIMAL128_NAN,
        msg="$radiansToDegrees of decimal128 nan",
    ),
    ExpressionTestCase(
        "negative_zero",
        expression={"$radiansToDegrees": DOUBLE_NEGATIVE_ZERO},
        expected=-0.0,
        msg="$radiansToDegrees of negative zero",
    ),
    ExpressionTestCase(
        "double_infinity",
        expression={"$radiansToDegrees": FLOAT_INFINITY},
        expected=FLOAT_INFINITY,
        msg="$radiansToDegrees of double infinity",
    ),
    ExpressionTestCase(
        "double_negative_infinity",
        expression={"$radiansToDegrees": FLOAT_NEGATIVE_INFINITY},
        expected=FLOAT_NEGATIVE_INFINITY,
        msg="$radiansToDegrees of double negative infinity",
    ),
    ExpressionTestCase(
        "decimal128_infinity",
        expression={"$radiansToDegrees": DECIMAL128_INFINITY},
        expected=DECIMAL128_INFINITY,
        msg="$radiansToDegrees of decimal128 infinity",
    ),
    ExpressionTestCase(
        "decimal128_negative_infinity",
        expression={"$radiansToDegrees": DECIMAL128_NEGATIVE_INFINITY},
        expected=DECIMAL128_NEGATIVE_INFINITY,
        msg="$radiansToDegrees of decimal128 negative infinity",
    ),
]


@pytest.mark.parametrize("test", pytest_params(RADIANSTODEGREES_BASIC_TESTS))
def test_radiansToDegrees_basic(collection, test):
    """Test $radiansToDegrees values with literal arguments."""
    result = execute_expression(collection, test.expression)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
