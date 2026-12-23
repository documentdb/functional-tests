"""Tests for the replSetGetConfig response document.

Validates the replica set configuration the command returns: the top-level
config fields, the fields of a member, and the default write concern in the
settings. All tests in this file require a replica set connection.
"""

from __future__ import annotations

import pytest

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
)
from documentdb_tests.compatibility.tests.system.replication.utils.replication_test_case import (  # noqa: E501
    ReplicationTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_admin_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.property_checks import (
    Eq,
    Gte,
    IsType,
    Lte,
    NonEmptyStr,
)

pytestmark = [pytest.mark.requires(replication=True)]

# Property [Config Document]: the config document names the set, carries a
# positive version, the protocol version, the journal default and the member
# and settings sub-documents.
CONFIG_DOCUMENT_TESTS: list[ReplicationTestCase] = [
    ReplicationTestCase(
        "config_id_is_nonempty_string",
        command={"replSetGetConfig": 1},
        expected={"config._id": NonEmptyStr()},
        msg="replSetGetConfig should return the replica set name as a non-empty string",
    ),
    ReplicationTestCase(
        "config_version_is_positive",
        command={"replSetGetConfig": 1},
        expected={"config.version": Gte(1)},
        msg="replSetGetConfig should return a configuration version of at least 1",
    ),
    ReplicationTestCase(
        "config_protocol_version_is_one",
        command={"replSetGetConfig": 1},
        expected={"config.protocolVersion": [Gte(1), Lte(1)]},
        msg="replSetGetConfig should return protocol version 1",
    ),
    ReplicationTestCase(
        "config_write_concern_majority_journal_default_true",
        command={"replSetGetConfig": 1},
        expected={"config.writeConcernMajorityJournalDefault": Eq(True)},
        msg="replSetGetConfig should report majority writes as journaled by default",
    ),
    ReplicationTestCase(
        "config_members_is_array",
        command={"replSetGetConfig": 1},
        expected={"config.members": IsType("array")},
        msg="replSetGetConfig should return the members as an array",
    ),
    ReplicationTestCase(
        "config_settings_is_object",
        command={"replSetGetConfig": 1},
        expected={"config.settings": IsType("object")},
        msg="replSetGetConfig should return the settings as a document",
    ),
]

# Property [Member Fields]: the first member carries its identity, role flags,
# priority, delay, vote and tags.
MEMBER_FIELD_TESTS: list[ReplicationTestCase] = [
    ReplicationTestCase(
        "member_id_is_zero",
        command={"replSetGetConfig": 1},
        expected={"config.members.0._id": Eq(0)},
        msg="replSetGetConfig should number the first member 0",
    ),
    ReplicationTestCase(
        "member_host_is_nonempty_string",
        command={"replSetGetConfig": 1},
        expected={"config.members.0.host": NonEmptyStr()},
        msg="replSetGetConfig should return the first member host as a non-empty string",
    ),
    ReplicationTestCase(
        "member_arbiter_only_is_false",
        command={"replSetGetConfig": 1},
        expected={"config.members.0.arbiterOnly": Eq(False)},
        msg="replSetGetConfig should report the first member as not an arbiter",
    ),
    ReplicationTestCase(
        "member_build_indexes_is_true",
        command={"replSetGetConfig": 1},
        expected={"config.members.0.buildIndexes": Eq(True)},
        msg="replSetGetConfig should report that the first member builds indexes",
    ),
    ReplicationTestCase(
        "member_hidden_is_false",
        command={"replSetGetConfig": 1},
        expected={"config.members.0.hidden": Eq(False)},
        msg="replSetGetConfig should report the first member as not hidden",
    ),
    ReplicationTestCase(
        "member_priority_is_one",
        command={"replSetGetConfig": 1},
        expected={"config.members.0.priority": [Gte(1), Lte(1)]},
        msg="replSetGetConfig should report priority 1 for the first member",
    ),
    ReplicationTestCase(
        "member_secondary_delay_secs_is_zero",
        command={"replSetGetConfig": 1},
        expected={"config.members.0.secondaryDelaySecs": [Gte(0), Lte(0)]},
        msg="replSetGetConfig should report no secondary delay for the first member",
    ),
    ReplicationTestCase(
        "member_votes_is_one",
        command={"replSetGetConfig": 1},
        expected={"config.members.0.votes": Eq(1)},
        msg="replSetGetConfig should report one vote for the first member",
    ),
    ReplicationTestCase(
        "member_tags_is_object",
        command={"replSetGetConfig": 1},
        expected={"config.members.0.tags": IsType("object")},
        msg="replSetGetConfig should return the first member tags as a document",
    ),
]

# Property [Settings Fields]: the settings hold the default write concern.
SETTINGS_FIELD_TESTS: list[ReplicationTestCase] = [
    ReplicationTestCase(
        "settings_default_write_concern_w_is_one",
        command={"replSetGetConfig": 1},
        expected={"config.settings.getLastErrorDefaults.w": Eq(1)},
        msg="replSetGetConfig should report w 1 as the default write concern",
    ),
    ReplicationTestCase(
        "settings_default_write_concern_wtimeout_is_zero",
        command={"replSetGetConfig": 1},
        expected={"config.settings.getLastErrorDefaults.wtimeout": Eq(0)},
        msg="replSetGetConfig should report no write concern timeout by default",
    ),
]

ALL_TESTS: list[ReplicationTestCase] = (
    CONFIG_DOCUMENT_TESTS + MEMBER_FIELD_TESTS + SETTINGS_FIELD_TESTS
)


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_replSetGetConfig_response(collection, test):
    """Test the replSetGetConfig response fields."""
    ctx = CommandContext.from_collection(collection)
    result = execute_admin_command(collection, test.build_command(ctx))
    assertResult(
        result,
        expected=test.build_expected(ctx),
        error_code=test.error_code,
        msg=test.msg,
        raw_res=True,
    )
