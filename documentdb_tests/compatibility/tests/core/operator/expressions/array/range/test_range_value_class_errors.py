"""
$range errors.

Tests that $range rejects a result array above the size limit (10334), a wrong argument
count (28667), a non-numeric end (34445), a non-integral end (34446), a non-numeric step
(34447), a non-integral step (34448) and a zero step (34449).
"""

import pytest
from bson import Decimal128, Int64, MinKey

from documentdb_tests.compatibility.tests.core.operator.expressions.utils.expression_test_case import (  # noqa: E501
    ExpressionTestCase,
)
from documentdb_tests.compatibility.tests.core.operator.expressions.utils.utils import (
    assert_expression_result,
    execute_expression_with_insert,
)
from documentdb_tests.framework.error_codes import (
    BSON_OBJECT_TOO_LARGE_ERROR,
    EXPRESSION_ARITY_ERROR,
    RANGE_END_NOT_INT32_ERROR,
    RANGE_END_NOT_NUMERIC_ERROR,
    RANGE_STEP_NOT_INT32_ERROR,
    RANGE_STEP_NOT_NUMERIC_ERROR,
    RANGE_STEP_ZERO_ERROR,
)
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_constants import (
    DECIMAL128_INFINITY,
    DECIMAL128_NAN,
    FLOAT_INFINITY,
    FLOAT_NAN,
    FLOAT_NEGATIVE_INFINITY,
)

# Property [Cap]: a result with more elements than the cap is rejected.
RANGE_CAP_ERRORS_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "one_past_element_cap",
        expression={"$range": [0, 4194304]},
        error_code=BSON_OBJECT_TOO_LARGE_ERROR,
        msg="Should reject a range with 4194304 elements with error 10334",
    ),
    ExpressionTestCase(
        "step_two_one_past_element_cap",
        expression={"$range": [0, 8388610, 2]},
        error_code=BSON_OBJECT_TOO_LARGE_ERROR,
        msg="Should reject a range with a positive step and 4194305 elements with error 10334",
    ),
    ExpressionTestCase(
        "negative_step_one_past_element_cap",
        expression={"$range": [4194304, 0, -1]},
        error_code=BSON_OBJECT_TOO_LARGE_ERROR,
        msg="Should reject a range with a negative step and 4194304 elements with error 10334",
    ),
]

