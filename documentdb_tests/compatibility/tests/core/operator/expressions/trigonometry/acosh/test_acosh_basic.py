"""
$acosh results.

Tests $acosh results, grouped by property: Numeric Types, Null and Missing, Non-Finite,
Precision Boundaries, Domain Bounds and Expression Types.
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
    DECIMAL128_INFINITY,
    DECIMAL128_MAX,
    DECIMAL128_NAN,
    DECIMAL128_ZERO,
    DOUBLE_MAX,
    DOUBLE_ZERO,
    FLOAT_INFINITY,
    FLOAT_NAN,
    MISSING,
)

# Property [Numeric Types]: each numeric input type returns the operator's result type.
ACOSH_NUMERIC_TYPES_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "int_one",
        expression={"$acosh": 1},
        expected=DOUBLE_ZERO,
        msg="Should return 0.0 for an int input",
    ),
    ExpressionTestCase(
        "long_one",
        expression={"$acosh": Int64(1)},
        expected=DOUBLE_ZERO,
        msg="Should return 0.0 for a long input",
    ),
    ExpressionTestCase(
        "double_two",
        expression={"$acosh": 2.0},
        expected=1.3169578969248166,
        msg="Should return the double result for a double input of 2",
    ),
]

# Property [Null and Missing]: a null or missing input returns null.
ACOSH_NULL_AND_MISSING_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "null",
        expression={"$acosh": None},
        expected=None,
        msg="Should return null for null input",
    ),
    ExpressionTestCase(
        "missing",
        expression={"$acosh": MISSING},
        expected=None,
        msg="Should return null for a missing field",
    ),
]

# Property [Non-Finite]: non-finite inputs.
ACOSH_NON_FINITE_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "double_nan",
        expression={"$acosh": FLOAT_NAN},
        expected=pytest.approx(FLOAT_NAN, nan_ok=True),
        msg="Should return NaN for double NaN",
    ),
    ExpressionTestCase(
        "decimal128_nan",
        expression={"$acosh": DECIMAL128_NAN},
        expected=DECIMAL128_NAN,
        msg="Should return Decimal128 NaN for Decimal128 NaN",
    ),
    ExpressionTestCase(
        "double_infinity",
        expression={"$acosh": FLOAT_INFINITY},
        expected=FLOAT_INFINITY,
        msg="Should return Infinity for double Infinity",
    ),
    ExpressionTestCase(
        "decimal128_infinity",
        expression={"$acosh": DECIMAL128_INFINITY},
        expected=DECIMAL128_INFINITY,
        msg="Should return Decimal128 Infinity for Decimal128 Infinity",
    ),
    ExpressionTestCase(
        "double_infinity_field",
        expression={"$acosh": "$v"},
        doc={"v": FLOAT_INFINITY},
        expected=FLOAT_INFINITY,
        msg="Should return Infinity for double Infinity read from a field",
    ),
    ExpressionTestCase(
        "decimal128_infinity_field",
        expression={"$acosh": "$v"},
        doc={"v": DECIMAL128_INFINITY},
        expected=DECIMAL128_INFINITY,
        msg="Should return Decimal128 Infinity for Decimal128 Infinity read from a field",
    ),
]

# Property [Precision Boundaries]: inputs at the double and Decimal128 representable limits.
ACOSH_PRECISION_BOUNDARIES_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "double_max",
        expression={"$acosh": DOUBLE_MAX},
        expected=710.4758600739439,
        msg="Should return the double result for the largest double",
    ),
    ExpressionTestCase(
        "decimal128_max",
        expression={"$acosh": DECIMAL128_MAX},
        expected=Decimal128("14150.07854362897067359997472115688"),
        msg="Should return the Decimal128 result for the largest Decimal128",
    ),
]

# Property [Domain Bounds]: the domain bounds and the values just inside and just outside them.
ACOSH_DOMAIN_BOUNDS_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "double_one",
        expression={"$acosh": 1.0},
        expected=DOUBLE_ZERO,
        msg="Should return 0.0 for the lower domain bound",
    ),
    ExpressionTestCase(
        "long_one_bound",
        expression={"$acosh": Int64(1)},
        expected=DOUBLE_ZERO,
        msg="Should return 0.0 for the lower domain bound as a long",
    ),
    ExpressionTestCase(
        "decimal128_one",
        expression={"$acosh": Decimal128("1")},
        expected=DECIMAL128_ZERO,
        msg="Should return a Decimal128 zero for the lower domain bound as Decimal128",
    ),
    ExpressionTestCase(
        "decimal128_two",
        expression={"$acosh": Decimal128("2")},
        expected=Decimal128("1.316957896924816708625046347307968"),
        msg="Should return the Decimal128 result for a Decimal128 input of 2",
    ),
    ExpressionTestCase(
        "double_just_above_one",
        expression={"$acosh": 1.0000000000000002},
        expected=2.1073424255447017e-08,
        msg="Should return the double result for the smallest double above 1",
    ),
]

# Property [Expression Types]: field paths, self-nesting, object and array expressions as input.
ACOSH_EXPRESSION_TYPES_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "field_input",
        expression={"$acosh": "$v"},
        doc={"v": 2.0},
        expected=1.3169578969248166,
        msg="Should return the double result for a value read from a field",
    ),
    ExpressionTestCase(
        "nested_expression",
        expression={"$acosh": {"$acosh": 2.0}},
        expected=0.7765303942291729,
        msg="Should return the double result for the operator nested in itself",
    ),
    ExpressionTestCase(
        "single_element_array",
        expression={"$acosh": [2.0]},
        expected=1.3169578969248166,
        msg="Should return the double result for a single-element argument array",
    ),
]

ACOSH_BASIC_TESTS = (
    ACOSH_NUMERIC_TYPES_BASIC_TESTS
    + ACOSH_NULL_AND_MISSING_BASIC_TESTS
    + ACOSH_NON_FINITE_BASIC_TESTS
    + ACOSH_PRECISION_BOUNDARIES_BASIC_TESTS
    + ACOSH_DOMAIN_BOUNDS_BASIC_TESTS
    + ACOSH_EXPRESSION_TYPES_BASIC_TESTS
)


@pytest.mark.parametrize("test", pytest_params(ACOSH_BASIC_TESTS))
def test_acosh_basic(collection, test):
    """Test $acosh results for literal and field-path arguments."""
    result = execute_expression_with_insert(collection, test.expression, test.doc)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
