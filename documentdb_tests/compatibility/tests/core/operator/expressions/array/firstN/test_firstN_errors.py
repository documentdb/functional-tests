"""
$firstN errors.

Tests that $firstN rejects a double n that is NaN, infinite or beyond the 64-bit integer
range (31109), an argument that is not an object (5787801), an unknown argument field
(5787901), a non-numeric or null n (5787902), a non-integral n, including Decimal128
NaN, infinities and values beyond the 64-bit range (5787903), an argument without n
(5787906), an argument without input (5787907), an n smaller than 1, negative zero
included (5787908) and an input that is not an array (5788200).
"""

import pytest
from bson import Decimal128

from documentdb_tests.compatibility.tests.core.operator.expressions.utils.expression_test_case import (  # noqa: E501
    ExpressionTestCase,
)
from documentdb_tests.compatibility.tests.core.operator.expressions.utils.utils import (
    assert_expression_result,
    execute_expression_with_insert,
)
from documentdb_tests.framework.error_codes import (
    N_ACCUMULATOR_MISSING_INPUT_FIRSTN_FAMILY_ERROR,
    N_ACCUMULATOR_MISSING_N_FIRSTN_FAMILY_ERROR,
    N_ACCUMULATOR_N_NON_INTEGRAL_ERROR,
    N_ACCUMULATOR_N_NON_NUMERIC_ERROR,
    N_ACCUMULATOR_N_NOT_POSITIVE_ERROR,
    N_ACCUMULATOR_UNKNOWN_FIELD_FIRSTN_FAMILY_ERROR,
    N_ARRAY_EXPR_INPUT_NOT_ARRAY_ERROR,
    N_ARRAY_EXPR_NON_OBJECT_ARG_ERROR,
    OUT_OF_RANGE_CONVERSION_ERROR,
)
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_constants import (
    DECIMAL128_INFINITY,
    DECIMAL128_NAN,
    DECIMAL128_NEGATIVE_INFINITY,
    DECIMAL128_TWO_AND_HALF,
    DOUBLE_NEGATIVE_ZERO,
    DOUBLE_ONE_AND_HALF,
    FLOAT_INFINITY,
    FLOAT_NAN,
    FLOAT_NEGATIVE_INFINITY,
    MISSING,
)

# Property [N Null and Missing]: a null or missing n is rejected.
FIRSTN_N_NULL_AND_MISSING_ERRORS_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "n_null",
        expression={"$firstN": {"n": None, "input": [8, 6, 7]}},
        error_code=N_ACCUMULATOR_N_NON_NUMERIC_ERROR,
        msg="Should reject a null n with error 5787902",
    ),
    ExpressionTestCase(
        "n_missing",
        expression={"$firstN": {"n": MISSING, "input": [8, 6, 7]}},
        error_code=N_ACCUMULATOR_N_NON_NUMERIC_ERROR,
        msg="Should reject a missing n with error 5787902",
    ),
]

# Property [N Non-Numeric]: a non-numeric n is rejected.
FIRSTN_N_NON_NUMERIC_ERRORS_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "n_string_literal",
        expression={"$firstN": {"n": "2", "input": [8, 6, 7]}},
        error_code=N_ACCUMULATOR_N_NON_NUMERIC_ERROR,
        msg="Should reject a string n given as a literal with error 5787902",
    ),
    ExpressionTestCase(
        "n_bool_literal",
        expression={"$firstN": {"n": True, "input": [8, 6, 7]}},
        error_code=N_ACCUMULATOR_N_NON_NUMERIC_ERROR,
        msg="Should reject a bool n given as a literal with error 5787902",
    ),
]

# Property [N Non-Positive]: a zero, negative zero or negative n is rejected.
FIRSTN_N_NON_POSITIVE_ERRORS_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "n_zero",
        expression={"$firstN": {"n": 0, "input": [8, 6, 7]}},
        error_code=N_ACCUMULATOR_N_NOT_POSITIVE_ERROR,
        msg="Should reject n of 0 with error 5787908",
    ),
    ExpressionTestCase(
        "n_zero_field",
        expression={"$firstN": {"n": "$v", "input": [8, 6, 7]}},
        doc={"v": 0},
        error_code=N_ACCUMULATOR_N_NOT_POSITIVE_ERROR,
        msg="Should reject n of 0 from a field with error 5787908",
    ),
    ExpressionTestCase(
        "n_negative",
        expression={"$firstN": {"n": -1, "input": [8, 6, 7]}},
        error_code=N_ACCUMULATOR_N_NOT_POSITIVE_ERROR,
        msg="Should reject a negative n with error 5787908",
    ),
    ExpressionTestCase(
        "n_negative_field",
        expression={"$firstN": {"n": "$v", "input": [8, 6, 7]}},
        doc={"v": -1},
        error_code=N_ACCUMULATOR_N_NOT_POSITIVE_ERROR,
        msg="Should reject a negative n from a field with error 5787908",
    ),
    ExpressionTestCase(
        "n_negative_zero",
        expression={"$firstN": {"n": DOUBLE_NEGATIVE_ZERO, "input": [8, 6, 7]}},
        error_code=N_ACCUMULATOR_N_NOT_POSITIVE_ERROR,
        msg="Should reject a negative zero n with error 5787908",
    ),
    ExpressionTestCase(
        "n_negative_zero_field",
        expression={"$firstN": {"n": "$v", "input": [8, 6, 7]}},
        doc={"v": DOUBLE_NEGATIVE_ZERO},
        error_code=N_ACCUMULATOR_N_NOT_POSITIVE_ERROR,
        msg="Should reject a negative zero n from a field with error 5787908",
    ),
]

