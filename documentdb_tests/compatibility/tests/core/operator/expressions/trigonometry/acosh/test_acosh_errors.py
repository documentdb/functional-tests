"""
$acosh errors.

Tests that $acosh rejects a wrong argument count (16020), non-numeric input (28765) and
out-of-range input (50989).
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
from documentdb_tests.framework.error_codes import (
    EXPRESSION_TYPE_MISMATCH_ERROR,
    NON_NUMERIC_TYPE_MISMATCH_ERROR,
    TRIG_INPUT_OUT_OF_RANGE_ERROR,
)
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_constants import (
    DECIMAL128_HALF,
    DECIMAL128_MAX_NEGATIVE,
    DECIMAL128_MIN,
    DECIMAL128_MIN_POSITIVE,
    DECIMAL128_NEGATIVE_INFINITY,
    DECIMAL128_NEGATIVE_ZERO,
    DECIMAL128_ZERO,
    DOUBLE_HALF,
    DOUBLE_MIN_SUBNORMAL,
    DOUBLE_NEGATIVE_ZERO,
    DOUBLE_ZERO,
    FLOAT_NEGATIVE_INFINITY,
)

# Property [Numeric Types]: each numeric input type returns the operator's result type.
ACOSH_NUMERIC_TYPES_ERRORS_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "double_half",
        expression={"$acosh": DOUBLE_HALF},
        error_code=TRIG_INPUT_OUT_OF_RANGE_ERROR,
        msg="Should reject a double input with error 50989",
    ),
    ExpressionTestCase(
        "decimal128_half",
        expression={"$acosh": DECIMAL128_HALF},
        error_code=TRIG_INPUT_OUT_OF_RANGE_ERROR,
        msg="Should reject a Decimal128 input with error 50989",
    ),
    ExpressionTestCase(
        "decimal128_negative_two",
        expression={"$acosh": Decimal128("-2")},
        error_code=TRIG_INPUT_OUT_OF_RANGE_ERROR,
        msg="Should reject a Decimal128 input of -2 with error 50989",
    ),
]

# Property [Zero and Sign]: positive and negative zero inputs, as double and Decimal128.
ACOSH_ZERO_AND_SIGN_ERRORS_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "double_zero",
        expression={"$acosh": DOUBLE_ZERO},
        error_code=TRIG_INPUT_OUT_OF_RANGE_ERROR,
        msg="Should reject a double zero with error 50989",
    ),
    ExpressionTestCase(
        "negative_zero",
        expression={"$acosh": DOUBLE_NEGATIVE_ZERO},
        error_code=TRIG_INPUT_OUT_OF_RANGE_ERROR,
        msg="Should reject -0.0 with error 50989",
    ),
    ExpressionTestCase(
        "decimal128_zero",
        expression={"$acosh": DECIMAL128_ZERO},
        error_code=TRIG_INPUT_OUT_OF_RANGE_ERROR,
        msg="Should reject Decimal128 zero with error 50989",
    ),
    ExpressionTestCase(
        "decimal128_negative_zero",
        expression={"$acosh": DECIMAL128_NEGATIVE_ZERO},
        error_code=TRIG_INPUT_OUT_OF_RANGE_ERROR,
        msg="Should reject Decimal128 -0 with error 50989",
    ),
]

# Property [Non-Finite]: non-finite inputs.
ACOSH_NON_FINITE_ERRORS_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "double_negative_infinity",
        expression={"$acosh": FLOAT_NEGATIVE_INFINITY},
        error_code=TRIG_INPUT_OUT_OF_RANGE_ERROR,
        msg="Should reject double -Infinity with error 50989",
    ),
    ExpressionTestCase(
        "decimal128_negative_infinity",
        expression={"$acosh": DECIMAL128_NEGATIVE_INFINITY},
        error_code=TRIG_INPUT_OUT_OF_RANGE_ERROR,
        msg="Should reject Decimal128 -Infinity with error 50989",
    ),
]

# Property [Precision Boundaries]: inputs at the double and Decimal128 representable limits.
ACOSH_PRECISION_BOUNDARIES_ERRORS_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "double_min_subnormal",
        expression={"$acosh": DOUBLE_MIN_SUBNORMAL},
        error_code=TRIG_INPUT_OUT_OF_RANGE_ERROR,
        msg="Should reject the smallest subnormal double with error 50989",
    ),
    ExpressionTestCase(
        "decimal128_min",
        expression={"$acosh": DECIMAL128_MIN},
        error_code=TRIG_INPUT_OUT_OF_RANGE_ERROR,
        msg="Should reject the most negative Decimal128 with error 50989",
    ),
    ExpressionTestCase(
        "decimal128_min_positive",
        expression={"$acosh": DECIMAL128_MIN_POSITIVE},
        error_code=TRIG_INPUT_OUT_OF_RANGE_ERROR,
        msg="Should reject the smallest positive Decimal128 with error 50989",
    ),
    ExpressionTestCase(
        "decimal128_max_negative",
        expression={"$acosh": DECIMAL128_MAX_NEGATIVE},
        error_code=TRIG_INPUT_OUT_OF_RANGE_ERROR,
        msg="Should reject the negative Decimal128 closest to zero with error 50989",
    ),
]

# Property [Domain Bounds]: the domain bounds and the values just inside and just outside them.
ACOSH_DOMAIN_BOUNDS_ERRORS_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "double_just_below_one",
        expression={"$acosh": 0.9999999999999999},
        error_code=TRIG_INPUT_OUT_OF_RANGE_ERROR,
        msg="Should reject the largest double below 1 with error 50989",
    ),
    ExpressionTestCase(
        "decimal128_just_below_one",
        expression={"$acosh": Decimal128("0.9999999999999999999999999999999999")},
        error_code=TRIG_INPUT_OUT_OF_RANGE_ERROR,
        msg="Should reject the largest 34-digit Decimal128 below 1 with error 50989",
    ),
    ExpressionTestCase(
        "int_out_of_range",
        expression={"$acosh": 0},
        error_code=TRIG_INPUT_OUT_OF_RANGE_ERROR,
        msg="Should reject an out-of-domain int with error 50989",
    ),
    ExpressionTestCase(
        "long_out_of_range",
        expression={"$acosh": Int64(0)},
        error_code=TRIG_INPUT_OUT_OF_RANGE_ERROR,
        msg="Should reject an out-of-domain long with error 50989",
    ),
    ExpressionTestCase(
        "out_of_range_field",
        expression={"$acosh": "$v"},
        doc={"v": DOUBLE_HALF},
        error_code=TRIG_INPUT_OUT_OF_RANGE_ERROR,
        msg="Should reject an out-of-domain double read from a field with error 50989",
    ),
    ExpressionTestCase(
        "decimal128_out_of_range_field",
        expression={"$acosh": "$v"},
        doc={"v": DECIMAL128_HALF},
        error_code=TRIG_INPUT_OUT_OF_RANGE_ERROR,
        msg="Should reject an out-of-domain Decimal128 read from a field with error 50989",
    ),
]

# Property [Expression Types]: field paths, self-nesting, object and array expressions as input.
ACOSH_EXPRESSION_TYPES_ERRORS_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "object_expression",
        expression={"$acosh": {"a": "$v"}},
        doc={"v": 2.0},
        error_code=NON_NUMERIC_TYPE_MISMATCH_ERROR,
        msg="Should reject an object expression with error 28765",
    ),
    ExpressionTestCase(
        "composite_array_path",
        expression={"$acosh": "$a.b"},
        doc={"a": [{"b": 2.0}, {"b": 2.0}]},
        error_code=NON_NUMERIC_TYPE_MISMATCH_ERROR,
        msg="Should reject a field path resolving to an array of values with error 28765",
    ),
    ExpressionTestCase(
        "nested_array_arg",
        expression={"$acosh": [[2.0]]},
        error_code=NON_NUMERIC_TYPE_MISMATCH_ERROR,
        msg="Should reject an array argument inside the argument array with error 28765",
    ),
    ExpressionTestCase(
        "array_field",
        expression={"$acosh": "$v"},
        doc={"v": [2.0]},
        error_code=NON_NUMERIC_TYPE_MISMATCH_ERROR,
        msg="Should reject a field holding an array with error 28765",
    ),
]

# Property [Arity]: the operator takes exactly the documented number of arguments.
ACOSH_ARITY_ERRORS_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "arity_zero_args",
        expression={"$acosh": []},
        error_code=EXPRESSION_TYPE_MISMATCH_ERROR,
        msg="Should reject an empty argument array with error 16020",
    ),
    ExpressionTestCase(
        "arity_two_args",
        expression={"$acosh": [1, 2]},
        error_code=EXPRESSION_TYPE_MISMATCH_ERROR,
        msg="Should reject two arguments with error 16020",
    ),
    ExpressionTestCase(
        "arity_three_args",
        expression={"$acosh": [1, 2, 3]},
        error_code=EXPRESSION_TYPE_MISMATCH_ERROR,
        msg="Should reject three arguments with error 16020",
    ),
    ExpressionTestCase(
        "arity_two_nulls",
        expression={"$acosh": [None, None]},
        error_code=EXPRESSION_TYPE_MISMATCH_ERROR,
        msg="Should reject two null arguments with error 16020",
    ),
]

ACOSH_ERRORS_TESTS = (
    ACOSH_NUMERIC_TYPES_ERRORS_TESTS
    + ACOSH_ZERO_AND_SIGN_ERRORS_TESTS
    + ACOSH_NON_FINITE_ERRORS_TESTS
    + ACOSH_PRECISION_BOUNDARIES_ERRORS_TESTS
    + ACOSH_DOMAIN_BOUNDS_ERRORS_TESTS
    + ACOSH_EXPRESSION_TYPES_ERRORS_TESTS
    + ACOSH_ARITY_ERRORS_TESTS
)


@pytest.mark.parametrize("test", pytest_params(ACOSH_ERRORS_TESTS))
def test_acosh_errors(collection, test):
    """Test $acosh errors for literal and field-path arguments."""
    result = execute_expression_with_insert(collection, test.expression, test.doc)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
