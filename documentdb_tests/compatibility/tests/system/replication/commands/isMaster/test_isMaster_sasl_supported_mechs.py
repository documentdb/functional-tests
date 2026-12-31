"""Tests for isMaster saslSupportedMechs for a registered user.

Covers the mechanism list isMaster reports for a user created with only
SCRAM-SHA-1 credentials.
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
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.property_checks import Eq

USER_PASSWORD = "sasl-mechs-pw"


def _user(ctx: CommandContext) -> str:
    return f"{ctx.collection}_user"


# Property [saslSupportedMechs Registered User]: for a user created with
# mechanisms [SCRAM-SHA-1], isMaster lists only SCRAM-SHA-1 in saslSupportedMechs.
SASL_REGISTERED_USER_TESTS: list[ReplicationTestCase] = [
    ReplicationTestCase(
        "sasl_scram_sha1_only_user",
        command=lambda ctx: {
            "isMaster": 1,
            "saslSupportedMechs": f"{ctx.database}.{_user(ctx)}",
        },
        use_admin=False,
        expected={"saslSupportedMechs": Eq(["SCRAM-SHA-1"])},
        msg="isMaster should list only SCRAM-SHA-1 for a user with only SCRAM-SHA-1 credentials",
    ),
]


@pytest.mark.parametrize("test", pytest_params(SASL_REGISTERED_USER_TESTS))
def test_isMaster_sasl_supported_mechs_user(collection, test):
    """Test isMaster saslSupportedMechs for a created user."""
    ctx = CommandContext.from_collection(collection)
    execute_command(
        collection,
        {
            "createUser": _user(ctx),
            "pwd": USER_PASSWORD,
            "roles": [],
            "mechanisms": ["SCRAM-SHA-1"],
        },
    )
    try:
        result = execute_command(collection, test.build_command(ctx))
    finally:
        execute_command(collection, {"dropUser": _user(ctx)})
    assertResult(
        result,
        expected=test.build_expected(ctx),
        error_code=test.error_code,
        msg=test.msg,
        raw_res=True,
    )
