"""
$acos results.

Tests $acos results, grouped by property: Numeric Types, Zero and Sign, Null and
Missing, Non-Finite, Precision Boundaries, Domain Bounds and Expression Types.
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
    DECIMAL128_MAX_NEGATIVE,
    DECIMAL128_MIN_POSITIVE,
    DECIMAL128_NAN,
    DECIMAL128_NEGATIVE_ZERO,
    DECIMAL128_ZERO,
    DOUBLE_HALF,
    DOUBLE_MIN_SUBNORMAL,
    DOUBLE_NEGATIVE_ZERO,
    DOUBLE_ZERO,
    FLOAT_NAN,
    MISSING,
)

# Property [Numeric Types]: each numeric input type returns the operator's result type.
ACOS_NUMERIC_TYPES_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "int_one",
        expression={"$acos": 1},
        expected=DOUBLE_ZERO,
        msg="Should return 0.0 for an int input",
    ),
    ExpressionTestCase(
        "long_one",
        expression={"$acos": Int64(1)},
        expected=DOUBLE_ZERO,
        msg="Should return 0.0 for a long input",
    ),
    ExpressionTestCase(
        "double_half",
        expression={"$acos": DOUBLE_HALF},
        expected=1.0471975511965979,
        msg="Should return the double result for a double input",
    ),
    ExpressionTestCase(
        "decimal128_half",
        expression={"$acos": DECIMAL128_HALF},
        expected=Decimal128("1.047197551196597746154214461093168"),
        msg="Should return the Decimal128 result for a Decimal128 input",
    ),
]

# Property [Zero and Sign]: positive and negative zero inputs, as double and Decimal128.
ACOS_ZERO_AND_SIGN_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "double_zero",
        expression={"$acos": DOUBLE_ZERO},
        expected=1.5707963267948966,
        msg="Should return the double result for a double zero",
    ),
    ExpressionTestCase(
        "negative_zero",
        expression={"$acos": DOUBLE_NEGATIVE_ZERO},
        expected=1.5707963267948966,
        msg="Should return the double result for -0.0",
    ),
    ExpressionTestCase(
        "decimal128_zero",
        expression={"$acos": DECIMAL128_ZERO},
        expected=Decimal128("1.570796326794896619231321691639751"),
        msg="Should return the Decimal128 result for Decimal128 zero",
    ),
    ExpressionTestCase(
        "decimal128_negative_zero",
        expression={"$acos": DECIMAL128_NEGATIVE_ZERO},
        expected=Decimal128("1.570796326794896619231321691639751"),
        msg="Should return the Decimal128 result for Decimal128 -0",
    ),
]

# Property [Null and Missing]: a null or missing input returns null.
ACOS_NULL_AND_MISSING_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "null",
        expression={"$acos": None},
        expected=None,
        msg="Should return null for null input",
    ),
    ExpressionTestCase(
        "missing",
        expression={"$acos": MISSING},
        expected=None,
        msg="Should return null for a missing field",
    ),
]

# Property [Non-Finite]: non-finite inputs.
ACOS_NON_FINITE_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "double_nan",
        expression={"$acos": FLOAT_NAN},
        expected=pytest.approx(FLOAT_NAN, nan_ok=True),
        msg="Should return NaN for double NaN",
    ),
    ExpressionTestCase(
        "decimal128_nan",
        expression={"$acos": DECIMAL128_NAN},
        expected=DECIMAL128_NAN,
        msg="Should return Decimal128 NaN for Decimal128 NaN",
    ),
]

# Property [Precision Boundaries]: inputs at the double and Decimal128 representable limits.
ACOS_PRECISION_BOUNDARIES_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "double_min_subnormal",
        expression={"$acos": DOUBLE_MIN_SUBNORMAL},
        expected=1.5707963267948966,
        msg="Should return the double result for the smallest subnormal double",
    ),
    ExpressionTestCase(
        "decimal128_min_positive",
        expression={"$acos": DECIMAL128_MIN_POSITIVE},
        expected=Decimal128("1.570796326794896619231321691639751"),
        msg="Should return the Decimal128 result for the smallest positive Decimal128",
    ),
    ExpressionTestCase(
        "decimal128_max_negative",
        expression={"$acos": DECIMAL128_MAX_NEGATIVE},
        expected=Decimal128("1.570796326794896619231321691639751"),
        msg="Should return the Decimal128 result for the negative Decimal128 closest to zero",
    ),
]

# Property [Domain Bounds]: the domain bounds and the values just inside and just outside them.
ACOS_DOMAIN_BOUNDS_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "double_one",
        expression={"$acos": 1.0},
        expected=DOUBLE_ZERO,
        msg="Should return 0.0 for the upper domain bound",
    ),
    ExpressionTestCase(
        "double_negative_one",
        expression={"$acos": -1.0},
        expected=3.141592653589793,
        msg="Should return the double result for the lower domain bound",
    ),
    ExpressionTestCase(
        "long_negative_one",
        expression={"$acos": Int64(-1)},
        expected=3.141592653589793,
        msg="Should return the double result for the lower domain bound as a long",
    ),
    ExpressionTestCase(
        "decimal128_one",
        expression={"$acos": Decimal128("1")},
        expected=Decimal128("0E-6176"),
        msg="Should return a Decimal128 zero for the upper domain bound as Decimal128",
    ),
    ExpressionTestCase(
        "decimal128_negative_one",
        expression={"$acos": Decimal128("-1")},
        expected=Decimal128("3.141592653589793238462643383279503"),
        msg="Should return the Decimal128 result for the lower domain bound as Decimal128",
    ),
    ExpressionTestCase(
        "double_just_below_one",
        expression={"$acos": 0.9999999999999999},
        expected=1.4901161193847656e-08,
        msg="Should return the double result for the largest double below 1",
    ),
    ExpressionTestCase(
        "double_just_above_negative_one",
        expression={"$acos": -0.9999999999999999},
        expected=3.141592638688632,
        msg="Should return the double result for the smallest double above -1",
    ),
    ExpressionTestCase(
        "decimal128_just_below_one",
        expression={"$acos": Decimal128("0.9999999999999999999999999999999999")},
        expected=Decimal128("1.414213562373095048801688724209698E-17"),
        msg="Should return the Decimal128 result for the largest 34-digit Decimal128 below 1",
    ),
    ExpressionTestCase(
        "decimal128_just_above_negative_one",
        expression={"$acos": Decimal128("-0.9999999999999999999999999999999999")},
        expected=Decimal128("3.141592653589793224320507759548552"),
        msg="Should return the Decimal128 result for the smallest 34-digit Decimal128 above -1",
    ),
]

# Property [Expression Types]: field paths, self-nesting, object and array expressions as input.
ACOS_EXPRESSION_TYPES_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "field_input",
        expression={"$acos": "$v"},
        doc={"v": DOUBLE_HALF},
        expected=1.0471975511965979,
        msg="Should return the double result for a value read from a field",
    ),
    ExpressionTestCase(
        "single_element_array",
        expression={"$acos": [DOUBLE_HALF]},
        expected=1.0471975511965979,
        msg="Should return the double result for a single-element argument array",
    ),
]

ACOS_BASIC_TESTS = (
    ACOS_NUMERIC_TYPES_BASIC_TESTS
    + ACOS_ZERO_AND_SIGN_BASIC_TESTS
    + ACOS_NULL_AND_MISSING_BASIC_TESTS
    + ACOS_NON_FINITE_BASIC_TESTS
    + ACOS_PRECISION_BOUNDARIES_BASIC_TESTS
    + ACOS_DOMAIN_BOUNDS_BASIC_TESTS
    + ACOS_EXPRESSION_TYPES_BASIC_TESTS
)


@pytest.mark.parametrize("test", pytest_params(ACOS_BASIC_TESTS))
def test_acos_basic(collection, test):
    """Test $acos results for literal and field-path arguments."""
    result = execute_expression_with_insert(collection, test.expression, test.doc)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
