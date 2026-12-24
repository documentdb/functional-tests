"""Tests for killOp while the caller holds open cursors.

Validates that killOp with an opid that no operation has leaves every open
cursor of the caller usable.
"""

import pytest

from documentdb_tests.framework.assertions import assertSuccess
from documentdb_tests.framework.executor import execute_admin_command, execute_command
from documentdb_tests.framework.test_constants import INT32_MAX

pytestmark = [pytest.mark.admin, pytest.mark.no_parallel]


# Property [Open Cursors Untouched]: killOp with an opid that no operation has
# leaves the caller's open cursors usable.
def test_killOp_unrelated_opid_cursors_kept(collection):
    """Test killOp with an unrelated opid keeps two open cursors usable."""
    collection.insert_many([{"_id": i} for i in range(5)])
    first = execute_command(
        collection, {"find": collection.name, "sort": {"_id": 1}, "batchSize": 1}
    )
    second = execute_command(
        collection, {"find": collection.name, "sort": {"_id": 1}, "batchSize": 3}
    )
    killed = execute_admin_command(collection, {"killOp": 1, "op": INT32_MAX})
    first_more = execute_command(
        collection,
        {"getMore": first["cursor"]["id"], "collection": collection.name, "batchSize": 1},
    )
    second_more = execute_command(
        collection, {"getMore": second["cursor"]["id"], "collection": collection.name}
    )
    failed = [r for r in (killed, first_more, second_more) if isinstance(r, Exception)]
    if failed:
        result = failed[0]
    else:
        result = [
            [d["_id"] for d in first_more["cursor"]["nextBatch"]],
            [d["_id"] for d in second_more["cursor"]["nextBatch"]],
        ]
    assertSuccess(
        result,
        [[1], [3, 4]],
        msg="Should keep both open cursors usable after killOp with an opid no operation has",
        raw_res=True,
    )
