"""
$asin results.

Tests $asin results for int, long, double and Decimal128 input, null and missing input,
NaN, -0.0 and the domain bounds and the values just inside them. Expected values are
MongoDB's.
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
    DECIMAL128_NAN,
    DECIMAL128_ZERO,
    DOUBLE_HALF,
    DOUBLE_NEGATIVE_ZERO,
    FLOAT_NAN,
    MISSING,
)

ASIN_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "int_one",
        expression={"$asin": 1},
        expected=1.5707963267948966,
        msg="Should return the double result for an int input",
    ),
    ExpressionTestCase(
        "long_one",
        expression={"$asin": Int64(1)},
        expected=1.5707963267948966,
        msg="Should return the double result for a long input",
    ),
    ExpressionTestCase(
        "double_half",
        expression={"$asin": DOUBLE_HALF},
        expected=0.5235987755982989,
        msg="Should return the double result for a double input",
    ),
    ExpressionTestCase(
        "decimal128_half",
        expression={"$asin": DECIMAL128_HALF},
        expected=Decimal128("0.5235987755982988730771072305465838"),
        msg="Should return the Decimal128 result for a Decimal128 input",
    ),
    ExpressionTestCase(
        "decimal128_zero",
        expression={"$asin": DECIMAL128_ZERO},
        expected=Decimal128("0E-40"),
        msg="Should return a Decimal128 zero for Decimal128 zero",
    ),
    ExpressionTestCase(
        "null",
        expression={"$asin": None},
        expected=None,
        msg="Should return null for null input",
    ),
    ExpressionTestCase(
        "missing",
        expression={"$asin": MISSING},
        expected=None,
        msg="Should return null for a missing field",
    ),
    ExpressionTestCase(
        "double_nan",
        expression={"$asin": FLOAT_NAN},
        expected=pytest.approx(FLOAT_NAN, nan_ok=True),
        msg="Should return NaN for double NaN",
    ),
    ExpressionTestCase(
        "decimal128_nan",
        expression={"$asin": DECIMAL128_NAN},
        expected=DECIMAL128_NAN,
        msg="Should return Decimal128 NaN for Decimal128 NaN",
    ),
    ExpressionTestCase(
        "negative_zero",
        expression={"$asin": DOUBLE_NEGATIVE_ZERO},
        expected=-0.0,
        msg="Should return -0.0 for -0.0",
    ),
    ExpressionTestCase(
        "single_element_array",
        expression={"$asin": [DOUBLE_HALF]},
        expected=0.5235987755982989,
        msg="Should return the double result for a single-element argument array",
    ),
    ExpressionTestCase(
        "double_one",
        expression={"$asin": 1.0},
        expected=1.5707963267948966,
        msg="Should return the double result for the upper domain bound",
    ),
    ExpressionTestCase(
        "double_negative_one",
        expression={"$asin": -1.0},
        expected=-1.5707963267948966,
        msg="Should return the double result for the lower domain bound",
    ),
    ExpressionTestCase(
        "long_negative_one",
        expression={"$asin": Int64(-1)},
        expected=-1.5707963267948966,
        msg="Should return the double result for the lower domain bound as a long",
    ),
    ExpressionTestCase(
        "decimal128_one",
        expression={"$asin": Decimal128("1")},
        expected=Decimal128("1.570796326794896619231321691639751"),
        msg="Should return the Decimal128 result for the upper domain bound as Decimal128",
    ),
    ExpressionTestCase(
        "decimal128_negative_one",
        expression={"$asin": Decimal128("-1")},
        expected=Decimal128("-1.570796326794896619231321691639751"),
        msg="Should return the Decimal128 result for the lower domain bound as Decimal128",
    ),
    ExpressionTestCase(
        "double_just_below_one",
        expression={"$asin": 0.9999999999999999},
        expected=1.5707963118937354,
        msg="Should return the double result for the largest double below 1",
    ),
    ExpressionTestCase(
        "decimal128_just_below_one",
        expression={"$asin": Decimal128("0.9999999999999999999999999999999999")},
        expected=Decimal128("1.570796326794896605089186067908801"),
        msg="Should return the Decimal128 result for the largest 34-digit Decimal128 below 1",
    ),
]


@pytest.mark.parametrize("test", pytest_params(ASIN_BASIC_TESTS))
def test_asin_basic(collection, test):
    """Test $asin results for literal and field-path arguments."""
    result = execute_expression_with_insert(collection, test.expression, test.doc)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
