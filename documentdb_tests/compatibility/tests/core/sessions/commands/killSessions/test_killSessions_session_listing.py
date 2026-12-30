"""Tests for $listLocalSessions after killSessions kills a session that holds a cursor."""

from __future__ import annotations

import pytest

from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_admin_command, execute_command

# killSessions kills cursors of the caller's sessions, so these tests must not run in
# parallel with tests that rely on open sessions or cursors.
pytestmark = [pytest.mark.admin, pytest.mark.no_parallel]


# Property [Killed Session Listing]: killSessions naming one session does not remove it
# from the local session listing, and the other session stays listed.
@pytest.mark.aggregate
def test_killSessions_named_killed_session_still_listed(collection):
    """Test both sessions are listed after killSessions names only the first."""
    collection.insert_many([{"_id": i} for i in range(3)])
    client = collection.database.client
    first = client.start_session()
    second = client.start_session()
    try:
        opened = [
            execute_command(collection, {"find": collection.name, "batchSize": 1}, session=s)
            for s in (first, second)
        ]
        failed = [r for r in opened if isinstance(r, Exception)]
        first_id, second_id = first.session_id["id"], second.session_id["id"]
        if failed:
            result = failed[0]
        else:
            killed = execute_admin_command(collection, {"killSessions": [{"id": first_id}]})
            if isinstance(killed, Exception):
                result = killed
            else:
                result = execute_admin_command(
                    collection,
                    {
                        "aggregate": 1,
                        "pipeline": [
                            {"$listLocalSessions": {"allUsers": True}},
                            {"$match": {"_id.id": {"$in": [first_id, second_id]}}},
                            {"$group": {"_id": None, "ids": {"$addToSet": "$_id.id"}}},
                            {
                                "$project": {
                                    "_id": 0,
                                    "first_listed": {"$in": [first_id, "$ids"]},
                                    "second_listed": {"$in": [second_id, "$ids"]},
                                }
                            },
                        ],
                        "cursor": {},
                    },
                )
    finally:
        first.end_session()
        second.end_session()
    assertResult(
        result,
        expected=[{"first_listed": True, "second_listed": True}],
        msg="Should list the killed session and the other session after killSessions",
    )
