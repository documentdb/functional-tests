"""
trigonometry $asin tests.

Tests $asin results for numeric input types, special values (null, missing, NaN,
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
    DECIMAL128_NAN,
    DOUBLE_NEGATIVE_ZERO,
    FLOAT_NAN,
    MISSING,
)

ASIN_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "int_one",
        expression={"$asin": 1},
        expected=1.5707963267948966,
        msg="$asin of int one",
    ),
    ExpressionTestCase(
        "double_half",
        expression={"$asin": 0.5},
        expected=0.5235987755982989,
        msg="$asin of double half",
    ),
    ExpressionTestCase(
        "decimal128_half",
        expression={"$asin": Decimal128("0.5")},
        expected=Decimal128("0.5235987755982988730771072305465838"),
        msg="$asin of decimal128 half",
    ),
    ExpressionTestCase(
        "null",
        expression={"$asin": None},
        expected=None,
        msg="$asin of null",
    ),
    ExpressionTestCase(
        "missing",
        expression={"$asin": MISSING},
        expected=None,
        msg="$asin of missing",
    ),
    ExpressionTestCase(
        "double_nan",
        expression={"$asin": FLOAT_NAN},
        expected=pytest.approx(math.nan, nan_ok=True),
        msg="$asin of double nan",
    ),
    ExpressionTestCase(
        "decimal128_nan",
        expression={"$asin": DECIMAL128_NAN},
        expected=DECIMAL128_NAN,
        msg="$asin of decimal128 nan",
    ),
    ExpressionTestCase(
        "negative_zero",
        expression={"$asin": DOUBLE_NEGATIVE_ZERO},
        expected=-0.0,
        msg="$asin of negative zero",
    ),
    ExpressionTestCase(
        "double_negative_one",
        expression={"$asin": -1.0},
        expected=-1.5707963267948966,
        msg="$asin of double negative one",
    ),
    ExpressionTestCase(
        "single_element_array",
        expression={"$asin": [0.5]},
        expected=0.5235987755982989,
        msg="$asin of single element array",
    ),
]


@pytest.mark.parametrize("test", pytest_params(ASIN_BASIC_TESTS))
def test_asin_basic(collection, test):
    """Test $asin values with literal arguments."""
    result = execute_expression(collection, test.expression)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
