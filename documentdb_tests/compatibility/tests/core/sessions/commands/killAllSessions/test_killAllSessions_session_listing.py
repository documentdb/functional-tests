"""Tests for $listLocalSessions after killAllSessions kills a session that holds a cursor."""

from __future__ import annotations

import pytest

from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_admin_command, execute_command

# killAllSessions acts server-wide, so these tests must not run in parallel with tests
# that rely on open sessions or cursors.
pytestmark = [pytest.mark.admin, pytest.mark.no_parallel]


# Property [Killed Session Listing]: a session whose cursor killAllSessions with an empty
# list killed is still returned by the local session listing.
@pytest.mark.aggregate
def test_killAllSessions_empty_list_killed_session_still_listed(collection):
    """Test a session is listed after killAllSessions with an empty list killed its cursor."""
    collection.insert_many([{"_id": i} for i in range(3)])
    session = collection.database.client.start_session()
    try:
        session_id = session.session_id["id"]
        opened = execute_command(
            collection, {"find": collection.name, "batchSize": 1}, session=session
        )
        if isinstance(opened, Exception):
            result = opened
        else:
            killed = execute_admin_command(collection, {"killAllSessions": []})
            if isinstance(killed, Exception):
                result = killed
            else:
                result = execute_admin_command(
                    collection,
                    {
                        "aggregate": 1,
                        "pipeline": [
                            {"$listLocalSessions": {"allUsers": True}},
                            {"$match": {"_id.id": session_id}},
                            {"$project": {"_id": "$_id.id"}},
                        ],
                        "cursor": {},
                    },
                )
    finally:
        session.end_session()
    assertResult(
        result,
        expected=[{"_id": session_id}],
        msg="Should list the session whose cursor killAllSessions with an empty list killed",
    )
