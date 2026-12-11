"""
$binarySize results.

Tests $binarySize results, grouped by property: Byte Length, Null and Missing and
Expression Types.
"""

import pytest
from bson import Binary

from documentdb_tests.compatibility.tests.core.operator.expressions.utils.expression_test_case import (  # noqa: E501
    ExpressionTestCase,
)
from documentdb_tests.compatibility.tests.core.operator.expressions.utils.utils import (
    assert_expression_result,
    execute_expression_with_insert,
)
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_constants import (
    MISSING,
)

# Property [Byte Length]: the result is the byte length of the string or binary input, not its
# character count.
BINARYSIZE_BYTE_LENGTH_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "empty_string",
        expression={"$binarySize": ""},
        expected=0,
        msg="Should return 0 for an empty string",
    ),
    ExpressionTestCase(
        "ascii_string",
        expression={"$binarySize": "abc"},
        expected=3,
        msg="Should return 3 for an ASCII string",
    ),
    ExpressionTestCase(
        "two_byte_character",
        expression={"$binarySize": "h\u00e9llo"},
        expected=6,
        msg="Should return 6 for a string with a two-byte character",
    ),
    ExpressionTestCase(
        "four_byte_character",
        expression={"$binarySize": "\U0001f600"},
        expected=4,
        msg="Should return 4 for a string with a four-byte character",
    ),
    ExpressionTestCase(
        "embedded_nul",
        expression={"$binarySize": "a\x00b"},
        expected=3,
        msg="Should return 3 for a string with an embedded NUL byte",
    ),
    ExpressionTestCase(
        "large_string",
        expression={"$binarySize": "x" * 100000},
        expected=100000,
        msg="Should return 100000 for a 100,000-character string",
    ),
    ExpressionTestCase(
        "binary_literal",
        expression={"$binarySize": Binary(b"abc")},
        expected=3,
        msg="Should return 3 for a binary literal",
    ),
    ExpressionTestCase(
        "binary_empty_field",
        expression={"$binarySize": "$v"},
        doc={"v": Binary(b"")},
        expected=0,
        msg="Should return 0 for an empty binary value from a field",
    ),
    ExpressionTestCase(
        "binary_subtype_old_binary",
        expression={"$binarySize": "$v"},
        doc={"v": Binary(b"hello", 2)},
        expected=9,
        msg="Should return 9 for a subtype 2 binary value from a field",
    ),
    ExpressionTestCase(
        "binary_subtype_uuid",
        expression={"$binarySize": "$v"},
        doc={"v": Binary(b"0123456789abcdef", 4)},
        expected=16,
        msg="Should return 16 for a subtype 4 binary value from a field",
    ),
    ExpressionTestCase(
        "binary_subtype_user_defined",
        expression={"$binarySize": "$v"},
        doc={"v": Binary(b"hello", 128)},
        expected=5,
        msg="Should return 5 for a user-defined subtype binary value from a field",
    ),
    ExpressionTestCase(
        "binary_subtype_1",
        expression={"$binarySize": "$v"},
        doc={"v": Binary(b"hello", 1)},
        expected=5,
        msg="Should return 5 for a subtype 1 binary value from a field",
    ),
    ExpressionTestCase(
        "binary_subtype_3",
        expression={"$binarySize": "$v"},
        doc={"v": Binary(b"0123456789abcdef", 3)},
        expected=16,
        msg="Should return 16 for a subtype 3 binary value from a field",
    ),
    ExpressionTestCase(
        "binary_subtype_5",
        expression={"$binarySize": "$v"},
        doc={"v": Binary(b"0123456789abcdef", 5)},
        expected=16,
        msg="Should return 16 for a subtype 5 binary value from a field",
    ),
    ExpressionTestCase(
        "binary_subtype_6",
        expression={"$binarySize": "$v"},
        doc={"v": Binary(b"hello", 6)},
        expected=5,
        msg="Should return 5 for a subtype 6 binary value from a field",
    ),
    ExpressionTestCase(
        "binary_subtype_8",
        expression={"$binarySize": "$v"},
        doc={"v": Binary(b"hello", 8)},
        expected=5,
        msg="Should return 5 for a subtype 8 binary value from a field",
    ),
    ExpressionTestCase(
        "three_byte_character",
        expression={"$binarySize": "\u4e2d"},
        expected=3,
        msg="Should return 3 for a string with a three-byte character",
    ),
]

# Property [Null and Missing]: a null or missing input returns null.
BINARYSIZE_NULL_AND_MISSING_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "null_literal",
        expression={"$binarySize": None},
        expected=None,
        msg="Should return null for a null input",
    ),
    ExpressionTestCase(
        "null_field",
        expression={"$binarySize": "$v"},
        doc={"v": None},
        expected=None,
        msg="Should return null for a null input from a field",
    ),
    ExpressionTestCase(
        "missing_field",
        expression={"$binarySize": MISSING},
        expected=None,
        msg="Should return null for a missing field",
    ),
    ExpressionTestCase(
        "remove_variable",
        expression={"$binarySize": "$$REMOVE"},
        expected=None,
        msg="Should return null for the $$REMOVE variable",
    ),
]

# Property [Expression Types]: operator, array and field-path expressions as input.
BINARYSIZE_EXPRESSION_TYPES_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "concat_input",
        expression={"$binarySize": {"$concat": ["ab", "c"]}},
        expected=3,
        msg="Should return 3 for a string built by an operator",
    ),
    ExpressionTestCase(
        "single_argument_list",
        expression={"$binarySize": ["$v"]},
        doc={"v": "abc"},
        expected=3,
        msg="Should return 3 for a one-argument list holding a string field",
    ),
    ExpressionTestCase(
        "nested_field_path",
        expression={"$binarySize": "$v.w"},
        doc={"v": {"w": "abcd"}},
        expected=4,
        msg="Should return 4 for a nested field path",
    ),
    ExpressionTestCase(
        "to_string_input",
        expression={"$binarySize": {"$toString": 123}},
        expected=3,
        msg="Should return 3 for a string built by converting a number",
    ),
    ExpressionTestCase(
        "numeric_key_path",
        expression={"$binarySize": "$a.0.b"},
        doc={"a": {"0": {"b": "abc"}}},
        expected=3,
        msg="Should return 3 for a string reached through a path with a numeric key",
    ),
]

BINARYSIZE_BASIC_TESTS = (
    BINARYSIZE_BYTE_LENGTH_BASIC_TESTS
    + BINARYSIZE_NULL_AND_MISSING_BASIC_TESTS
    + BINARYSIZE_EXPRESSION_TYPES_BASIC_TESTS
)


@pytest.mark.parametrize("test", pytest_params(BINARYSIZE_BASIC_TESTS))
def test_binarySize_basic(collection, test):
    """Test $binarySize results for literal and field-path arguments."""
    result = execute_expression_with_insert(collection, test.expression, test.doc)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
