"""Tests for updateRole with an action on the cluster resource."""

from __future__ import annotations

from typing import Any

import pytest

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_admin_command
from documentdb_tests.framework.parametrize import pytest_params


def _role(ctx: CommandContext) -> str:
    return f"{ctx.collection}_role"


# Property [Cluster Actions]: a role on admin with no privileges is updated to hold an action on
# the cluster resource.
CLUSTER_ACTION_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        "cluster_shutdown_action",
        command=lambda ctx: {
            "updateRole": _role(ctx),
            "privileges": [{"resource": {"cluster": True}, "actions": ["shutdown"]}],
            "roles": [],
        },
        expected={"ok": 1.0},
        msg="updateRole with the shutdown action on the cluster resource should succeed with ok 1",
    ),
]


def _drop_role(client: Any, ctx: CommandContext) -> None:
    """Drop the case's role, best effort."""
    try:
        client.admin.command({"dropRole": _role(ctx)})
    except Exception:
        pass


def _execute(collection, ctx, test):
    """Create the role on admin, send the update, then drop the role."""
    client = collection.database.client
    _drop_role(client, ctx)  # a role an earlier run could not drop is dropped first
    try:
        client.admin.command({"createRole": _role(ctx), "privileges": [], "roles": []})
        reply = execute_admin_command(collection, test.build_command(ctx))
        if isinstance(reply, dict) and "ok" in reply:
            reply = {**reply, "ok": float(reply["ok"])}  # ok compares by value
        return reply
    finally:
        _drop_role(client, ctx)


@pytest.mark.admin
@pytest.mark.parametrize("test", pytest_params(CLUSTER_ACTION_TESTS))
def test_updateRole_cluster_actions(database_client, collection, test):
    """Test the reply of updateRole for a privilege on the cluster resource."""
    ctx = CommandContext.from_collection(collection)
    reply = _execute(collection, ctx, test)
    assertResult(
        reply,
        expected=test.build_expected(ctx),
        error_code=test.error_code,
        msg=test.msg,
        raw_res=True,
    )
