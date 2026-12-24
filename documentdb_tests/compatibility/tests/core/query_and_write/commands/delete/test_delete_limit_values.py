"""Tests for the limit field of a delete statement: the numeric forms of one and zero, and
fractional and non-finite numbers."""

from __future__ import annotations

import pytest
from bson import Int64

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import FAILED_TO_PARSE_ERROR
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_constants import (
    DECIMAL128_HALF,
    DECIMAL128_TRAILING_ZERO,
    DOUBLE_HALF,
    DOUBLE_NEGATIVE_ZERO,
    DOUBLE_ONE_AND_HALF,
    DOUBLE_ZERO,
    FLOAT_INFINITY,
    FLOAT_NAN,
    INT64_ZERO,
)

DOCS = [{"_id": 1, "g": "x"}, {"_id": 2, "g": "x"}, {"_id": 3, "g": "x"}, {"_id": 4, "g": "y"}]


def _delete(limit):
    return {
        "deletes": [{"q": {"g": "x"}, "limit": limit}],
    }


# Property [Limit One Forms]: a limit of one in any numeric type deletes one matching
# document.
DELETE_LIMIT_ONE_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        f"{tid}_one",
        docs=DOCS,
        command=_delete(val),
        expected={"n": 1, "ok": 1.0},
        msg=f"delete should remove one matching document for a {tid} limit of one",
    )
    for tid, val in [
        ("int64", Int64(1)),
        ("double", 1.0),
        ("decimal128", DECIMAL128_TRAILING_ZERO),
    ]
]

# Property [Limit Zero Forms]: a limit of zero in any numeric type, negative zero
# included, deletes every matching document.
DELETE_LIMIT_ZERO_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        tid,
        docs=DOCS,
        command=_delete(val),
        expected={"n": 3, "ok": 1.0},
        msg=f"delete should remove every matching document for a {tid.replace('_', ' ')} limit",
    )
    for tid, val in [
        ("double_zero", DOUBLE_ZERO),
        ("negative_zero", DOUBLE_NEGATIVE_ZERO),
        ("int64_zero", INT64_ZERO),
    ]
]

# Property [Limit Fractional Rejection]: a limit that is not a whole number is
# rejected with a parse error.
DELETE_LIMIT_FRACTIONAL_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        tid,
        docs=DOCS,
        command=_delete(val),
        error_code=FAILED_TO_PARSE_ERROR,
        msg=f"delete should reject a fractional limit ({tid}) with a parse error",
    )
    for tid, val in [
        ("double_half", DOUBLE_HALF),
        ("double_one_and_half", DOUBLE_ONE_AND_HALF),
        ("decimal128_half", DECIMAL128_HALF),
    ]
]

# Property [Limit Non-Finite Rejection]: a NaN or infinite limit is rejected with a
# parse error.
DELETE_LIMIT_NON_FINITE_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        tid,
        docs=DOCS,
        command=_delete(val),
        error_code=FAILED_TO_PARSE_ERROR,
        msg=f"delete should reject a {tid} limit with a parse error",
    )
    for tid, val in [
        ("nan", FLOAT_NAN),
        ("infinity", FLOAT_INFINITY),
    ]
]

DELETE_LIMIT_VALUE_TESTS: list[CommandTestCase] = (
    DELETE_LIMIT_ONE_TESTS
    + DELETE_LIMIT_ZERO_TESTS
    + DELETE_LIMIT_FRACTIONAL_TESTS
    + DELETE_LIMIT_NON_FINITE_TESTS
)


@pytest.mark.parametrize("test", pytest_params(DELETE_LIMIT_VALUE_TESTS))
def test_delete_limit_values(database_client, collection, test):
    """Test delete statement limit values."""
    collection = test.prepare(database_client, collection)
    ctx = CommandContext.from_collection(collection)
    command = {"delete": collection.name, **test.build_command(ctx)}
    result = execute_command(collection, command)
    assertResult(
        result,
        expected=test.build_expected(ctx),
        error_code=test.error_code,
        msg=test.msg,
        raw_res=True,
    )