# Property [Operand Value Classes]: each operand and result value class gives its result type and
# value.
RANGE_OPERAND_VALUE_CLASSES_ERRORS_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "int32_zero_and_int32_and_double_and_int32_rejected_as_expression_arity",
        expression={"$range": [0, 20, "$a", 1]},
        doc={"a": 1.5},
        error_code=EXPRESSION_ARITY_ERROR,
        msg=(
            "Should reject int32 zero and int32 and double and int32 operands, rejected with "
            "expression arity with error 28667"
        ),
    ),
    ExpressionTestCase(
        "int32_and_int32_and_int32_zero_rejected_as_range_step_zero",
        expression={"$range": [1, 1, 0]},
        error_code=RANGE_STEP_ZERO_ERROR,
        msg=(
            "Should reject int32 and int32 and int32 zero operands, rejected with range step zero"
            " with error 34449"
        ),
    ),
    ExpressionTestCase(
        "int32_and_int32_and_long_zero_rejected_as_range_step_zero",
        expression={"$range": [1, 1, Int64(0)]},
        error_code=RANGE_STEP_ZERO_ERROR,
        msg=(
            "Should reject int32 and int32 and long zero operands, rejected with range step zero "
            "with error 34449"
        ),
    ),
    ExpressionTestCase(
        "int32_and_int32_and_decimal128_zero_rejected_as_range_step_zero",
        expression={"$range": [1, 1, Decimal128("0")]},
        error_code=RANGE_STEP_ZERO_ERROR,
        msg=(
            "Should reject int32 and int32 and Decimal128 zero operands, rejected with range step"
            " zero with error 34449"
        ),
    ),
    ExpressionTestCase(
        "array_of_int32_rejected_as_expression_arity",
        expression={"$range": "$a"},
        doc={"a": [1, 12, 13]},
        error_code=EXPRESSION_ARITY_ERROR,
        msg=(
            "Should reject array of int32 operands, rejected with expression arity with error "
            "28667"
        ),
    ),
    ExpressionTestCase(
        "string_rejected_as_expression_arity",
        expression={"$range": "$a"},
        doc={"a": "fge"},
        error_code=EXPRESSION_ARITY_ERROR,
        msg="Should reject string operands, rejected with expression arity with error 28667",
    ),
    ExpressionTestCase(
        "null_rejected_as_expression_arity",
        expression={"$range": None},
        error_code=EXPRESSION_ARITY_ERROR,
        msg="Should reject null operands, rejected with expression arity with error 28667",
    ),
    ExpressionTestCase(
        "array_of_int32_and_int32_and_int32_and_int32_rejected_as_expression_arit",
        expression={"$range": [[1, 12], 1, 12, 13]},
        error_code=EXPRESSION_ARITY_ERROR,
        msg=(
            "Should reject array of int32 and int32 and int32 and int32 operands, rejected with "
            "expression arity with error 28667"
        ),
    ),
    ExpressionTestCase(
        "int32_and_array_of_int32_rejected_as_range_end_not_numeric",
        expression={"$range": [12, [22]]},
        error_code=RANGE_END_NOT_NUMERIC_ERROR,
        msg=(
            "Should reject int32 and array of int32 operands, rejected with range end not numeric"
            " with error 34445"
        ),
    ),
    ExpressionTestCase(
        "int32_and_document_rejected_as_range_end_not_numeric",
        expression={"$range": [12, {"a": 1}]},
        error_code=RANGE_END_NOT_NUMERIC_ERROR,
        msg=(
            "Should reject int32 and document operands, rejected with range end not numeric with "
            "error 34445"
        ),
    ),
    ExpressionTestCase(
        "int32_and_string_rejected_as_range_end_not_numeric",
        expression={"$range": [12, "fnf"]},
        error_code=RANGE_END_NOT_NUMERIC_ERROR,
        msg=(
            "Should reject int32 and string operands, rejected with range end not numeric with "
            "error 34445"
        ),
    ),
    ExpressionTestCase(
        "int32_and_minkey_or_maxkey_rejected_as_range_end_not_numeric",
        expression={"$range": [12, MinKey()]},
        error_code=RANGE_END_NOT_NUMERIC_ERROR,
        msg=(
            "Should reject int32 and MinKey or MaxKey operands, rejected with range end not "
            "numeric with error 34445"
        ),
    ),
    ExpressionTestCase(
        "int32_and_null_rejected_as_range_end_not_numeric",
        expression={"$range": [12, None]},
        error_code=RANGE_END_NOT_NUMERIC_ERROR,
        msg=(
            "Should reject int32 and null operands, rejected with range end not numeric with "
            "error 34445"
        ),
    ),
    ExpressionTestCase(
        "int32_and_missing_field_rejected_as_range_end_not_numeric",
        expression={"$range": [12, "$a_absent"]},
        error_code=RANGE_END_NOT_NUMERIC_ERROR,
        msg=(
            "Should reject int32 and missing field operands, rejected with range end not numeric "
            "with error 34445"
        ),
    ),
    ExpressionTestCase(
        "int32_and_double_rejected_as_range_end_not_int32",
        expression={"$range": [12, 0.5]},
        error_code=RANGE_END_NOT_INT32_ERROR,
        msg=(
            "Should reject int32 and double operands, rejected with range end not int32 with "
            "error 34446"
        ),
    ),
    ExpressionTestCase(
        "int32_and_long_rejected_as_range_end_not_int32",
        expression={"$range": [12, 2147483648]},
        error_code=RANGE_END_NOT_INT32_ERROR,
        msg=(
            "Should reject int32 and long operands, rejected with range end not int32 with error "
            "34446"
        ),
    ),
    ExpressionTestCase(
        "int32_and_nan_rejected_as_range_end_not_int32",
        expression={"$range": [12, FLOAT_NAN]},
        error_code=RANGE_END_NOT_INT32_ERROR,
        msg=(
            "Should reject int32 and NaN operands, rejected with range end not int32 with error "
            "34446"
        ),
    ),
    ExpressionTestCase(
        "int32_and_infinity_rejected_as_range_end_not_int32",
        expression={"$range": [12, FLOAT_INFINITY]},
        error_code=RANGE_END_NOT_INT32_ERROR,
        msg=(
            "Should reject int32 and Infinity operands, rejected with range end not int32 with "
            "error 34446"
        ),
    ),
    ExpressionTestCase(
        "int32_and_negative_infinity_rejected_as_range_end_not_int32",
        expression={"$range": [12, FLOAT_NEGATIVE_INFINITY]},
        error_code=RANGE_END_NOT_INT32_ERROR,
        msg=(
            "Should reject int32 and -Infinity operands, rejected with range end not int32 with "
            "error 34446"
        ),
    ),
    ExpressionTestCase(
        "int32_and_decimal128_rejected_as_range_end_not_int32",
        expression={"$range": [12, Decimal128("0.5")]},
        error_code=RANGE_END_NOT_INT32_ERROR,
        msg=(
            "Should reject int32 and Decimal128 operands, rejected with range end not int32 with "
            "error 34446"
        ),
    ),
    ExpressionTestCase(
        "int32_and_decimal128_infinity_rejected_as_range_end_not_int32",
        expression={"$range": [12, DECIMAL128_INFINITY]},
        error_code=RANGE_END_NOT_INT32_ERROR,
        msg=(
            "Should reject int32 and Decimal128 Infinity operands, rejected with range end not "
            "int32 with error 34446"
        ),
    ),
    ExpressionTestCase(
        "int32_and_decimal128_nan_rejected_as_range_end_not_int32",
        expression={"$range": [12, DECIMAL128_NAN]},
        error_code=RANGE_END_NOT_INT32_ERROR,
        msg=(
            "Should reject int32 and Decimal128 NaN operands, rejected with range end not int32 "
            "with error 34446"
        ),
    ),
    ExpressionTestCase(
        "int32_and_array_of_int32_and_int32_rejected_as_range_end_not_numeric",
        expression={"$range": [12, [22], 12]},
        error_code=RANGE_END_NOT_NUMERIC_ERROR,
        msg=(
            "Should reject int32 and array of int32 and int32 operands, rejected with range end "
            "not numeric with error 34445"
        ),
    ),
    ExpressionTestCase(
        "int32_and_document_and_int32_rejected_as_range_end_not_numeric",
        expression={"$range": [12, {"a": 1}, 12]},
        error_code=RANGE_END_NOT_NUMERIC_ERROR,
        msg=(
            "Should reject int32 and document and int32 operands, rejected with range end not "
            "numeric with error 34445"
        ),
    ),
    ExpressionTestCase(
        "int32_and_string_and_int32_rejected_as_range_end_not_numeric",
        expression={"$range": [12, "fnf", 12]},
        error_code=RANGE_END_NOT_NUMERIC_ERROR,
        msg=(
            "Should reject int32 and string and int32 operands, rejected with range end not "
            "numeric with error 34445"
        ),
    ),
    ExpressionTestCase(
        "int32_and_minkey_or_maxkey_and_int32_rejected_as_range_end_not_numeric",
        expression={"$range": [12, MinKey(), 12]},
        error_code=RANGE_END_NOT_NUMERIC_ERROR,
        msg=(
            "Should reject int32 and MinKey or MaxKey and int32 operands, rejected with range end"
            " not numeric with error 34445"
        ),
    ),
    ExpressionTestCase(
        "int32_and_null_and_int32_rejected_as_range_end_not_numeric",
        expression={"$range": [12, None, 12]},
        error_code=RANGE_END_NOT_NUMERIC_ERROR,
        msg=(
            "Should reject int32 and null and int32 operands, rejected with range end not numeric"
            " with error 34445"
        ),
    ),
    ExpressionTestCase(
        "int32_and_missing_field_and_int32_rejected_as_range_end_not_numeric",
        expression={"$range": [12, "$a_absent", 12]},
        error_code=RANGE_END_NOT_NUMERIC_ERROR,
        msg=(
            "Should reject int32 and missing field and int32 operands, rejected with range end "
            "not numeric with error 34445"
        ),
    ),
    ExpressionTestCase(
        "int32_and_double_and_int32_rejected_as_range_end_not_int32",
        expression={"$range": [12, 0.5, 12]},
        error_code=RANGE_END_NOT_INT32_ERROR,
        msg=(
            "Should reject int32 and double and int32 operands, rejected with range end not int32"
            " with error 34446"
        ),
    ),
    ExpressionTestCase(
        "int32_and_long_and_int32_rejected_as_range_end_not_int32",
        expression={"$range": [12, 2147483648, 12]},
        error_code=RANGE_END_NOT_INT32_ERROR,
        msg=(
            "Should reject int32 and long and int32 operands, rejected with range end not int32 "
            "with error 34446"
        ),
    ),
    ExpressionTestCase(
        "int32_and_nan_and_int32_rejected_as_range_end_not_int32",
        expression={"$range": [12, FLOAT_NAN, 12]},
        error_code=RANGE_END_NOT_INT32_ERROR,
        msg=(
            "Should reject int32 and NaN and int32 operands, rejected with range end not int32 "
            "with error 34446"
        ),
    ),
    ExpressionTestCase(
        "int32_and_infinity_and_int32_rejected_as_range_end_not_int32",
        expression={"$range": [12, FLOAT_INFINITY, 12]},
        error_code=RANGE_END_NOT_INT32_ERROR,
        msg=(
            "Should reject int32 and Infinity and int32 operands, rejected with range end not "
            "int32 with error 34446"
        ),
    ),
    ExpressionTestCase(
        "int32_and_negative_infinity_and_int32_rejected_as_range_end_not_int32",
        expression={"$range": [12, FLOAT_NEGATIVE_INFINITY, 12]},
        error_code=RANGE_END_NOT_INT32_ERROR,
        msg=(
            "Should reject int32 and -Infinity and int32 operands, rejected with range end not "
            "int32 with error 34446"
        ),
    ),
    ExpressionTestCase(
        "int32_and_int32_and_array_of_int32_rejected_as_range_step_not_numeric",
        expression={"$range": [12, 12, [22]]},
        error_code=RANGE_STEP_NOT_NUMERIC_ERROR,
        msg=(
            "Should reject int32 and int32 and array of int32 operands, rejected with range step "
            "not numeric with error 34447"
        ),
    ),
    ExpressionTestCase(
        "int32_and_int32_and_document_rejected_as_range_step_not_numeric",
        expression={"$range": [12, 12, {"a": 1}]},
        error_code=RANGE_STEP_NOT_NUMERIC_ERROR,
        msg=(
            "Should reject int32 and int32 and document operands, rejected with range step not "
            "numeric with error 34447"
        ),
    ),
    ExpressionTestCase(
        "int32_and_int32_and_string_rejected_as_range_step_not_numeric",
        expression={"$range": [12, 12, "fnf"]},
        error_code=RANGE_STEP_NOT_NUMERIC_ERROR,
        msg=(
            "Should reject int32 and int32 and string operands, rejected with range step not "
            "numeric with error 34447"
        ),
    ),
    ExpressionTestCase(
        "int32_and_int32_and_minkey_or_maxkey_rejected_as_range_step_not_numeric",
        expression={"$range": [12, 12, MinKey()]},
        error_code=RANGE_STEP_NOT_NUMERIC_ERROR,
        msg=(
            "Should reject int32 and int32 and MinKey or MaxKey operands, rejected with range "
            "step not numeric with error 34447"
        ),
    ),
    ExpressionTestCase(
        "int32_and_int32_and_null_rejected_as_range_step_not_numeric",
        expression={"$range": [12, 12, None]},
        error_code=RANGE_STEP_NOT_NUMERIC_ERROR,
        msg=(
            "Should reject int32 and int32 and null operands, rejected with range step not "
            "numeric with error 34447"
        ),
    ),
    ExpressionTestCase(
        "int32_and_int32_and_missing_field_rejected_as_range_step_not_numeric",
        expression={"$range": [12, 12, "$a_absent"]},
        error_code=RANGE_STEP_NOT_NUMERIC_ERROR,
        msg=(
            "Should reject int32 and int32 and missing field operands, rejected with range step "
            "not numeric with error 34447"
        ),
    ),
    ExpressionTestCase(
        "int32_and_int32_and_double_rejected_as_range_step_not_int32",
        expression={"$range": [12, 12, 0.5]},
        error_code=RANGE_STEP_NOT_INT32_ERROR,
        msg=(
            "Should reject int32 and int32 and double operands, rejected with range step not "
            "int32 with error 34448"
        ),
    ),
    ExpressionTestCase(
        "int32_and_int32_and_long_rejected_as_range_step_not_int32",
        expression={"$range": [12, 12, 2147483648]},
        error_code=RANGE_STEP_NOT_INT32_ERROR,
        msg=(
            "Should reject int32 and int32 and long operands, rejected with range step not int32 "
            "with error 34448"
        ),
    ),
    ExpressionTestCase(
        "int32_and_int32_and_nan_rejected_as_range_step_not_int32",
        expression={"$range": [12, 12, FLOAT_NAN]},
        error_code=RANGE_STEP_NOT_INT32_ERROR,
        msg=(
            "Should reject int32 and int32 and NaN operands, rejected with range step not int32 "
            "with error 34448"
        ),
    ),
    ExpressionTestCase(
        "int32_and_int32_and_infinity_rejected_as_range_step_not_int32",
        expression={"$range": [12, 12, FLOAT_INFINITY]},
        error_code=RANGE_STEP_NOT_INT32_ERROR,
        msg=(
            "Should reject int32 and int32 and Infinity operands, rejected with range step not "
            "int32 with error 34448"
        ),
    ),
    ExpressionTestCase(
        "int32_and_int32_and_negative_infinity_rejected_as_range_step_not_int32",
        expression={"$range": [12, 12, FLOAT_NEGATIVE_INFINITY]},
        error_code=RANGE_STEP_NOT_INT32_ERROR,
        msg=(
            "Should reject int32 and int32 and -Infinity operands, rejected with range step not "
            "int32 with error 34448"
        ),
    ),
    ExpressionTestCase(
        "int32_and_int32_and_decimal128_rejected_as_range_step_not_int32",
        expression={"$range": [12, 12, Decimal128("0.5")]},
        error_code=RANGE_STEP_NOT_INT32_ERROR,
        msg=(
            "Should reject int32 and int32 and Decimal128 operands, rejected with range step not "
            "int32 with error 34448"
        ),
    ),
    ExpressionTestCase(
        "int32_and_int32_and_decimal128_infinity_rejected_as_range_step_not_int32",
        expression={"$range": [12, 12, DECIMAL128_INFINITY]},
        error_code=RANGE_STEP_NOT_INT32_ERROR,
        msg=(
            "Should reject int32 and int32 and Decimal128 Infinity operands, rejected with range "
            "step not int32 with error 34448"
        ),
    ),
    ExpressionTestCase(
        "int32_and_int32_and_decimal128_nan_rejected_as_range_step_not_int32",
        expression={"$range": [12, 12, DECIMAL128_NAN]},
        error_code=RANGE_STEP_NOT_INT32_ERROR,
        msg=(
            "Should reject int32 and int32 and Decimal128 NaN operands, rejected with range step "
            "not int32 with error 34448"
        ),
    ),
]

RANGE_ERRORS_TESTS = RANGE_CAP_ERRORS_TESTS + RANGE_OPERAND_VALUE_CLASSES_ERRORS_TESTS


@pytest.mark.parametrize("test", pytest_params(RANGE_ERRORS_TESTS))
def test_range_errors(collection, test):
    """Test $range errors for literal and field-path arguments."""
    result = execute_expression_with_insert(collection, test.expression, test.doc)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