# Property [N Non-Integral]: a fractional n is rejected.
FIRSTN_N_NON_INTEGRAL_ERRORS_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "n_fractional_double",
        expression={"$firstN": {"n": DOUBLE_ONE_AND_HALF, "input": [8, 6, 7]}},
        error_code=N_ACCUMULATOR_N_NON_INTEGRAL_ERROR,
        msg="Should reject a fractional double n with error 5787903",
    ),
    ExpressionTestCase(
        "n_fractional_double_field",
        expression={"$firstN": {"n": "$v", "input": [8, 6, 7]}},
        doc={"v": DOUBLE_ONE_AND_HALF},
        error_code=N_ACCUMULATOR_N_NON_INTEGRAL_ERROR,
        msg="Should reject a fractional double n from a field with error 5787903",
    ),
    ExpressionTestCase(
        "n_fractional_decimal128",
        expression={"$firstN": {"n": DECIMAL128_TWO_AND_HALF, "input": [8, 6, 7]}},
        error_code=N_ACCUMULATOR_N_NON_INTEGRAL_ERROR,
        msg="Should reject a fractional Decimal128 n with error 5787903",
    ),
    ExpressionTestCase(
        "n_fractional_decimal128_field",
        expression={"$firstN": {"n": "$v", "input": [8, 6, 7]}},
        doc={"v": DECIMAL128_TWO_AND_HALF},
        error_code=N_ACCUMULATOR_N_NON_INTEGRAL_ERROR,
        msg="Should reject a fractional Decimal128 n from a field with error 5787903",
    ),
]

# Property [N Non-Finite]: a NaN or infinite n is rejected.
FIRSTN_N_NON_FINITE_ERRORS_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "n_double_nan",
        expression={"$firstN": {"n": FLOAT_NAN, "input": [8, 6, 7]}},
        error_code=OUT_OF_RANGE_CONVERSION_ERROR,
        msg="Should reject a double NaN n with error 31109",
    ),
    ExpressionTestCase(
        "n_double_nan_field",
        expression={"$firstN": {"n": "$v", "input": [8, 6, 7]}},
        doc={"v": FLOAT_NAN},
        error_code=OUT_OF_RANGE_CONVERSION_ERROR,
        msg="Should reject a double NaN n from a field with error 31109",
    ),
    ExpressionTestCase(
        "n_double_infinity",
        expression={"$firstN": {"n": FLOAT_INFINITY, "input": [8, 6, 7]}},
        error_code=OUT_OF_RANGE_CONVERSION_ERROR,
        msg="Should reject an infinite double n with error 31109",
    ),
    ExpressionTestCase(
        "n_double_infinity_field",
        expression={"$firstN": {"n": "$v", "input": [8, 6, 7]}},
        doc={"v": FLOAT_INFINITY},
        error_code=OUT_OF_RANGE_CONVERSION_ERROR,
        msg="Should reject an infinite double n from a field with error 31109",
    ),
    ExpressionTestCase(
        "n_double_negative_infinity",
        expression={"$firstN": {"n": FLOAT_NEGATIVE_INFINITY, "input": [8, 6, 7]}},
        error_code=OUT_OF_RANGE_CONVERSION_ERROR,
        msg="Should reject a negative infinite double n with error 31109",
    ),
    ExpressionTestCase(
        "n_double_negative_infinity_field",
        expression={"$firstN": {"n": "$v", "input": [8, 6, 7]}},
        doc={"v": FLOAT_NEGATIVE_INFINITY},
        error_code=OUT_OF_RANGE_CONVERSION_ERROR,
        msg="Should reject a negative infinite double n from a field with error 31109",
    ),
    ExpressionTestCase(
        "n_decimal128_nan",
        expression={"$firstN": {"n": DECIMAL128_NAN, "input": [8, 6, 7]}},
        error_code=N_ACCUMULATOR_N_NON_INTEGRAL_ERROR,
        msg="Should reject a Decimal128 NaN n with error 5787903",
    ),
    ExpressionTestCase(
        "n_decimal128_nan_field",
        expression={"$firstN": {"n": "$v", "input": [8, 6, 7]}},
        doc={"v": DECIMAL128_NAN},
        error_code=N_ACCUMULATOR_N_NON_INTEGRAL_ERROR,
        msg="Should reject a Decimal128 NaN n from a field with error 5787903",
    ),
    ExpressionTestCase(
        "n_decimal128_infinity",
        expression={"$firstN": {"n": DECIMAL128_INFINITY, "input": [8, 6, 7]}},
        error_code=N_ACCUMULATOR_N_NON_INTEGRAL_ERROR,
        msg="Should reject an infinite Decimal128 n with error 5787903",
    ),
    ExpressionTestCase(
        "n_decimal128_infinity_field",
        expression={"$firstN": {"n": "$v", "input": [8, 6, 7]}},
        doc={"v": DECIMAL128_INFINITY},
        error_code=N_ACCUMULATOR_N_NON_INTEGRAL_ERROR,
        msg="Should reject an infinite Decimal128 n from a field with error 5787903",
    ),
    ExpressionTestCase(
        "n_decimal128_negative_infinity",
        expression={"$firstN": {"n": DECIMAL128_NEGATIVE_INFINITY, "input": [8, 6, 7]}},
        error_code=N_ACCUMULATOR_N_NON_INTEGRAL_ERROR,
        msg="Should reject a negative infinite Decimal128 n with error 5787903",
    ),
    ExpressionTestCase(
        "n_decimal128_negative_infinity_field",
        expression={"$firstN": {"n": "$v", "input": [8, 6, 7]}},
        doc={"v": DECIMAL128_NEGATIVE_INFINITY},
        error_code=N_ACCUMULATOR_N_NON_INTEGRAL_ERROR,
        msg="Should reject a negative infinite Decimal128 n from a field with error 5787903",
    ),
]

