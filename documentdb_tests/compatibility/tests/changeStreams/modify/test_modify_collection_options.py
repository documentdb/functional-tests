"""Tests for collection options in collMod Modify change-stream events.

DocumentDB-specific compression settings are storage-engine details and are
not applicable to the public compatibility suite.
"""

from __future__ import annotations

from dataclasses import dataclass

import pytest

from documentdb_tests.compatibility.tests.changeStreams.modify.utils.modify import (
    command_succeeded,
    modify_result,
)
from documentdb_tests.compatibility.tests.changeStreams.utils.change_stream import (
    collect_until_marker,
    open_change_stream,
)
from documentdb_tests.framework.assertions import assertProperties
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.property_checks import Eq, Len, NotExists
from documentdb_tests.framework.test_case import BaseTestCase

pytestmark = [
    pytest.mark.requires(change_streams=True),
    pytest.mark.collection_mgmt,
    pytest.mark.aggregate,
]


@dataclass(frozen=True)
class PrePostImageModifyTestCase(BaseTestCase):
    """One changeStreamPreAndPostImages state transition."""

    initially_enabled: bool = False
    requested_enabled: bool = False
    expected_previous: dict[str, bool] | None = None


# Property [Pre/Post Images]: enabling and disabling pre/post images reports
# the requested setting and the collection setting that existed beforehand.
PRE_POST_IMAGE_MODIFY_TESTS = [
    PrePostImageModifyTestCase(
        "enable",
        initially_enabled=False,
        requested_enabled=True,
        expected_previous=None,
        msg="enabling pre/post images should report an absent previous setting",
    ),
    PrePostImageModifyTestCase(
        "disable",
        initially_enabled=True,
        requested_enabled=False,
        expected_previous={"enabled": True},
        msg="disabling pre/post images should report the previously enabled setting",
    ),
    PrePostImageModifyTestCase(
        "disabled_noop",
        initially_enabled=False,
        requested_enabled=False,
        expected_previous=None,
        msg="requesting the existing disabled state should emit one Modify event",
    ),
    PrePostImageModifyTestCase(
        "enabled_noop",
        initially_enabled=True,
        requested_enabled=True,
        expected_previous={"enabled": True},
        msg="requesting the existing enabled state should emit one Modify event",
    ),
]


@pytest.mark.parametrize(
    "test",
    pytest_params(PRE_POST_IMAGE_MODIFY_TESTS),
)
def test_modify_pre_post_images_reports_previous_state(collection, test):
    """Report the previous pre/post-image setting in one Modify event."""
    collection.insert_one({"setup": True})
    initial_setup_succeeded = True
    if test.initially_enabled:
        setup_result = execute_command(
            collection,
            {
                "collMod": collection.name,
                "changeStreamPreAndPostImages": {"enabled": True},
            },
        )
        initial_setup_succeeded = command_succeeded(setup_result)

    command_result = None
    events = []
    if initial_setup_succeeded:
        with open_change_stream(collection) as stream:
            command_result = execute_command(
                collection,
                {
                    "collMod": collection.name,
                    "changeStreamPreAndPostImages": {
                        "enabled": test.requested_enabled,
                    },
                },
            )
            events = collect_until_marker(stream, collection)
    result = {
        "initialSetupSucceeded": initial_setup_succeeded,
        **modify_result(command_result, events, collection),
    }

    assertProperties(
        result,
        {
            "initialSetupSucceeded": Eq(True),
            "commandSucceeded": Eq(True),
            "modifyEvents": Len(1),
            "modifyEvents.0.operationDescription": Eq(
                {
                    "changeStreamPreAndPostImages": {
                        "enabled": test.requested_enabled,
                    }
                }
            ),
            "modifyEvents.0.stateBeforeChange.collectionOptions."
            "changeStreamPreAndPostImages": (
                Eq(test.expected_previous) if test.expected_previous is not None else NotExists()
            ),
        },
        msg=test.msg,
        raw_res=True,
    )
