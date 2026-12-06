"""Tests for validation fields in collMod Modify change-stream events."""

from __future__ import annotations

import pytest

from documentdb_tests.compatibility.tests.changeStreams.modify.utils.modify import (
    NEW_VALIDATOR,
    OLD_VALIDATOR,
    collection_specification,
    modify_result,
)
from documentdb_tests.compatibility.tests.changeStreams.utils.change_stream import (
    collect_until_marker,
    open_change_stream,
)
from documentdb_tests.framework.assertions import assertProperties
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.property_checks import Eq, Len, NotExists

pytestmark = [
    pytest.mark.requires(change_streams=True),
    pytest.mark.collection_mgmt,
    pytest.mark.aggregate,
]


def _create_validated_collection(collection, *, validation_level: str = "strict") -> None:
    """Create the fixture collection with known validation settings."""
    collection.database.create_collection(
        collection.name,
        validator=OLD_VALIDATOR,
        validationLevel=validation_level,
        validationAction="error",
    )


def _validation_before_state_checks(
    collection,
    previous_options: dict | None = None,
) -> dict:
    """Return checks for the validation settings present before collMod."""
    if previous_options is None:
        previous_options = {
            "validator": OLD_VALIDATOR,
            "validationAction": "error",
        }
    return {
        "commandSucceeded": Eq(True),
        "modifyEvents": Len(1),
        "modifyEvents.0.operationType": Eq("modify"),
        "modifyEvents.0.ns": Eq(
            {
                "db": collection.database.name,
                "coll": collection.name,
            }
        ),
        "modifyEvents.0.stateBeforeChange.collectionOptions.validator": Eq(
            previous_options["validator"]
        ),
        "modifyEvents.0.stateBeforeChange.collectionOptions.validationAction": Eq(
            previous_options["validationAction"]
        ),
        "modifyEvents.0.stateBeforeChange.indexOptions": NotExists(),
    }


# Property [Validation Before-state]: changing validation reports the complete
# previous validation configuration.
def test_modify_validation_reports_before_state(collection):
    """Report all previous validation settings when changing validation."""
    _create_validated_collection(collection)
    previous_options = collection_specification(collection)["options"]

    with open_change_stream(collection) as stream:
        command_result = execute_command(
            collection,
            {
                "collMod": collection.name,
                "validator": NEW_VALIDATOR,
                "validationLevel": "moderate",
                "validationAction": "error",
            },
        )
        events = collect_until_marker(
            stream,
            collection,
            marker_fields={"name": "marker", "email": "marker@example.com"},
        )
    result = modify_result(command_result, events, collection)
    checks = _validation_before_state_checks(collection, previous_options)
    checks.update(
        {
            "modifyEvents.0.operationDescription": Eq(
                {
                    "validator": NEW_VALIDATOR,
                    "validationLevel": "moderate",
                    "validationAction": "error",
                }
            ),
            "modifyEvents.0.stateBeforeChange.collectionOptions.validationLevel": Eq(
                previous_options["validationLevel"]
            ),
        }
    )

    assertProperties(
        result,
        checks,
        msg="validation Modify events should report requested and previous settings",
        raw_res=True,
    )


# Property [Validation Action]: changing validationAction reports the requested
# action and the action that existed before the command.
def test_modify_validation_action_reports_previous_action(collection):
    """Report error as the previous action when changing it to warn."""
    _create_validated_collection(collection)

    with open_change_stream(collection) as stream:
        command_result = execute_command(
            collection,
            {
                "collMod": collection.name,
                "validationAction": "warn",
            },
        )
        events = collect_until_marker(
            stream,
            collection,
            marker_fields={"name": "marker"},
        )
    result = modify_result(command_result, events, collection)
    checks = _validation_before_state_checks(collection)
    checks.update(
        {
            "modifyEvents.0.operationDescription": Eq({"validationAction": "warn"}),
            "modifyEvents.0.stateBeforeChange.collectionOptions.validationLevel": Eq("strict"),
        }
    )

    assertProperties(
        result,
        checks,
        msg="changing validationAction should report its requested and previous values",
        raw_res=True,
    )


# Property [Re-enable Validation]: changing validation from off to strict
# reports off as the previous level.
def test_modify_validation_off_to_strict_reports_disabled_state(collection):
    """Report validationLevel off as the state before re-enabling validation."""
    _create_validated_collection(collection, validation_level="off")

    with open_change_stream(collection) as stream:
        command_result = execute_command(
            collection,
            {
                "collMod": collection.name,
                "validationLevel": "strict",
            },
        )
        events = collect_until_marker(
            stream,
            collection,
            marker_fields={"name": "marker", "email": "marker@example.com"},
        )
    result = modify_result(command_result, events, collection)
    checks = _validation_before_state_checks(collection)
    checks.update(
        {
            "modifyEvents.0.operationDescription": Eq({"validationLevel": "strict"}),
            "modifyEvents.0.stateBeforeChange.collectionOptions.validationLevel": Eq("off"),
        }
    )

    assertProperties(
        result,
        checks,
        msg="re-enabling validation should report the previous disabled level",
        raw_res=True,
    )


# Property [Remove Validator]: an empty requested validator reports the
# validator that existed before removal.
def test_modify_validator_removal_reports_previous_validator(collection):
    """Report an empty requested validator and the validator being removed."""
    _create_validated_collection(collection)

    with open_change_stream(collection) as stream:
        command_result = execute_command(
            collection,
            {
                "collMod": collection.name,
                "validator": {},
            },
        )
        events = collect_until_marker(stream, collection)
    result = modify_result(command_result, events, collection)
    checks = _validation_before_state_checks(collection)
    checks.update(
        {
            "modifyEvents.0.operationDescription": Eq({"validator": {}}),
            "modifyEvents.0.stateBeforeChange.collectionOptions.validationLevel": Eq("strict"),
        }
    )

    assertProperties(
        result,
        checks,
        msg="removing a validator should report the previous validator",
        raw_res=True,
    )


# Property [Validation No-op]: requesting the existing validation level reports
# the same requested and previous level.
def test_modify_noop_validation_reports_current_state(collection):
    """Report the current validation settings when the requested level is unchanged."""
    _create_validated_collection(collection)

    with open_change_stream(collection) as stream:
        command_result = execute_command(
            collection,
            {
                "collMod": collection.name,
                "validationLevel": "strict",
            },
        )
        events = collect_until_marker(
            stream,
            collection,
            marker_fields={"name": "marker", "email": "marker@example.com"},
        )
    result = modify_result(command_result, events, collection)
    checks = _validation_before_state_checks(collection)
    checks.update(
        {
            "modifyEvents.0.operationDescription": Eq({"validationLevel": "strict"}),
            "modifyEvents.0.stateBeforeChange.collectionOptions.validationLevel": Eq("strict"),
        }
    )

    assertProperties(
        result,
        checks,
        msg="a validation no-op should report the unchanged current state",
        raw_res=True,
    )