# Property [N Out of Range]: an n beyond either end of the 64-bit integer range is rejected.
FIRSTN_N_OUT_OF_RANGE_ERRORS_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "n_double_beyond_int64",
        expression={"$firstN": {"n": 9.3e18, "input": [8, 6, 7]}},
        error_code=OUT_OF_RANGE_CONVERSION_ERROR,
        msg="Should reject a double n beyond the 64-bit range with error 31109",
    ),
    ExpressionTestCase(
        "n_decimal128_beyond_int64",
        expression={"$firstN": {"n": Decimal128("1E30"), "input": [8, 6, 7]}},
        error_code=N_ACCUMULATOR_N_NON_INTEGRAL_ERROR,
        msg="Should reject a Decimal128 n beyond the 64-bit range with error 5787903",
    ),
    ExpressionTestCase(
        "n_double_beyond_int64_field",
        expression={"$firstN": {"n": "$v", "input": [8, 6, 7]}},
        doc={"v": 9.3e18},
        error_code=OUT_OF_RANGE_CONVERSION_ERROR,
        msg="Should reject a double n beyond the 64-bit range from a field with error 31109",
    ),
    ExpressionTestCase(
        "n_decimal128_beyond_int64_field",
        expression={"$firstN": {"n": "$v", "input": [8, 6, 7]}},
        doc={"v": Decimal128("1E30")},
        error_code=N_ACCUMULATOR_N_NON_INTEGRAL_ERROR,
        msg="Should reject a Decimal128 n beyond the 64-bit range from a field with error 5787903",
    ),
    ExpressionTestCase(
        "n_double_below_int64",
        expression={"$firstN": {"n": -9.3e18, "input": [8, 6, 7]}},
        error_code=OUT_OF_RANGE_CONVERSION_ERROR,
        msg="Should reject a double n below the 64-bit range with error 31109",
    ),
    ExpressionTestCase(
        "n_double_below_int64_field",
        expression={"$firstN": {"n": "$v", "input": [8, 6, 7]}},
        doc={"v": -9.3e18},
        error_code=OUT_OF_RANGE_CONVERSION_ERROR,
        msg="Should reject a double n below the 64-bit range from a field with error 31109",
    ),
]

# Property [Input Null and Missing]: a null or missing input is rejected.
FIRSTN_INPUT_NULL_AND_MISSING_ERRORS_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "input_null",
        expression={"$firstN": {"n": 2, "input": None}},
        error_code=N_ARRAY_EXPR_INPUT_NOT_ARRAY_ERROR,
        msg="Should reject a null input with error 5788200",
    ),
    ExpressionTestCase(
        "input_missing",
        expression={"$firstN": {"n": 2, "input": MISSING}},
        error_code=N_ARRAY_EXPR_INPUT_NOT_ARRAY_ERROR,
        msg="Should reject a missing input with error 5788200",
    ),
]

