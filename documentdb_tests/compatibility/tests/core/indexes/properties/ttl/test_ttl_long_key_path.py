"""Tests for a TTL index on a long field name."""

import time
from datetime import datetime, timedelta, timezone

import pytest

from documentdb_tests.framework.assertions import assertSuccess
from documentdb_tests.framework.executor import execute_admin_command, execute_command

pytestmark = pytest.mark.index

LONG_TTL_FIELD = "expires_at_" + "f" * 60
EXPIRY_WAIT_SECONDS = 90


@pytest.fixture
def short_ttl_monitor_interval(collection):
    """Set ttlMonitorSleepSecs to 1 where the server allows it, and restore it after.

    Like the fast_ttl_monitor fixture of the hidden-index tests, but the test still
    runs when the server refuses the parameter: the expiry poll below then waits
    for the server's own monitor interval instead.
    """
    original = execute_admin_command(collection, {"getParameter": 1, "ttlMonitorSleepSecs": 1})
    execute_admin_command(collection, {"setParameter": 1, "ttlMonitorSleepSecs": 1})
    yield
    if isinstance(original, dict) and "ttlMonitorSleepSecs" in original:
        execute_admin_command(
            collection,
            {"setParameter": 1, "ttlMonitorSleepSecs": original["ttlMonitorSleepSecs"]},
        )


# Property [Long Key Path]: a TTL index on a 71-character field name removes
# documents whose date in that field has expired.
@pytest.mark.slow
@pytest.mark.ttl
@pytest.mark.no_parallel
def test_ttl_long_key_path_documents_expire(collection, short_ttl_monitor_interval):
    """Test a TTL index on a 71-character field removes expired documents."""
    execute_command(
        collection,
        {
            "createIndexes": collection.name,
            "indexes": [
                {"key": {LONG_TTL_FIELD: 1}, "name": "expiry_ttl", "expireAfterSeconds": 0}
            ],
        },
    )
    past = datetime.now(timezone.utc) - timedelta(days=1)
    execute_command(
        collection,
        {
            "insert": collection.name,
            "documents": [{"_id": i, LONG_TTL_FIELD: past} for i in range(3)],
        },
    )
    deadline = time.time() + EXPIRY_WAIT_SECONDS
    count = None
    while time.time() < deadline:
        res = execute_command(collection, {"count": collection.name})
        count = res.get("n") if isinstance(res, dict) else None
        if count == 0:
            break
        time.sleep(2)
    assertSuccess(
        count,
        0,
        raw_res=True,
        msg="The TTL index on the long field should remove every expired document",
    )
