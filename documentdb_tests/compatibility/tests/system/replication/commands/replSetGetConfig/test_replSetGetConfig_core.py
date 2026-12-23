"""Tests for the replSetGetConfig command.

Checks that any command value and an unknown extra field are accepted on a
replica set (ok 1 with a config document that has a string _id and a version),
the admin-database requirement, and the rejection on a server that does not
run a replica set.
"""

from __future__ import annotations

import pytest

from documentdb_tests.framework.assertions import assertProperties, assertResult
from documentdb_tests.framework.bson_type_validator import (
    BsonType,
    BsonTypeTestCase,
    generate_bson_acceptance_test_cases,
)
from documentdb_tests.framework.error_codes import (
    NO_REPLICATION_ENABLED_ERROR,
    UNAUTHORIZED_ERROR,
)
from documentdb_tests.framework.executor import execute_admin_command, execute_command
from documentdb_tests.framework.property_checks import Eq, Exists, IsType

pytestmark = pytest.mark.admin

CONFIG_CHECKS = {
    "ok": Eq(1.0),
    "config._id": IsType("string"),
    "config.version": Exists(),
}


# Property [Command Value Accepted]: on a replica set, replSetGetConfig run in the
# admin database answers ok with a config document for any command value, and
# ignores an unknown extra field.
@pytest.mark.requires(replication=True)
def test_replSetGetConfig_extra_field_ignored(collection):
    """Test replSetGetConfig ignores an unknown extra field."""
    result = execute_admin_command(collection, {"replSetGetConfig": 1, "extraField": 1})
    assertProperties(
        result,
        CONFIG_CHECKS,
        msg="replSetGetConfig should ignore an unknown extra field and return the config",
        raw_res=True,
    )


COMMAND_VALUE_SPECS = [
    BsonTypeTestCase(
        id="replSetGetConfig_value",
        msg="replSetGetConfig should accept any BSON type as the command value",
        valid_types=list(BsonType),
    ),
]


@pytest.mark.requires(replication=True)
@pytest.mark.parametrize(
    "bson_type,sample_value,spec", generate_bson_acceptance_test_cases(COMMAND_VALUE_SPECS)
)
def test_replSetGetConfig_command_value_accepted(collection, bson_type, sample_value, spec):
    """Test replSetGetConfig accepts every BSON type as the command value."""
    result = execute_admin_command(collection, {"replSetGetConfig": sample_value})
    assertProperties(result, CONFIG_CHECKS, msg=spec.msg, raw_res=True)


# Property [Admin Only]: replSetGetConfig run in a database other than admin
# is rejected with Unauthorized.
def test_replSetGetConfig_non_admin_database_rejected(collection):
    """Test replSetGetConfig is rejected outside the admin database."""
    result = execute_command(collection, {"replSetGetConfig": 1})
    assertResult(
        result,
        error_code=UNAUTHORIZED_ERROR,
        msg="replSetGetConfig should be rejected outside the admin database with Unauthorized",
    )


# Property [Standalone Rejection]: a server that does not run a replica set
# rejects replSetGetConfig with NoReplicationEnabled.
@pytest.mark.requires(replication=False)
def test_replSetGetConfig_standalone_rejected(collection):
    """Test replSetGetConfig is rejected on a server without a replica set."""
    result = execute_admin_command(collection, {"replSetGetConfig": 1})
    assertResult(
        result,
        error_code=NO_REPLICATION_ENABLED_ERROR,
        msg="replSetGetConfig should be rejected with NoReplicationEnabled without a replica set",
    )
