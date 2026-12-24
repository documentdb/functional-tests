"""Tests for updates under the validationLevel of a $jsonSchema validator.

Covers updates of stored documents that already fail the validator, and an
update that makes a valid document fail it, under moderate and strict.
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

# Property [Validation Level On Updates]: under moderate an update of
# a stored document that already fails the validator is applied, while an update that
# makes a valid document fail it is rejected; under strict every update is validated.
UPDATE_VALIDATION_LEVEL_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        "moderate_update_of_invalid_stored_document_accepted",
        target_collection=CustomCollection(
            options={"validator": _REQUIRED_A, "validationLevel": "moderate"}
        ),
        setup=lambda coll: coll.insert_one({"_id": 1, "z": 1}, bypass_document_validation=True),
        command=lambda ctx: {
            "update": ctx.collection,
            "updates": [{"q": {"_id": 1}, "u": {"$set": {"y": 1}}}],
        },
        expected={"n": 1, "nModified": 1, "ok": 1.0},
        msg="Should apply an update to a stored invalid document under validationLevel moderate",
    ),
    CommandTestCase(
        "moderate_update_makes_valid_document_invalid_fails",
        target_collection=CustomCollection(
            options={"validator": _REQUIRED_A, "validationLevel": "moderate"}
        ),
        docs=[{"_id": 1, "a": 1}],
        command=lambda ctx: {
            "update": ctx.collection,
            "updates": [{"q": {"_id": 1}, "u": {"$unset": {"a": ""}}}],
        },
        error_code=DOCUMENT_VALIDATION_FAILURE_ERROR,
        msg="Should reject an update that invalidates a valid document under moderate",
    ),
    CommandTestCase(
        "strict_update_of_invalid_stored_document_rejected",
        target_collection=CustomCollection(
            options={"validator": _REQUIRED_A, "validationLevel": "strict"}
        ),
        setup=lambda coll: coll.insert_one({"_id": 1, "z": 1}, bypass_document_validation=True),
        command=lambda ctx: {
            "update": ctx.collection,
            "updates": [{"q": {"_id": 1}, "u": {"$set": {"y": 1}}}],
        },
        error_code=DOCUMENT_VALIDATION_FAILURE_ERROR,
        msg="Should reject an update to a stored invalid document under validationLevel strict",
    ),
]


@pytest.mark.parametrize("test", pytest_params(UPDATE_VALIDATION_LEVEL_TESTS))
def test_update_validation_level_jsonschema(database_client, collection, test):
    """Test update validation under validationLevel moderate and strict."""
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
