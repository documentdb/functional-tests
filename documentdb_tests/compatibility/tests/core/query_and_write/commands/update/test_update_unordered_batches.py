"""Tests for unordered update batches made of several upserts, several errors or both.

Validates the count, the upserted entries and the write errors of the reply,
each listed in statement order.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import pytest

from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import FAILED_TO_PARSE_ERROR
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_case import BaseTestCase

pytestmark = pytest.mark.update


def _upsert(doc_id: int) -> dict[str, Any]:
    return {"q": {"_id": doc_id}, "u": {"$set": {"v": doc_id}}, "upsert": True}


def _unknown_modifier(doc_id: int) -> dict[str, Any]:
    return {"q": {"_id": doc_id}, "u": {"$notAnUpdateOperator": {"v": 1}}}


@dataclass(frozen=True)
class UnorderedBatchTest(BaseTestCase):
    """Unordered update batch.

    Attributes:
        updates: The update statements, in order.
    """

    updates: list[dict[str, Any]] = field(default_factory=list)


def _reply_summary(result):
    """Keep n, the upserted entries and the index and code of each write error."""
    return {
        "n": result["n"],
        "upserted": result.get("upserted", []),
        "writeErrors": [
            {"index": e["index"], "code": e["code"]} for e in result.get("writeErrors", [])
        ],
    }


# Property [update Unordered Batches]: an unordered batch runs every statement; the reply
# counts the upserts in n and lists the upserted documents and the write errors by
# statement index, in statement order.
UNORDERED_BATCH_TESTS: list[UnorderedBatchTest] = [
    UnorderedBatchTest(
        "unordered_all_upserts",
        updates=[_upsert(i) for i in range(30, 38)],
        expected={
            "n": 8,
            "upserted": [{"index": i, "_id": 30 + i} for i in range(8)],
            "writeErrors": [],
        },
        msg="Every upsert of an unordered batch should be reported in statement order",
    ),
    UnorderedBatchTest(
        "unordered_all_errors",
        updates=[_unknown_modifier(i) for i in range(40, 46)],
        expected={
            "n": 0,
            "upserted": [],
            "writeErrors": [{"index": i, "code": FAILED_TO_PARSE_ERROR} for i in range(6)],
        },
        msg="Every failing statement of an unordered batch should get its own write error",
    ),
    UnorderedBatchTest(
        "unordered_upserts_and_errors",
        updates=[_unknown_modifier(50 + i) if i % 2 == 0 else _upsert(50 + i) for i in range(8)],
        expected={
            "n": 4,
            "upserted": [{"index": i, "_id": 50 + i} for i in range(1, 8, 2)],
            "writeErrors": [{"index": i, "code": FAILED_TO_PARSE_ERROR} for i in range(0, 8, 2)],
        },
        msg="An unordered batch should report upserts and write errors at their own indexes",
    ),
]


@pytest.mark.parametrize("test", pytest_params(UNORDERED_BATCH_TESTS))
def test_update_unordered_batches(collection, test):
    """Test the reply of an unordered update batch of upserts and failing statements."""
    collection.insert_one({"_id": 1, "v": 0})
    result = execute_command(
        collection,
        {"update": collection.name, "updates": test.updates, "ordered": False},
    )
    assertResult(
        result,
        expected=test.expected,
        transform=_reply_summary,
        properties=False,
        raw_res=True,
        msg=test.msg,
    )
