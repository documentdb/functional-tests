"""
$toUUID results.

Tests $toUUID results, grouped by property: UUID From BinData, Null And Missing and UUID
From String.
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

# Property [UUID From BinData]: BinData of the UUID subtype converts to itself; another subtype is
# rejected.
TOUUID_UUID_FROM_BINDATA_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "uuid_bindata_field",
        expression={"$toUUID": "$b"},
        doc={"b": Binary(bytes(range(16)), 4)},
        expected=Binary(b"\x00\x01\x02\x03\x04\x05\x06\x07\x08\t\n\x0b\x0c\r\x0e\x0f", 4),
        msg="Should return binary data of 16 bytes for UUID-subtype BinData from a field",
    ),
    ExpressionTestCase(
        "uuid_bindata_literal",
        expression={"$toUUID": Binary(bytes(range(16)), 4)},
        expected=Binary(b"\x00\x01\x02\x03\x04\x05\x06\x07\x08\t\n\x0b\x0c\r\x0e\x0f", 4),
        msg="Should return binary data of 16 bytes for a UUID-subtype BinData literal",
    ),
]

# Property [Null And Missing]: a null or missing operand makes the result null.
TOUUID_NULL_AND_MISSING_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "null_field",
        expression={"$toUUID": "$s"},
        doc={"s": None},
        expected=None,
        msg="Should return null for a null field",
    ),
    ExpressionTestCase(
        "missing_field",
        expression={"$toUUID": "$missing"},
        expected=None,
        msg="Should return null for a missing field",
    ),
]

# Property [UUID From String]: a canonical UUID string, in either case, converts to UUID-subtype
# BinData.
TOUUID_UUID_FROM_STRING_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "lowercase_string_field",
        expression={"$toUUID": "$s"},
        doc={"s": "0123abcd-4567-89ef-0123-456789abcdef"},
        expected=Binary(b"\x01#\xab\xcdEg\x89\xef\x01#Eg\x89\xab\xcd\xef", 4),
        msg="Should return binary data of 16 bytes for a lowercase UUID string",
    ),
    ExpressionTestCase(
        "uppercase_string_field",
        expression={"$toUUID": "$s"},
        doc={"s": "0123ABCD-4567-89EF-0123-456789ABCDEF"},
        expected=Binary(b"\x01#\xab\xcdEg\x89\xef\x01#Eg\x89\xab\xcd\xef", 4),
        msg="Should return binary data of 16 bytes for an uppercase UUID string",
    ),
    ExpressionTestCase(
        "single_element_list_field",
        expression={"$toUUID": ["$s"]},
        doc={"s": "0123abcd-4567-89ef-0123-456789abcdef"},
        expected=Binary(b"\x01#\xab\xcdEg\x89\xef\x01#Eg\x89\xab\xcd\xef", 4),
        msg="Should return binary data of 16 bytes for a UUID string in a one-element list",
    ),
    ExpressionTestCase(
        "all_zero_string_literal",
        expression={"$toUUID": "00000000-0000-0000-0000-000000000000"},
        expected=Binary(b"\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00", 4),
        msg="Should return binary data of 16 bytes for the all-zero UUID string",
    ),
    ExpressionTestCase(
        "all_f_string_literal",
        expression={"$toUUID": "ffffffff-ffff-ffff-ffff-ffffffffffff"},
        expected=Binary(b"\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff", 4),
        msg="Should return binary data of 16 bytes for the all-f UUID string",
    ),
]

TOUUID_BASIC_TESTS = (
    TOUUID_UUID_FROM_BINDATA_BASIC_TESTS
    + TOUUID_NULL_AND_MISSING_BASIC_TESTS
    + TOUUID_UUID_FROM_STRING_BASIC_TESTS
)


@pytest.mark.parametrize("test", pytest_params(TOUUID_BASIC_TESTS))
def test_toUUID_basic(collection, test):
    """Test $toUUID results for literal and field-path arguments."""
    result = execute_expression_with_insert(collection, test.expression, test.doc)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
