"""
$toUUID errors.

Tests that $toUUID rejects a BinData subtype other than UUID (241) and a wrong argument
count (50723).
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
from documentdb_tests.framework.error_codes import (
    CONVERSION_FAILURE_ERROR,
    TO_TYPE_ARITY_ERROR,
)
from documentdb_tests.framework.parametrize import pytest_params

# Property [UUID From BinData]: BinData of the UUID subtype converts to itself; another subtype is
# rejected.
TOUUID_UUID_FROM_BINDATA_ERRORS_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "md5_bindata_field",
        expression={"$toUUID": "$b"},
        doc={"b": Binary(bytes(range(16)), 5)},
        error_code=CONVERSION_FAILURE_ERROR,
        msg="Should reject MD5-subtype BinData from a field with error 241",
    ),
    ExpressionTestCase(
        "old_uuid_bindata_field",
        expression={"$toUUID": "$b"},
        doc={"b": Binary(bytes(range(16)), 3)},
        error_code=CONVERSION_FAILURE_ERROR,
        msg="Should reject old UUID-subtype BinData from a field with error 241",
    ),
]

# Property [Argument Count]: a wrong number of arguments is rejected.
TOUUID_ARGUMENT_COUNT_ERRORS_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "empty_argument_list",
        expression={"$toUUID": []},
        error_code=TO_TYPE_ARITY_ERROR,
        msg="Should reject an empty argument list with error 50723",
    ),
    ExpressionTestCase(
        "two_arguments_field",
        expression={"$toUUID": ["$s", "$s"]},
        doc={"s": "0123abcd-4567-89ef-0123-456789abcdef"},
        error_code=TO_TYPE_ARITY_ERROR,
        msg="Should reject two arguments with error 50723",
    ),
]

# Property [Invalid UUID Input]: a non-string, non-BinData value or a malformed UUID string is
# rejected.
TOUUID_INVALID_UUID_INPUT_ERRORS_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "bool_field",
        expression={"$toUUID": "$s"},
        doc={"s": True},
        error_code=CONVERSION_FAILURE_ERROR,
        msg="Should reject a boolean field with error 241",
    ),
    ExpressionTestCase(
        "array_field",
        expression={"$toUUID": "$s"},
        doc={"s": [1, 2]},
        error_code=CONVERSION_FAILURE_ERROR,
        msg="Should reject an array field with error 241",
    ),
    ExpressionTestCase(
        "object_field",
        expression={"$toUUID": "$s"},
        doc={"s": {"x": 1}},
        error_code=CONVERSION_FAILURE_ERROR,
        msg="Should reject an object field with error 241",
    ),
    ExpressionTestCase(
        "string_without_hyphens_field",
        expression={"$toUUID": "$s"},
        doc={"s": "0123abcd456789ef0123456789abcdef"},
        error_code=CONVERSION_FAILURE_ERROR,
        msg="Should reject a UUID string without hyphens with error 241",
    ),
    ExpressionTestCase(
        "string_misplaced_hyphens_field",
        expression={"$toUUID": "$s"},
        doc={"s": "0123abcd4-567-89ef-0123-456789abcdef"},
        error_code=CONVERSION_FAILURE_ERROR,
        msg="Should reject a UUID string with a misplaced hyphen with error 241",
    ),
    ExpressionTestCase(
        "string_in_braces_field",
        expression={"$toUUID": "$s"},
        doc={"s": "{0123abcd-4567-89ef-0123-456789abcdef}"},
        error_code=CONVERSION_FAILURE_ERROR,
        msg="Should reject a UUID string in braces with error 241",
    ),
]

TOUUID_ERRORS_TESTS = (
    TOUUID_UUID_FROM_BINDATA_ERRORS_TESTS
    + TOUUID_ARGUMENT_COUNT_ERRORS_TESTS
    + TOUUID_INVALID_UUID_INPUT_ERRORS_TESTS
)


@pytest.mark.parametrize("test", pytest_params(TOUUID_ERRORS_TESTS))
def test_toUUID_errors(collection, test):
    """Test $toUUID errors for literal and field-path arguments."""
    result = execute_expression_with_insert(collection, test.expression, test.doc)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
