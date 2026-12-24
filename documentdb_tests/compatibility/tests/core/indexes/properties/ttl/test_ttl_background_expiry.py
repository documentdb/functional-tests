"""Tests for background expiry through a TTL index.

Validates that the TTL monitor removes an expired document, and that a later
pass over the same index removes a document inserted after the first removal.
The test waits for the monitor's own schedule and changes no server setting.
"""

import time
from datetime import datetime, timedelta, timezone

import pytest

from documentdb_tests.framework.assertions import assertSuccess
from documentdb_tests.framework.executor import execute_command

pytestmark = pytest.mark.index

EXPIRY_WAIT_SECONDS = 120
POLL_SECONDS = 2


def _count_after_expiry(collection):
    """Poll the collection's count until it is 0 or the wait ends; return the last count."""
    deadline = time.time() + EXPIRY_WAIT_SECONDS
    count = None
    while time.time() < deadline:
        res = execute_command(collection, {"count": collection.name})
        count = res.get("n") if isinstance(res, dict) else None
        if count == 0:
            break
        time.sleep(POLL_SECONDS)
    return count


# Property [Background Expiry Across Passes]: the TTL monitor removes an expired
# document, and a later pass over the same index removes a document inserted
# after the first removal.
@pytest.mark.slow
@pytest.mark.ttl
@pytest.mark.no_parallel
def test_ttl_expired_documents_removed_on_two_passes(collection):
    """Test the TTL monitor removes expired documents on two separate passes."""
    execute_command(
        collection,
        {
            "createIndexes": collection.name,
            "indexes": [{"key": {"expiresAt": 1}, "name": "expiresAt_1", "expireAfterSeconds": 0}],
        },
    )
    past = datetime.now(timezone.utc) - timedelta(days=1)
    counts = []
    for doc_id in (1, 2):
        execute_command(
            collection,
            {"insert": collection.name, "documents": [{"_id": doc_id, "expiresAt": past}]},
        )
        counts.append(_count_after_expiry(collection))
    assertSuccess(
        counts,
        [0, 0],
        raw_res=True,
        msg="The TTL monitor should remove an expired document on each of two passes",
    )
