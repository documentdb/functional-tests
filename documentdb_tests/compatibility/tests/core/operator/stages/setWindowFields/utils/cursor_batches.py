"""Read an aggregate cursor batch by batch, up to its end or the first failing batch.

A data-dependent error is raised when processing reaches the failing document, so
the documents before it can already have been delivered (TEST_COVERAGE.md §6). The
helper returns those documents and the error code together, so a test checks both
with a single assertion.
"""

from __future__ import annotations

from typing import Any

from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.infra_exceptions import INFRA_EXCEPTION_TYPES


def read_batches(collection, reply: Any, batch_size: int) -> Any:
    """Follow an aggregate's cursor with getMore until it ends or a batch fails.

    ``reply`` is the result of an aggregate run with ``"cursor": {"batchSize":
    batch_size}``. Each getMore uses the same batch size. Returns:

        {"rows": [every document delivered, in order], "error_code": <code or None>}

    An aggregate that fails at once gives no rows and its error code. A batch that
    fails returns none of its documents. An infrastructure error is returned as-is,
    so the assertion reports it as one.
    """
    rows: list[Any] = []
    batch = "firstBatch"
    while not isinstance(reply, Exception):
        cursor = reply["cursor"]
        rows.extend(cursor[batch])
        if cursor["id"] == 0:
            return {"rows": rows, "error_code": None}
        reply = execute_command(
            collection,
            {"getMore": cursor["id"], "collection": collection.name, "batchSize": batch_size},
        )
        batch = "nextBatch"
    if isinstance(reply, INFRA_EXCEPTION_TYPES):
        return reply
    return {"rows": rows, "error_code": getattr(reply, "code", None)}
