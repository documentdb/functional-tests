"""
$bitAnd results.

Tests $bitAnd results, grouped by property: Integer Operands, Operand Count and Null And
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
BITAND_INTEGER_OPERANDS_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "two_ints_literal",
        expression={"$bitAnd": [12, 10]},
        expected=8,
        msg="Should return 8 for two int literals",
    ),
    ExpressionTestCase(
        "two_ints_field",
        expression={"$bitAnd": ["$a", "$b"]},
        doc={"a": 12, "b": 10},
        expected=8,
        msg="Should return 8 for two int fields",
    ),
    ExpressionTestCase(
        "three_ints_field",
        expression={"$bitAnd": ["$a", "$b", "$c"]},
        doc={"a": 15, "b": 7, "c": 3},
        expected=3,
        msg="Should return 3 for three int fields",
    ),
    ExpressionTestCase(
        "int_and_long_field",
        expression={"$bitAnd": ["$a", "$b"]},
        doc={"a": 12, "b": Int64(10)},
        expected=Int64(8),
        msg="Should return the long 8 for an int and a long",
    ),
    ExpressionTestCase(
        "two_longs_field",
        expression={"$bitAnd": ["$a", "$b"]},
        doc={"a": Int64(4294967295), "b": Int64(2863311530)},
        expected=Int64(2863311530),
        msg="Should return the long 2863311530 for two longs above the int32 range",
    ),
    ExpressionTestCase(
        "negative_int_field",
        expression={"$bitAnd": ["$a", "$b"]},
        doc={"a": -1, "b": 5},
        expected=5,
        msg="Should return 5 for a negative int and a positive int",
    ),
]

# Property [Operand Count]: one operand returns itself; an empty list returns the identity value; a
# non-array argument is one operand.
BITAND_OPERAND_COUNT_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "single_operand_field",
        expression={"$bitAnd": ["$a"]},
        doc={"a": 42},
        expected=42,
        msg="Should return 42 for one operand in a list",
    ),
    ExpressionTestCase(
        "non_array_operand_field",
        expression={"$bitAnd": "$a"},
        doc={"a": 42},
        expected=42,
        msg="Should return 42 for one operand without a list",
    ),
    ExpressionTestCase(
        "empty_operand_list",
        expression={"$bitAnd": []},
        expected=-1,
        msg="Should return -1 for an empty operand list",
    ),
]

# Property [Null And Missing]: a null or missing operand makes the result null.
BITAND_NULL_AND_MISSING_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "null_operand_field",
        expression={"$bitAnd": ["$a", "$b"]},
        doc={"a": 5, "b": None},
        expected=None,
        msg="Should return null for a null operand",
    ),
    ExpressionTestCase(
        "null_literal_among_ints",
        expression={"$bitAnd": [5, None, 3]},
        expected=None,
        msg="Should return null for a null literal among ints",
    ),
    ExpressionTestCase(
        "missing_operand_field",
        expression={"$bitAnd": ["$a", "$missing"]},
        doc={"a": 5},
        expected=None,
        msg="Should return null for a missing operand",
    ),
]

BITAND_BASIC_TESTS = (
    BITAND_INTEGER_OPERANDS_BASIC_TESTS
    + BITAND_OPERAND_COUNT_BASIC_TESTS
    + BITAND_NULL_AND_MISSING_BASIC_TESTS
)


@pytest.mark.parametrize("test", pytest_params(BITAND_BASIC_TESTS))
def test_bitAnd_basic(collection, test):
    """Test $bitAnd results for literal and field-path arguments."""
    result = execute_expression_with_insert(collection, test.expression, test.doc)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
