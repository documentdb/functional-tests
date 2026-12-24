"""Tests for inserts under the validationLevel of a $jsonSchema validator.

Covers an insert that fails the validator under moderate and under off.
"""

import pytest

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import DOCUMENT_VALIDATION_FAILURE_ERROR
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.target_collection import CustomCollection

_REQUIRED_A = {"$jsonSchema": {"required": ["a"]}}

# Property [Validation Level On Inserts]: moderate still validates every insert;
# off validates none.
INSERT_VALIDATION_LEVEL_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        "documents_level_moderate_rejected",
        target_collection=CustomCollection(
            options={"validator": _REQUIRED_A, "validationLevel": "moderate"}
        ),
        command=lambda ctx: {"insert": ctx.collection, "documents": [{"_id": 1, "z": 1}]},
        error_code=DOCUMENT_VALIDATION_FAILURE_ERROR,
        msg="Should reject an insert that fails the validator under validationLevel moderate",
    ),
    CommandTestCase(
        "documents_level_off_accepted",
        target_collection=CustomCollection(
            options={"validator": _REQUIRED_A, "validationLevel": "off"}
        ),
        command=lambda ctx: {"insert": ctx.collection, "documents": [{"_id": 1, "z": 1}]},
        expected={"n": 1, "ok": 1.0},
        msg="Should accept an insert that fails the validator under validationLevel off",
    ),
]


@pytest.mark.parametrize("test", pytest_params(INSERT_VALIDATION_LEVEL_TESTS))
def test_insert_validation_level_jsonschema(database_client, collection, test):
    """Test insert validation under validationLevel moderate and off."""
    collection = test.prepare(database_client, collection)
    if test.setup:
        test.setup(collection)
    ctx = CommandContext.from_collection(collection)
    result = execute_command(collection, test.build_command(ctx))
    assertResult(
        result,
        expected=test.build_expected(ctx),
        error_code=test.error_code,
        msg=test.msg,
        raw_res=True,
        properties=False,
    )