# Property [Input Non-Array]: an input that does not evaluate to an array is rejected.
FIRSTN_INPUT_NON_ARRAY_ERRORS_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "input_object_expression",
        expression={"$firstN": {"n": 2, "input": {"a": "$x"}}},
        doc={"x": 1},
        error_code=N_ARRAY_EXPR_INPUT_NOT_ARRAY_ERROR,
        msg="Should reject an input given as an object expression with error 5788200",
    ),
    ExpressionTestCase(
        "input_string_literal",
        expression={"$firstN": {"n": 2, "input": "abc"}},
        error_code=N_ARRAY_EXPR_INPUT_NOT_ARRAY_ERROR,
        msg="Should reject a string input given as a literal with error 5788200",
    ),
    ExpressionTestCase(
        "input_int_literal",
        expression={"$firstN": {"n": 2, "input": 1}},
        error_code=N_ARRAY_EXPR_INPUT_NOT_ARRAY_ERROR,
        msg="Should reject an int input given as a literal with error 5788200",
    ),
]

# Property [Argument Shape]: the argument must be an object with exactly the fields n and input.
FIRSTN_ARGUMENT_SHAPE_ERRORS_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "arg_missing_n",
        expression={"$firstN": {"input": [8, 6, 7]}},
        error_code=N_ACCUMULATOR_MISSING_N_FIRSTN_FAMILY_ERROR,
        msg="Should reject an argument without n with error 5787906",
    ),
    ExpressionTestCase(
        "arg_missing_input",
        expression={"$firstN": {"n": 2}},
        error_code=N_ACCUMULATOR_MISSING_INPUT_FIRSTN_FAMILY_ERROR,
        msg="Should reject an argument without input with error 5787907",
    ),
    ExpressionTestCase(
        "arg_unknown_field",
        expression={"$firstN": {"n": 2, "input": [8, 6, 7], "z": 1}},
        error_code=N_ACCUMULATOR_UNKNOWN_FIELD_FIRSTN_FAMILY_ERROR,
        msg="Should reject an argument with an unknown field with error 5787901",
    ),
    ExpressionTestCase(
        "arg_not_object",
        expression={"$firstN": 2},
        error_code=N_ARRAY_EXPR_NON_OBJECT_ARG_ERROR,
        msg="Should reject a scalar argument with error 5787801",
    ),
    ExpressionTestCase(
        "arg_empty_object",
        expression={"$firstN": {}},
        error_code=N_ACCUMULATOR_MISSING_N_FIRSTN_FAMILY_ERROR,
        msg="Should reject an empty argument object with error 5787906",
    ),
    ExpressionTestCase(
        "arg_null",
        expression={"$firstN": None},
        error_code=N_ARRAY_EXPR_NON_OBJECT_ARG_ERROR,
        msg="Should reject a null argument with error 5787801",
    ),
    ExpressionTestCase(
        "arg_array",
        expression={"$firstN": [2, [1]]},
        error_code=N_ARRAY_EXPR_NON_OBJECT_ARG_ERROR,
        msg="Should reject an array argument with error 5787801",
    ),
    ExpressionTestCase(
        "arg_sort_by_field",
        expression={"$firstN": {"n": 2, "input": [8, 6, 7], "sortBy": {"a": 1}}},
        error_code=N_ACCUMULATOR_UNKNOWN_FIELD_FIRSTN_FAMILY_ERROR,
        msg=(
            "Should reject an argument with the sortBy field of the sorting accumulators with "
            "error 5787901"
        ),
    ),
]

FIRSTN_ERRORS_TESTS = (
    FIRSTN_N_NULL_AND_MISSING_ERRORS_TESTS
    + FIRSTN_N_NON_NUMERIC_ERRORS_TESTS
    + FIRSTN_N_NON_POSITIVE_ERRORS_TESTS
    + FIRSTN_N_NON_INTEGRAL_ERRORS_TESTS
    + FIRSTN_N_NON_FINITE_ERRORS_TESTS
    + FIRSTN_N_OUT_OF_RANGE_ERRORS_TESTS
    + FIRSTN_INPUT_NULL_AND_MISSING_ERRORS_TESTS
    + FIRSTN_INPUT_NON_ARRAY_ERRORS_TESTS
    + FIRSTN_ARGUMENT_SHAPE_ERRORS_TESTS
)


@pytest.mark.parametrize("test", pytest_params(FIRSTN_ERRORS_TESTS))
def test_firstN_errors(collection, test):
    """Test $firstN errors for literal and field-path arguments."""
    result = execute_expression_with_insert(collection, test.expression, test.doc)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
