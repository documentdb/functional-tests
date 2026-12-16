"""
$firstN results.

Tests $firstN results, grouped by property: Operand Value Classes.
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
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_constants import (
    FLOAT_INFINITY,
    FLOAT_NEGATIVE_INFINITY,
)

# Property [Operand Value Classes]: each operand and result value class gives its result type and
# value.
FIRSTN_OPERAND_VALUE_CLASSES_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "array_of_string_and_int32_gives_array",
        expression={"$firstN": {"input": "$a", "n": 12}},
        doc={"a": ["puneyvr", "cng", "qnyynf"]},
        expected=["puneyvr", "cng", "qnyynf"],
        msg=(
            "Should return the array ['puneyvr', 'cng', 'qnyynf'] for array of string and int32 "
            "operands, giving an array result"
        ),
    ),
    ExpressionTestCase(
        "array_of_int32_and_string_and_int32_gives_array",
        expression={"$firstN": {"input": "$a", "n": 12}},
        doc={"a": [7, "2", 7, 19]},
        expected=[7, "2", 7, 19],
        msg=(
            "Should return the array [7, '2', 7, 19] for array of int32 and string and int32 "
            "operands, giving an array result"
        ),
    ),
    ExpressionTestCase(
        "array_of_infinity_and_negative_infinity_and_int32_and_int32_gives_array",
        expression={"$firstN": {"input": "$a", "n": 12}},
        doc={"a": [FLOAT_INFINITY, 1, FLOAT_NEGATIVE_INFINITY, 12]},
        expected=[FLOAT_INFINITY, 1, FLOAT_NEGATIVE_INFINITY, 12],
        msg=(
            "Should return the array [Infinity, 1, -Infinity, 12] for array of Infinity and "
            "-Infinity and int32 and int32 operands, giving an array result"
        ),
    ),
    ExpressionTestCase(
        "array_of_decimal128_and_int32_gives_array",
        expression={"$firstN": {"input": "$a", "n": 12}},
        doc={"a": [Decimal128("1.5"), Decimal128("-0.5"), Decimal128("100")]},
        expected=[Decimal128("1.5"), Decimal128("-0.5"), Decimal128("100")],
        msg=(
            "Should return an array of 3 elements for array of Decimal128 and int32 operands, "
            "giving an array result"
        ),
    ),
]

FIRSTN_BASIC_TESTS = FIRSTN_OPERAND_VALUE_CLASSES_BASIC_TESTS


@pytest.mark.parametrize("test", pytest_params(FIRSTN_BASIC_TESTS))
def test_firstN_basic(collection, test):
    """Test $firstN results for literal and field-path arguments."""
    result = execute_expression_with_insert(collection, test.expression, test.doc)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
