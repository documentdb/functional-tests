"""
$tsSecond results.

Tests $tsSecond results, grouped by property: Timestamp Fields, Null and Missing and
Expression Types.
"""

import pytest
from bson import Int64, Timestamp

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
    INT32_OVERFLOW,
    MISSING,
    TS_EPOCH,
    TS_MAX_SIGNED32,
    TS_MAX_UNSIGNED32,
    UINT32_MAX,
)

# Property [Timestamp Fields]: the result is one 32-bit half of the timestamp, returned as a long
# without sign change.
TSSECOND_TIMESTAMP_FIELDS_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "zero_seconds_literal",
        expression={"$tsSecond": TS_EPOCH},
        expected=Int64(0),
        msg="Should return the long 0 for a timestamp literal with zero seconds",
    ),
    ExpressionTestCase(
        "int32_max_seconds_literal",
        expression={"$tsSecond": TS_MAX_SIGNED32},
        expected=Int64(INT32_MAX),
        msg=(
            "Should return the long 2147483647 for a timestamp literal with the largest signed "
            "32-bit seconds"
        ),
    ),
    ExpressionTestCase(
        "uint32_max_seconds_field",
        expression={"$tsSecond": "$v"},
        doc={"v": TS_MAX_UNSIGNED32},
        expected=Int64(UINT32_MAX),
        msg=(
            "Should return the long 4294967295 for a timestamp from a field with the largest "
            "unsigned 32-bit seconds"
        ),
    ),
    ExpressionTestCase(
        "zero_zero_nested_field",
        expression={"$tsSecond": "$v.t"},
        doc={"v": {"t": Timestamp(0, 0)}},
        expected=Int64(0),
        msg="Should return the long 0 for a zero timestamp from a nested field",
    ),
    ExpressionTestCase(
        "uint32_max_both_literal",
        expression={"$tsSecond": Timestamp(UINT32_MAX, UINT32_MAX)},
        expected=Int64(UINT32_MAX),
        msg=(
            "Should return the long 4294967295 for a timestamp literal with both halves at the "
            "unsigned 32-bit maximum"
        ),
    ),
    ExpressionTestCase(
        "zero_seconds_uint32_max_increment",
        expression={"$tsSecond": Timestamp(0, UINT32_MAX)},
        expected=Int64(0),
        msg=(
            "Should return the long 0 for a timestamp literal with zero seconds and the largest "
            "increment"
        ),
    ),
    ExpressionTestCase(
        "above_int32_both",
        expression={"$tsSecond": Timestamp(INT32_OVERFLOW, INT32_OVERFLOW)},
        expected=Int64(INT32_OVERFLOW),
        msg=(
            "Should return the long 2147483648 for a timestamp literal with both halves one above"
            " the signed 32-bit maximum"
        ),
    ),
    ExpressionTestCase(
        "zero_zero_literal",
        expression={"$tsSecond": Timestamp(0, 0)},
        expected=Int64(0),
        msg="Should return the long 0 for a zero timestamp literal",
    ),
    ExpressionTestCase(
        "uint32_max_seconds_zero_increment",
        expression={"$tsSecond": Timestamp(UINT32_MAX, 0)},
        expected=Int64(UINT32_MAX),
        msg=(
            "Should return the long 4294967295 for a timestamp literal with the largest unsigned "
            "32-bit seconds and a zero increment"
        ),
    ),
    ExpressionTestCase(
        "small_halves_literal",
        expression={"$tsSecond": Timestamp(100, 7)},
        expected=Int64(100),
        msg="Should return the long 100 for a timestamp literal with small seconds and increment",
    ),
    ExpressionTestCase(
        "one_second_zero_increment",
        expression={"$tsSecond": Timestamp(1, 0)},
        expected=Int64(1),
        msg="Should return the long 1 for a timestamp literal with one second and a zero increment",
    ),
]

# Property [Null and Missing]: a null or missing input returns null.
TSSECOND_NULL_AND_MISSING_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "null_literal",
        expression={"$tsSecond": None},
        expected=None,
        msg="Should return null for a null input",
    ),
    ExpressionTestCase(
        "null_field",
        expression={"$tsSecond": "$v"},
        doc={"v": None},
        expected=None,
        msg="Should return null for a null input from a field",
    ),
    ExpressionTestCase(
        "missing_field",
        expression={"$tsSecond": MISSING},
        expected=None,
        msg="Should return null for a missing field",
    ),
    ExpressionTestCase(
        "remove_variable",
        expression={"$tsSecond": "$$REMOVE"},
        expected=None,
        msg="Should return null for the $$REMOVE variable",
    ),
]

# Property [Expression Types]: operator, array and field-path expressions as input.
TSSECOND_EXPRESSION_TYPES_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "single_argument_list",
        expression={"$tsSecond": ["$v"]},
        doc={"v": TS_MAX_SIGNED32},
        expected=Int64(INT32_MAX),
        msg=("Should return the long 2147483647 for a one-argument list holding a timestamp field"),
    ),
    ExpressionTestCase(
        "if_null_input",
        expression={"$tsSecond": {"$ifNull": [MISSING, "$v"]}},
        doc={"v": TS_MAX_SIGNED32},
        expected=Int64(INT32_MAX),
        msg="Should return the long 2147483647 for a timestamp returned by an operator",
    ),
    ExpressionTestCase(
        "numeric_key_path",
        expression={"$tsSecond": "$a.0.b"},
        doc={"a": {"0": {"b": Timestamp(100, 7)}}},
        expected=Int64(100),
        msg="Should return the long 100 for a timestamp reached through a path with a numeric key",
    ),
]

TSSECOND_BASIC_TESTS = (
    TSSECOND_TIMESTAMP_FIELDS_BASIC_TESTS
    + TSSECOND_NULL_AND_MISSING_BASIC_TESTS
    + TSSECOND_EXPRESSION_TYPES_BASIC_TESTS
)


@pytest.mark.parametrize("test", pytest_params(TSSECOND_BASIC_TESTS))
def test_tsSecond_basic(collection, test):
    """Test $tsSecond results for literal and field-path arguments."""
    result = execute_expression_with_insert(collection, test.expression, test.doc)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
