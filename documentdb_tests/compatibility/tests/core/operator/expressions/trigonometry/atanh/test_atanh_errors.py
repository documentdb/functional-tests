"""
$atanh errors.

Tests that $atanh rejects a wrong argument count (16020), non-numeric input (28765) and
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
ATANH_NUMERIC_TYPES_ERRORS_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "double_two",
        expression={"$atanh": 2.0},
        error_code=TRIG_INPUT_OUT_OF_RANGE_ERROR,
        msg="Should reject a double input of 2 with error 50989",
    ),
    ExpressionTestCase(
        "decimal128_negative_two",
        expression={"$atanh": Decimal128("-2")},
        error_code=TRIG_INPUT_OUT_OF_RANGE_ERROR,
        msg="Should reject a Decimal128 input of -2 with error 50989",
    ),
]

# Property [Non-Finite]: non-finite inputs.
ATANH_NON_FINITE_ERRORS_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "double_infinity",
        expression={"$atanh": FLOAT_INFINITY},
        error_code=TRIG_INPUT_OUT_OF_RANGE_ERROR,
        msg="Should reject double Infinity with error 50989",
    ),
    ExpressionTestCase(
        "double_negative_infinity",
        expression={"$atanh": FLOAT_NEGATIVE_INFINITY},
        error_code=TRIG_INPUT_OUT_OF_RANGE_ERROR,
        msg="Should reject double -Infinity with error 50989",
    ),
    ExpressionTestCase(
        "decimal128_infinity",
        expression={"$atanh": DECIMAL128_INFINITY},
        error_code=TRIG_INPUT_OUT_OF_RANGE_ERROR,
        msg="Should reject Decimal128 Infinity with error 50989",
    ),
    ExpressionTestCase(
        "decimal128_negative_infinity",
        expression={"$atanh": DECIMAL128_NEGATIVE_INFINITY},
        error_code=TRIG_INPUT_OUT_OF_RANGE_ERROR,
        msg="Should reject Decimal128 -Infinity with error 50989",
    ),
    ExpressionTestCase(
        "double_infinity_field",
        expression={"$atanh": "$v"},
        doc={"v": FLOAT_INFINITY},
        error_code=TRIG_INPUT_OUT_OF_RANGE_ERROR,
        msg="Should reject double Infinity read from a field with error 50989",
    ),
    ExpressionTestCase(
        "decimal128_infinity_field",
        expression={"$atanh": "$v"},
        doc={"v": DECIMAL128_INFINITY},
        error_code=TRIG_INPUT_OUT_OF_RANGE_ERROR,
        msg="Should reject Decimal128 Infinity read from a field with error 50989",
    ),
]

# Property [Precision Boundaries]: inputs at the double and Decimal128 representable limits.
ATANH_PRECISION_BOUNDARIES_ERRORS_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "double_max",
        expression={"$atanh": DOUBLE_MAX},
        error_code=TRIG_INPUT_OUT_OF_RANGE_ERROR,
        msg="Should reject the largest double with error 50989",
    ),
    ExpressionTestCase(
        "decimal128_max",
        expression={"$atanh": DECIMAL128_MAX},
        error_code=TRIG_INPUT_OUT_OF_RANGE_ERROR,
        msg="Should reject the largest Decimal128 with error 50989",
    ),
    ExpressionTestCase(
        "decimal128_min",
        expression={"$atanh": DECIMAL128_MIN},
        error_code=TRIG_INPUT_OUT_OF_RANGE_ERROR,
        msg="Should reject the most negative Decimal128 with error 50989",
    ),
]

# Property [Domain Bounds]: the domain bounds and the values just inside and just outside them.
ATANH_DOMAIN_BOUNDS_ERRORS_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "double_just_above_one",
        expression={"$atanh": 1.0000000000000002},
        error_code=TRIG_INPUT_OUT_OF_RANGE_ERROR,
        msg="Should reject the smallest double above 1 with error 50989",
    ),
    ExpressionTestCase(
        "double_just_below_negative_one",
        expression={"$atanh": -1.0000000000000002},
        error_code=TRIG_INPUT_OUT_OF_RANGE_ERROR,
        msg="Should reject the largest double below -1 with error 50989",
    ),
    ExpressionTestCase(
        "decimal128_just_above_one",
        expression={"$atanh": Decimal128("1.000000000000000000000000000000001")},
        error_code=TRIG_INPUT_OUT_OF_RANGE_ERROR,
        msg="Should reject the smallest 34-digit Decimal128 above 1 with error 50989",
    ),
    ExpressionTestCase(
        "int_out_of_range",
        expression={"$atanh": 2},
        error_code=TRIG_INPUT_OUT_OF_RANGE_ERROR,
        msg="Should reject an out-of-domain int with error 50989",
    ),
    ExpressionTestCase(
        "long_out_of_range",
        expression={"$atanh": Int64(-2)},
        error_code=TRIG_INPUT_OUT_OF_RANGE_ERROR,
        msg="Should reject an out-of-domain long with error 50989",
    ),
    ExpressionTestCase(
        "out_of_range_field",
        expression={"$atanh": "$v"},
        doc={"v": DOUBLE_ONE_AND_HALF},
        error_code=TRIG_INPUT_OUT_OF_RANGE_ERROR,
        msg="Should reject an out-of-domain double read from a field with error 50989",
    ),
    ExpressionTestCase(
        "decimal128_out_of_range_field",
        expression={"$atanh": "$v"},
        doc={"v": DECIMAL128_ONE_AND_HALF},
        error_code=TRIG_INPUT_OUT_OF_RANGE_ERROR,
        msg="Should reject an out-of-domain Decimal128 read from a field with error 50989",
    ),
]

# Property [Expression Types]: field paths, self-nesting, object and array expressions as input.
ATANH_EXPRESSION_TYPES_ERRORS_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "object_expression",
        expression={"$atanh": {"a": "$v"}},
        doc={"v": DOUBLE_HALF},
        error_code=NON_NUMERIC_TYPE_MISMATCH_ERROR,
        msg="Should reject an object expression with error 28765",
    ),
    ExpressionTestCase(
        "composite_array_path",
        expression={"$atanh": "$a.b"},
        doc={"a": [{"b": DOUBLE_HALF}, {"b": DOUBLE_HALF}]},
        error_code=NON_NUMERIC_TYPE_MISMATCH_ERROR,
        msg="Should reject a field path resolving to an array of values with error 28765",
    ),
    ExpressionTestCase(
        "nested_array_arg",
        expression={"$atanh": [[DOUBLE_HALF]]},
        error_code=NON_NUMERIC_TYPE_MISMATCH_ERROR,
        msg="Should reject an array argument inside the argument array with error 28765",
    ),
    ExpressionTestCase(
        "array_field",
        expression={"$atanh": "$v"},
        doc={"v": [DOUBLE_HALF]},
        error_code=NON_NUMERIC_TYPE_MISMATCH_ERROR,
        msg="Should reject a field holding an array with error 28765",
    ),
]

# Property [Arity]: the operator takes exactly the documented number of arguments.
ATANH_ARITY_ERRORS_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "arity_zero_args",
        expression={"$atanh": []},
        error_code=EXPRESSION_TYPE_MISMATCH_ERROR,
        msg="Should reject an empty argument array with error 16020",
    ),
    ExpressionTestCase(
        "arity_two_args",
        expression={"$atanh": [1, 2]},
        error_code=EXPRESSION_TYPE_MISMATCH_ERROR,
        msg="Should reject two arguments with error 16020",
    ),
    ExpressionTestCase(
        "arity_three_args",
        expression={"$atanh": [1, 2, 3]},
        error_code=EXPRESSION_TYPE_MISMATCH_ERROR,
        msg="Should reject three arguments with error 16020",
    ),
    ExpressionTestCase(
        "arity_two_nulls",
        expression={"$atanh": [None, None]},
        error_code=EXPRESSION_TYPE_MISMATCH_ERROR,
        msg="Should reject two null arguments with error 16020",
    ),
]

ATANH_ERRORS_TESTS = (
    ATANH_NUMERIC_TYPES_ERRORS_TESTS
    + ATANH_NON_FINITE_ERRORS_TESTS
    + ATANH_PRECISION_BOUNDARIES_ERRORS_TESTS
    + ATANH_DOMAIN_BOUNDS_ERRORS_TESTS
    + ATANH_EXPRESSION_TYPES_ERRORS_TESTS
    + ATANH_ARITY_ERRORS_TESTS
)


@pytest.mark.parametrize("test", pytest_params(ATANH_ERRORS_TESTS))
def test_atanh_errors(collection, test):
    """Test $atanh errors for literal and field-path arguments."""
    result = execute_expression_with_insert(collection, test.expression, test.doc)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
