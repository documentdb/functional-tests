"""
$minN results.

Tests $minN results, grouped by property: Operand Value Classes.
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
MINN_OPERAND_VALUE_CLASSES_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "array_of_int32_and_string_and_int32_gives_array",
        expression={"$minN": {"input": "$a", "n": 12}},
        doc={"a": [7, "2", 7, 19]},
        expected=[7, 7, 19, "2"],
        msg=(
            "Should return the array [7, 7, 19, '2'] for array of int32 and string and int32 "
            "operands, giving an array result"
        ),
    ),
]

MINN_BASIC_TESTS = MINN_OPERAND_VALUE_CLASSES_BASIC_TESTS


@pytest.mark.parametrize("test", pytest_params(MINN_BASIC_TESTS))
def test_minN_basic(collection, test):
    """Test $minN results for literal and field-path arguments."""
    result = execute_expression_with_insert(collection, test.expression, test.doc)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
