"""
$bitXor results.

Tests $bitXor results, grouped by property: Integer Operands, Operand Count and Null And
Missing.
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

# Property [Integer Operands]: int and long operands combine bit by bit; a long operand makes the
# result a long.
BITXOR_INTEGER_OPERANDS_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "two_ints_literal",
        expression={"$bitXor": [12, 10]},
        expected=6,
        msg="Should return 6 for two int literals",
    ),
    ExpressionTestCase(
        "two_ints_field",
        expression={"$bitXor": ["$a", "$b"]},
        doc={"a": 12, "b": 10},
        expected=6,
        msg="Should return 6 for two int fields",
    ),
    ExpressionTestCase(
        "three_ints_field",
        expression={"$bitXor": ["$a", "$b", "$c"]},
        doc={"a": 15, "b": 7, "c": 3},
        expected=11,
        msg="Should return 11 for three int fields",
    ),
    ExpressionTestCase(
        "int_and_long_field",
        expression={"$bitXor": ["$a", "$b"]},
        doc={"a": 12, "b": Int64(10)},
        expected=Int64(6),
        msg="Should return the long 6 for an int and a long",
    ),
    ExpressionTestCase(
        "two_longs_field",
        expression={"$bitXor": ["$a", "$b"]},
        doc={"a": Int64(4294967295), "b": Int64(2863311530)},
        expected=Int64(1431655765),
        msg="Should return the long 1431655765 for two longs above the int32 range",
    ),
    ExpressionTestCase(
        "negative_int_field",
        expression={"$bitXor": ["$a", "$b"]},
        doc={"a": -1, "b": 5},
        expected=-6,
        msg="Should return -6 for a negative int and a positive int",
    ),
]

# Property [Operand Count]: one operand returns itself; an empty list returns the identity value; a
# non-array argument is one operand.
BITXOR_OPERAND_COUNT_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "single_operand_field",
        expression={"$bitXor": ["$a"]},
        doc={"a": 42},
        expected=42,
        msg="Should return 42 for one operand in a list",
    ),
    ExpressionTestCase(
        "non_array_operand_field",
        expression={"$bitXor": "$a"},
        doc={"a": 42},
        expected=42,
        msg="Should return 42 for one operand without a list",
    ),
    ExpressionTestCase(
        "empty_operand_list",
        expression={"$bitXor": []},
        expected=0,
        msg="Should return 0 for an empty operand list",
    ),
]

# Property [Null And Missing]: a null or missing operand makes the result null.
BITXOR_NULL_AND_MISSING_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "null_operand_field",
        expression={"$bitXor": ["$a", "$b"]},
        doc={"a": 5, "b": None},
        expected=None,
        msg="Should return null for a null operand",
    ),
    ExpressionTestCase(
        "null_literal_among_ints",
        expression={"$bitXor": [5, None, 3]},
        expected=None,
        msg="Should return null for a null literal among ints",
    ),
    ExpressionTestCase(
        "missing_operand_field",
        expression={"$bitXor": ["$a", "$missing"]},
        doc={"a": 5},
        expected=None,
        msg="Should return null for a missing operand",
    ),
]

BITXOR_BASIC_TESTS = (
    BITXOR_INTEGER_OPERANDS_BASIC_TESTS
    + BITXOR_OPERAND_COUNT_BASIC_TESTS
    + BITXOR_NULL_AND_MISSING_BASIC_TESTS
)


@pytest.mark.parametrize("test", pytest_params(BITXOR_BASIC_TESTS))
def test_bitXor_basic(collection, test):
    """Test $bitXor results for literal and field-path arguments."""
    result = execute_expression_with_insert(collection, test.expression, test.doc)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
