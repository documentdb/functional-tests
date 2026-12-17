"""
$range errors.

Tests that $range rejects a result array above the size limit (10334), an argument that is
not an array of two or three operands (28667) and a Decimal128 NaN end (34446).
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
    BSON_OBJECT_TOO_LARGE_ERROR,
    EXPRESSION_ARITY_ERROR,
    RANGE_END_NOT_INT32_ERROR,
)
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_constants import (
    DECIMAL128_NAN,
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

# Property [Argument Shape]: an argument that is not an array of two or three operands is
# rejected, and a Decimal128 NaN end is rejected as not int32.
RANGE_ARGUMENT_SHAPE_ERRORS_TESTS: list[ExpressionTestCase] = [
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
        "int32_and_decimal128_nan_rejected_as_range_end_not_int32",
        expression={"$range": [12, DECIMAL128_NAN]},
        error_code=RANGE_END_NOT_INT32_ERROR,
        msg=(
            "Should reject int32 and Decimal128 NaN operands, rejected with range end not int32 "
            "with error 34446"
        ),
    ),
]

RANGE_ERRORS_TESTS = RANGE_CAP_ERRORS_TESTS + RANGE_ARGUMENT_SHAPE_ERRORS_TESTS


@pytest.mark.parametrize("test", pytest_params(RANGE_ERRORS_TESTS))
def test_range_errors(collection, test):
    """Test $range errors for literal and field-path arguments."""
    result = execute_expression_with_insert(collection, test.expression, test.doc)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
