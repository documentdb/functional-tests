"""
trigonometry $acosh tests.

Tests $acosh results for numeric input types, special values (null, missing, NaN,
-0.0, infinities where valid) and boundaries. Expected values are MongoDB's.
"""

import math

import pytest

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
    DOUBLE_MAX,
    FLOAT_INFINITY,
    FLOAT_NAN,
    MISSING,
)

ACOSH_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "int_one",
        expression={"$acosh": 1},
        expected=0.0,
        msg="$acosh of int one",
    ),
    ExpressionTestCase(
        "double_two",
        expression={"$acosh": 2.0},
        expected=1.3169578969248166,
        msg="$acosh of double two",
    ),
    ExpressionTestCase(
        "double_max",
        expression={"$acosh": DOUBLE_MAX},
        expected=710.4758600739439,
        msg="$acosh of double max",
    ),
    ExpressionTestCase(
        "null",
        expression={"$acosh": None},
        expected=None,
        msg="$acosh of null",
    ),
    ExpressionTestCase(
        "missing",
        expression={"$acosh": MISSING},
        expected=None,
        msg="$acosh of missing",
    ),
    ExpressionTestCase(
        "double_nan",
        expression={"$acosh": FLOAT_NAN},
        expected=pytest.approx(math.nan, nan_ok=True),
        msg="$acosh of double nan",
    ),
    ExpressionTestCase(
        "decimal128_nan",
        expression={"$acosh": DECIMAL128_NAN},
        expected=DECIMAL128_NAN,
        msg="$acosh of decimal128 nan",
    ),
    ExpressionTestCase(
        "double_infinity",
        expression={"$acosh": FLOAT_INFINITY},
        expected=FLOAT_INFINITY,
        msg="$acosh of double infinity",
    ),
    ExpressionTestCase(
        "decimal128_infinity",
        expression={"$acosh": DECIMAL128_INFINITY},
        expected=DECIMAL128_INFINITY,
        msg="$acosh of decimal128 infinity",
    ),
]


@pytest.mark.parametrize("test", pytest_params(ACOSH_BASIC_TESTS))
def test_acosh_basic(collection, test):
    """Test $acosh values with literal arguments."""
    result = execute_expression(collection, test.expression)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
