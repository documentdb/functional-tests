"""
$atan errors.

Tests that $atan rejects a wrong argument count (16020) and non-numeric input (28765).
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
)
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_constants import (
    DOUBLE_HALF,
)

# Property [Expression Types]: field paths, self-nesting, object and array expressions as input.
ATAN_EXPRESSION_TYPES_ERRORS_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "object_expression",
        expression={"$atan": {"a": "$v"}},
        doc={"v": DOUBLE_HALF},
        error_code=NON_NUMERIC_TYPE_MISMATCH_ERROR,
        msg="Should reject an object expression with error 28765",
    ),
    ExpressionTestCase(
        "composite_array_path",
        expression={"$atan": "$a.b"},
        doc={"a": [{"b": DOUBLE_HALF}, {"b": DOUBLE_HALF}]},
        error_code=NON_NUMERIC_TYPE_MISMATCH_ERROR,
        msg="Should reject a field path resolving to an array of values with error 28765",
    ),
    ExpressionTestCase(
        "nested_array_arg",
        expression={"$atan": [[DOUBLE_HALF]]},
        error_code=NON_NUMERIC_TYPE_MISMATCH_ERROR,
        msg="Should reject an array argument inside the argument array with error 28765",
    ),
    ExpressionTestCase(
        "array_field",
        expression={"$atan": "$v"},
        doc={"v": [DOUBLE_HALF]},
        error_code=NON_NUMERIC_TYPE_MISMATCH_ERROR,
        msg="Should reject a field holding an array with error 28765",
    ),
]

# Property [Arity]: the operator takes exactly the documented number of arguments.
ATAN_ARITY_ERRORS_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "arity_zero_args",
        expression={"$atan": []},
        error_code=EXPRESSION_TYPE_MISMATCH_ERROR,
        msg="Should reject an empty argument array with error 16020",
    ),
    ExpressionTestCase(
        "arity_two_args",
        expression={"$atan": [1, 2]},
        error_code=EXPRESSION_TYPE_MISMATCH_ERROR,
        msg="Should reject two arguments with error 16020",
    ),
    ExpressionTestCase(
        "arity_three_args",
        expression={"$atan": [1, 2, 3]},
        error_code=EXPRESSION_TYPE_MISMATCH_ERROR,
        msg="Should reject three arguments with error 16020",
    ),
    ExpressionTestCase(
        "arity_two_nulls",
        expression={"$atan": [None, None]},
        error_code=EXPRESSION_TYPE_MISMATCH_ERROR,
        msg="Should reject two null arguments with error 16020",
    ),
]

ATAN_ERRORS_TESTS = ATAN_EXPRESSION_TYPES_ERRORS_TESTS + ATAN_ARITY_ERRORS_TESTS


@pytest.mark.parametrize("test", pytest_params(ATAN_ERRORS_TESTS))
def test_atan_errors(collection, test):
    """Test $atan errors for literal and field-path arguments."""
    result = execute_expression_with_insert(collection, test.expression, test.doc)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
