"""
$bitNot results.

Tests $bitNot results, grouped by property: Integer Operands, Operand Count, Null And
Missing and Integer Bounds.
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
from documentdb_tests.framework.test_constants import (
    INT32_MAX,
    INT32_MIN,
    INT64_MAX,
    INT64_MIN,
)

# Property [Integer Operands]: int and long operands combine bit by bit; a long operand makes the
# result a long.
BITNOT_INTEGER_OPERANDS_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "int_field",
        expression={"$bitNot": "$a"},
        doc={"a": 5},
        expected=-6,
        msg="Should return -6 for an int field",
    ),
    ExpressionTestCase(
        "int_literal",
        expression={"$bitNot": 1},
        expected=-2,
        msg="Should return -2 for an int literal",
    ),
    ExpressionTestCase(
        "zero_field",
        expression={"$bitNot": "$a"},
        doc={"a": 0},
        expected=-1,
        msg="Should return -1 for a zero int field",
    ),
    ExpressionTestCase(
        "negative_one_field",
        expression={"$bitNot": "$a"},
        doc={"a": -1},
        expected=0,
        msg="Should return 0 for minus one",
    ),
    ExpressionTestCase(
        "long_field",
        expression={"$bitNot": "$a"},
        doc={"a": Int64(123)},
        expected=Int64(-124),
        msg="Should return the long -124 for a long field",
    ),
]

# Property [Operand Count]: one operand returns itself; an empty list returns the identity value; a
# non-array argument is one operand.
BITNOT_OPERAND_COUNT_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "single_element_list_field",
        expression={"$bitNot": ["$a"]},
        doc={"a": 5},
        expected=-6,
        msg="Should return -6 for one operand in a list",
    ),
]

# Property [Null And Missing]: a null or missing operand makes the result null.
BITNOT_NULL_AND_MISSING_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "null_field",
        expression={"$bitNot": "$a"},
        doc={"a": None},
        expected=None,
        msg="Should return null for a null field",
    ),
    ExpressionTestCase(
        "null_literal",
        expression={"$bitNot": None},
        expected=None,
        msg="Should return null for a null literal",
    ),
    ExpressionTestCase(
        "missing_field",
        expression={"$bitNot": "$missing"},
        expected=None,
        msg="Should return null for a missing field",
    ),
]

# Property [Integer Bounds]: the int32 and int64 bounds are inverted without overflow.
BITNOT_INTEGER_BOUNDS_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "int32_min_field",
        expression={"$bitNot": "$a"},
        doc={"a": INT32_MIN},
        expected=2147483647,
        msg="Should return 2147483647 for the int32 minimum",
    ),
    ExpressionTestCase(
        "int32_max_field",
        expression={"$bitNot": "$a"},
        doc={"a": INT32_MAX},
        expected=-2147483648,
        msg="Should return -2147483648 for the int32 maximum",
    ),
    ExpressionTestCase(
        "int64_min_field",
        expression={"$bitNot": "$a"},
        doc={"a": INT64_MIN},
        expected=INT64_MAX,
        msg="Should return the long 9223372036854775807 for the int64 minimum",
    ),
    ExpressionTestCase(
        "int64_max_field",
        expression={"$bitNot": "$a"},
        doc={"a": INT64_MAX},
        expected=INT64_MIN,
        msg="Should return the long -9223372036854775808 for the int64 maximum",
    ),
]

BITNOT_BASIC_TESTS = (
    BITNOT_INTEGER_OPERANDS_BASIC_TESTS
    + BITNOT_OPERAND_COUNT_BASIC_TESTS
    + BITNOT_NULL_AND_MISSING_BASIC_TESTS
    + BITNOT_INTEGER_BOUNDS_BASIC_TESTS
)


@pytest.mark.parametrize("test", pytest_params(BITNOT_BASIC_TESTS))
def test_bitNot_basic(collection, test):
    """Test $bitNot results for literal and field-path arguments."""
    result = execute_expression_with_insert(collection, test.expression, test.doc)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
