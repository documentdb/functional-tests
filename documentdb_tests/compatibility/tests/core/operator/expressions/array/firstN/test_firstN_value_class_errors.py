"""
$firstN errors.

Tests that $firstN rejects an n outside the long range (31109), a non-numeric n
(5787902), a non-integral n (5787903) and a non-array input (5788200).
"""

import pytest

from documentdb_tests.compatibility.tests.core.operator.expressions.utils.expression_test_case import (  # noqa: E501
    ExpressionTestCase,
)
from documentdb_tests.compatibility.tests.core.operator.expressions.utils.utils import (
    assert_expression_result,
    execute_expression_with_insert,
)
from documentdb_tests.framework.error_codes import (
    N_ACCUMULATOR_N_NON_INTEGRAL_ERROR,
    N_ACCUMULATOR_N_NON_NUMERIC_ERROR,
    N_ARRAY_EXPR_INPUT_NOT_ARRAY_ERROR,
    OUT_OF_RANGE_CONVERSION_ERROR,
)
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_constants import (
    FLOAT_INFINITY,
    FLOAT_NAN,
    FLOAT_NEGATIVE_INFINITY,
)

# Property [Count Formatting]: an invalid count is rejected with its value in the message.
FIRSTN_COUNT_FORMATTING_ERRORS_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "fractional_n",
        expression={"$firstN": {"input": [1, 2, 3], "n": 1.5}},
        error_code=N_ACCUMULATOR_N_NON_INTEGRAL_ERROR,
        msg="Should reject a fractional double n with error 5787903",
    ),
    ExpressionTestCase(
        "nan_n",
        expression={"$firstN": {"input": [1, 2, 3], "n": FLOAT_NAN}},
        error_code=OUT_OF_RANGE_CONVERSION_ERROR,
        msg="Should reject a NaN n with error 31109",
    ),
    ExpressionTestCase(
        "infinity_n",
        expression={"$firstN": {"input": [1, 2, 3], "n": FLOAT_INFINITY}},
        error_code=OUT_OF_RANGE_CONVERSION_ERROR,
        msg="Should reject an Infinity n with error 31109",
    ),
    ExpressionTestCase(
        "negative_infinity_n",
        expression={"$firstN": {"input": [1, 2, 3], "n": FLOAT_NEGATIVE_INFINITY}},
        error_code=OUT_OF_RANGE_CONVERSION_ERROR,
        msg="Should reject a -Infinity n with error 31109",
    ),
    ExpressionTestCase(
        "string_n",
        expression={"$firstN": {"input": [1, 2, 3], "n": "a"}},
        error_code=N_ACCUMULATOR_N_NON_NUMERIC_ERROR,
        msg="Should reject a string n with error 5787902",
    ),
]

# Property [Operand Value Classes]: each operand and result value class gives its result type and
# value.
FIRSTN_OPERAND_VALUE_CLASSES_ERRORS_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "missing_field_and_int32_rejected_as_n_array_expr_input_not_array",
        expression={"$firstN": {"input": "$a_absent", "n": 12}},
        error_code=N_ARRAY_EXPR_INPUT_NOT_ARRAY_ERROR,
        msg=(
            "Should reject missing field and int32 operands, rejected with n array expr input not"
            " array with error 5788200"
        ),
    ),
]

FIRSTN_ERRORS_TESTS = (
    FIRSTN_COUNT_FORMATTING_ERRORS_TESTS + FIRSTN_OPERAND_VALUE_CLASSES_ERRORS_TESTS
)


@pytest.mark.parametrize("test", pytest_params(FIRSTN_ERRORS_TESTS))
def test_firstN_errors(collection, test):
    """Test $firstN errors for literal arguments."""
    result = execute_expression_with_insert(collection, test.expression, test.doc)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
