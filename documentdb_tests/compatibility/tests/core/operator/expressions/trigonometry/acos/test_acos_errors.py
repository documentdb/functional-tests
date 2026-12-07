"""
$acos errors.

Tests that $acos rejects a wrong argument count (16020), non-numeric input (28765) and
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
    DECIMAL128_INFINITY,
    DECIMAL128_MAX,
    DECIMAL128_MIN,
    DECIMAL128_NEGATIVE_INFINITY,
    DECIMAL128_ONE_AND_HALF,
    DOUBLE_HALF,
    DOUBLE_MAX,
    DOUBLE_ONE_AND_HALF,
    FLOAT_INFINITY,
    FLOAT_NEGATIVE_INFINITY,
)

# Property [Numeric Types]: each numeric input type returns the operator's result type.
ACOS_NUMERIC_TYPES_ERRORS_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "double_two",
        expression={"$acos": 2.0},
        error_code=TRIG_INPUT_OUT_OF_RANGE_ERROR,
        msg="Should reject a double input of 2 with error 50989",
    ),
    ExpressionTestCase(
        "decimal128_negative_two",
        expression={"$acos": Decimal128("-2")},
        error_code=TRIG_INPUT_OUT_OF_RANGE_ERROR,
        msg="Should reject a Decimal128 input of -2 with error 50989",
    ),
]

# Property [Non-Finite]: non-finite inputs.
ACOS_NON_FINITE_ERRORS_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "double_infinity",
        expression={"$acos": FLOAT_INFINITY},
        error_code=TRIG_INPUT_OUT_OF_RANGE_ERROR,
        msg="Should reject double Infinity with error 50989",
    ),
    ExpressionTestCase(
        "double_negative_infinity",
        expression={"$acos": FLOAT_NEGATIVE_INFINITY},
        error_code=TRIG_INPUT_OUT_OF_RANGE_ERROR,
        msg="Should reject double -Infinity with error 50989",
    ),
    ExpressionTestCase(
        "decimal128_infinity",
        expression={"$acos": DECIMAL128_INFINITY},
        error_code=TRIG_INPUT_OUT_OF_RANGE_ERROR,
        msg="Should reject Decimal128 Infinity with error 50989",
    ),
    ExpressionTestCase(
        "decimal128_negative_infinity",
        expression={"$acos": DECIMAL128_NEGATIVE_INFINITY},
        error_code=TRIG_INPUT_OUT_OF_RANGE_ERROR,
        msg="Should reject Decimal128 -Infinity with error 50989",
    ),
    ExpressionTestCase(
        "double_infinity_field",
        expression={"$acos": "$v"},
        doc={"v": FLOAT_INFINITY},
        error_code=TRIG_INPUT_OUT_OF_RANGE_ERROR,
        msg="Should reject double Infinity read from a field with error 50989",
    ),
    ExpressionTestCase(
        "decimal128_infinity_field",
        expression={"$acos": "$v"},
        doc={"v": DECIMAL128_INFINITY},
        error_code=TRIG_INPUT_OUT_OF_RANGE_ERROR,
        msg="Should reject Decimal128 Infinity read from a field with error 50989",
    ),
]

# Property [Precision Boundaries]: inputs at the double and Decimal128 representable limits.
ACOS_PRECISION_BOUNDARIES_ERRORS_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "double_max",
        expression={"$acos": DOUBLE_MAX},
        error_code=TRIG_INPUT_OUT_OF_RANGE_ERROR,
        msg="Should reject the largest double with error 50989",
    ),
    ExpressionTestCase(
        "decimal128_max",
        expression={"$acos": DECIMAL128_MAX},
        error_code=TRIG_INPUT_OUT_OF_RANGE_ERROR,
        msg="Should reject the largest Decimal128 with error 50989",
    ),
    ExpressionTestCase(
        "decimal128_min",
        expression={"$acos": DECIMAL128_MIN},
        error_code=TRIG_INPUT_OUT_OF_RANGE_ERROR,
        msg="Should reject the most negative Decimal128 with error 50989",
    ),
]

# Property [Domain Bounds]: the domain bounds and the values just inside and just outside them.
ACOS_DOMAIN_BOUNDS_ERRORS_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "double_just_above_one",
        expression={"$acos": 1.0000000000000002},
        error_code=TRIG_INPUT_OUT_OF_RANGE_ERROR,
        msg="Should reject the smallest double above 1 with error 50989",
    ),
    ExpressionTestCase(
        "double_just_below_negative_one",
        expression={"$acos": -1.0000000000000002},
        error_code=TRIG_INPUT_OUT_OF_RANGE_ERROR,
        msg="Should reject the largest double below -1 with error 50989",
    ),
    ExpressionTestCase(
        "decimal128_just_above_one",
        expression={"$acos": Decimal128("1.000000000000000000000000000000001")},
        error_code=TRIG_INPUT_OUT_OF_RANGE_ERROR,
        msg="Should reject the smallest 34-digit Decimal128 above 1 with error 50989",
    ),
    ExpressionTestCase(
        "int_out_of_range",
        expression={"$acos": 2},
        error_code=TRIG_INPUT_OUT_OF_RANGE_ERROR,
        msg="Should reject an out-of-domain int with error 50989",
    ),
    ExpressionTestCase(
        "long_out_of_range",
        expression={"$acos": Int64(-2)},
        error_code=TRIG_INPUT_OUT_OF_RANGE_ERROR,
        msg="Should reject an out-of-domain long with error 50989",
    ),
    ExpressionTestCase(
        "out_of_range_field",
        expression={"$acos": "$v"},
        doc={"v": DOUBLE_ONE_AND_HALF},
        error_code=TRIG_INPUT_OUT_OF_RANGE_ERROR,
        msg="Should reject an out-of-domain double read from a field with error 50989",
    ),
    ExpressionTestCase(
        "decimal128_out_of_range_field",
        expression={"$acos": "$v"},
        doc={"v": DECIMAL128_ONE_AND_HALF},
        error_code=TRIG_INPUT_OUT_OF_RANGE_ERROR,
        msg="Should reject an out-of-domain Decimal128 read from a field with error 50989",
    ),
]

# Property [Expression Types]: field paths, self-nesting, object and array expressions as input.
ACOS_EXPRESSION_TYPES_ERRORS_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "nested_expression",
        expression={"$acos": {"$acos": DOUBLE_HALF}},
        error_code=TRIG_INPUT_OUT_OF_RANGE_ERROR,
        msg="Should reject the operator nested in itself with error 50989",
    ),
    ExpressionTestCase(
        "object_expression",
        expression={"$acos": {"a": "$v"}},
        doc={"v": DOUBLE_HALF},
        error_code=NON_NUMERIC_TYPE_MISMATCH_ERROR,
        msg="Should reject an object expression with error 28765",
    ),
    ExpressionTestCase(
        "composite_array_path",
        expression={"$acos": "$a.b"},
        doc={"a": [{"b": DOUBLE_HALF}, {"b": DOUBLE_HALF}]},
        error_code=NON_NUMERIC_TYPE_MISMATCH_ERROR,
        msg="Should reject a field path resolving to an array of values with error 28765",
    ),
    ExpressionTestCase(
        "nested_array_arg",
        expression={"$acos": [[DOUBLE_HALF]]},
        error_code=NON_NUMERIC_TYPE_MISMATCH_ERROR,
        msg="Should reject an array argument inside the argument array with error 28765",
    ),
    ExpressionTestCase(
        "array_field",
        expression={"$acos": "$v"},
        doc={"v": [DOUBLE_HALF]},
        error_code=NON_NUMERIC_TYPE_MISMATCH_ERROR,
        msg="Should reject a field holding an array with error 28765",
    ),
]

# Property [Arity]: the operator takes exactly the documented number of arguments.
ACOS_ARITY_ERRORS_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "arity_zero_args",
        expression={"$acos": []},
        error_code=EXPRESSION_TYPE_MISMATCH_ERROR,
        msg="Should reject an empty argument array with error 16020",
    ),
    ExpressionTestCase(
        "arity_two_args",
        expression={"$acos": [1, 2]},
        error_code=EXPRESSION_TYPE_MISMATCH_ERROR,
        msg="Should reject two arguments with error 16020",
    ),
    ExpressionTestCase(
        "arity_three_args",
        expression={"$acos": [1, 2, 3]},
        error_code=EXPRESSION_TYPE_MISMATCH_ERROR,
        msg="Should reject three arguments with error 16020",
    ),
    ExpressionTestCase(
        "arity_two_nulls",
        expression={"$acos": [None, None]},
        error_code=EXPRESSION_TYPE_MISMATCH_ERROR,
        msg="Should reject two null arguments with error 16020",
    ),
]

ACOS_ERRORS_TESTS = (
    ACOS_NUMERIC_TYPES_ERRORS_TESTS
    + ACOS_NON_FINITE_ERRORS_TESTS
    + ACOS_PRECISION_BOUNDARIES_ERRORS_TESTS
    + ACOS_DOMAIN_BOUNDS_ERRORS_TESTS
    + ACOS_EXPRESSION_TYPES_ERRORS_TESTS
    + ACOS_ARITY_ERRORS_TESTS
)


@pytest.mark.parametrize("test", pytest_params(ACOS_ERRORS_TESTS))
def test_acos_errors(collection, test):
    """Test $acos errors for literal and field-path arguments."""
    result = execute_expression_with_insert(collection, test.expression, test.doc)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
