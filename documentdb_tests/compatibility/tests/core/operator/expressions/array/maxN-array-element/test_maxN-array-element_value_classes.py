"""
$maxN results.

Tests $maxN results, grouped by property: Operand Value Classes.
"""

import pytest

from documentdb_tests.compatibility.tests.core.operator.expressions.utils.expression_test_case import (  # noqa: E501
    ExpressionTestCase,
)
from documentdb_tests.compatibility.tests.core.operator.expressions.utils.utils import (
    assert_expression_result,
    execute_expression_with_insert,
)
from documentdb_tests.framework.parametrize import pytest_params

# Property [Operand Value Classes]: each operand and result value class gives its result type and
# value.
MAXN_OPERAND_VALUE_CLASSES_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "array_of_int32_and_string_and_int32_gives_array",
        expression={"$maxN": {"input": "$a", "n": 12}},
        doc={"a": [7, "2", 7, 19]},
        expected=["2", 19, 7, 7],
        msg=(
            "Should return the array ['2', 19, 7, 7] for array of int32 and string and int32 "
            "operands, giving an array result"
        ),
    ),
]

MAXN_BASIC_TESTS = MAXN_OPERAND_VALUE_CLASSES_BASIC_TESTS


@pytest.mark.parametrize("test", pytest_params(MAXN_BASIC_TESTS))
def test_maxN_basic(collection, test):
    """Test $maxN results for literal and field-path arguments."""
    result = execute_expression_with_insert(collection, test.expression, test.doc)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
