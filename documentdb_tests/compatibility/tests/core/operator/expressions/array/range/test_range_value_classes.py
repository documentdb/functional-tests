"""
$range results.

Tests $range results, grouped by property: Operand Value Classes.
"""

import pytest
from bson import Int64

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
RANGE_OPERAND_VALUE_CLASSES_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "long_and_long_gives_array",
        expression={"$range": [Int64(15), Int64(25)]},
        expected=[15, 16, 17, 18, 19, 20, 21, 22, 23, 24],
        msg=(
            "Should return the array [15, 16, 17, 18, 19, 20, 21, 22, 23, 24] for long and long "
            "operands, giving an array result"
        ),
    ),
    ExpressionTestCase(
        "long_and_int32_and_int32_gives_array",
        expression={"$range": [Int64(15), "$a", 1]},
        doc={"a": 25},
        expected=[15, 16, 17, 18, 19, 20, 21, 22, 23, 24],
        msg=(
            "Should return the array [15, 16, 17, 18, 19, 20, 21, 22, 23, 24] for long and int32 "
            "and int32 operands, giving an array result"
        ),
    ),
    ExpressionTestCase(
        "long_and_long_and_long_gives_array",
        expression={"$range": [Int64(15), Int64(25), Int64(1)]},
        expected=[15, 16, 17, 18, 19, 20, 21, 22, 23, 24],
        msg=(
            "Should return the array [15, 16, 17, 18, 19, 20, 21, 22, 23, 24] for long and long "
            "and long operands, giving an array result"
        ),
    ),
    ExpressionTestCase(
        "long_and_int32_gives_array",
        expression={"$range": [Int64(15), "$a"]},
        doc={"a": 25},
        expected=[15, 16, 17, 18, 19, 20, 21, 22, 23, 24],
        msg=(
            "Should return the array [15, 16, 17, 18, 19, 20, 21, 22, 23, 24] for long and int32 "
            "operands, giving an array result"
        ),
    ),
    ExpressionTestCase(
        "expression_and_int32_and_int32_gives_array",
        expression={"$range": [{"$sum": [1, -30]}, -21, 19]},
        expected=[-29],
        msg=(
            "Should return the array [-29] for expression and int32 and int32 operands, giving an"
            " array result"
        ),
    ),
    ExpressionTestCase(
        "int32_and_expression_and_int32_gives_array",
        expression={"$range": [-29, {"$sum": [1, -22]}, 19]},
        expected=[-29],
        msg=(
            "Should return the array [-29] for int32 and expression and int32 operands, giving an"
            " array result"
        ),
    ),
    ExpressionTestCase(
        "int32_and_int32_and_expression_gives_array",
        expression={"$range": [-29, -21, {"$sum": [1, 18]}]},
        expected=[-29],
        msg=(
            "Should return the array [-29] for int32 and int32 and expression operands, giving an"
            " array result"
        ),
    ),
]

RANGE_BASIC_TESTS = RANGE_OPERAND_VALUE_CLASSES_BASIC_TESTS


@pytest.mark.parametrize("test", pytest_params(RANGE_BASIC_TESTS))
def test_range_basic(collection, test):
    """Test $range results for literal and field-path arguments."""
    result = execute_expression_with_insert(collection, test.expression, test.doc)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
