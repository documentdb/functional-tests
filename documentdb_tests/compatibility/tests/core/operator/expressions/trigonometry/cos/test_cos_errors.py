"""
$cos errors.

Tests that $cos rejects a wrong argument count (16020), non-numeric input (28765) and
out-of-range input (50989).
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
    EXPRESSION_TYPE_MISMATCH_ERROR,
    NON_NUMERIC_TYPE_MISMATCH_ERROR,
    TRIG_INPUT_OUT_OF_RANGE_ERROR,
)
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_constants import (
    DECIMAL128_INFINITY,
    DECIMAL128_NEGATIVE_INFINITY,
    DOUBLE_HALF,
    FLOAT_INFINITY,
    FLOAT_NEGATIVE_INFINITY,
)

COS_ERRORS_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "double_infinity",
        expression={"$cos": FLOAT_INFINITY},
        error_code=TRIG_INPUT_OUT_OF_RANGE_ERROR,
        msg="Should reject double Infinity with error 50989",
    ),
    ExpressionTestCase(
        "double_negative_infinity",
        expression={"$cos": FLOAT_NEGATIVE_INFINITY},
        error_code=TRIG_INPUT_OUT_OF_RANGE_ERROR,
        msg="Should reject double -Infinity with error 50989",
    ),
    ExpressionTestCase(
        "decimal128_infinity",
        expression={"$cos": DECIMAL128_INFINITY},
        error_code=TRIG_INPUT_OUT_OF_RANGE_ERROR,
        msg="Should reject Decimal128 Infinity with error 50989",
    ),
    ExpressionTestCase(
        "decimal128_negative_infinity",
        expression={"$cos": DECIMAL128_NEGATIVE_INFINITY},
        error_code=TRIG_INPUT_OUT_OF_RANGE_ERROR,
        msg="Should reject Decimal128 -Infinity with error 50989",
    ),
    ExpressionTestCase(
        "double_infinity_field",
        expression={"$cos": "$v"},
        doc={"v": FLOAT_INFINITY},
        error_code=TRIG_INPUT_OUT_OF_RANGE_ERROR,
        msg="Should reject double Infinity read from a field with error 50989",
    ),
    ExpressionTestCase(
        "decimal128_infinity_field",
        expression={"$cos": "$v"},
        doc={"v": DECIMAL128_INFINITY},
        error_code=TRIG_INPUT_OUT_OF_RANGE_ERROR,
        msg="Should reject Decimal128 Infinity read from a field with error 50989",
    ),
    ExpressionTestCase(
        "arity_zero_args",
        expression={"$cos": []},
        error_code=EXPRESSION_TYPE_MISMATCH_ERROR,
        msg="Should reject an empty argument array with error 16020",
    ),
    ExpressionTestCase(
        "arity_two_args",
        expression={"$cos": [1, 2]},
        error_code=EXPRESSION_TYPE_MISMATCH_ERROR,
        msg="Should reject two arguments with error 16020",
    ),
    ExpressionTestCase(
        "arity_three_args",
        expression={"$cos": [1, 2, 3]},
        error_code=EXPRESSION_TYPE_MISMATCH_ERROR,
        msg="Should reject three arguments with error 16020",
    ),
    ExpressionTestCase(
        "arity_two_nulls",
        expression={"$cos": [None, None]},
        error_code=EXPRESSION_TYPE_MISMATCH_ERROR,
        msg="Should reject two null arguments with error 16020",
    ),
    ExpressionTestCase(
        "nested_array_arg",
        expression={"$cos": [[DOUBLE_HALF]]},
        error_code=NON_NUMERIC_TYPE_MISMATCH_ERROR,
        msg="Should reject an array argument inside the argument array with error 28765",
    ),
    ExpressionTestCase(
        "array_field",
        expression={"$cos": "$v"},
        doc={"v": [DOUBLE_HALF]},
        error_code=NON_NUMERIC_TYPE_MISMATCH_ERROR,
        msg="Should reject a field holding an array with error 28765",
    ),
]


@pytest.mark.parametrize("test", pytest_params(COS_ERRORS_TESTS))
def test_cos_errors(collection, test):
    """Test $cos errors for literal and field-path arguments."""
    result = execute_expression_with_insert(collection, test.expression, test.doc)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
