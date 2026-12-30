"""Tests for Timestamp(0, 0) in update and upsert documents: a top-level zero timestamp of a
replacement document is replaced with the current time, while one set with an update operator or
nested in a replacement keeps its value."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import pytest
from bson import Timestamp

from documentdb_tests.framework.assertions import assertProperties, assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.property_checks import Eq, Len
from documentdb_tests.framework.test_case import BaseTestCase

ZERO = Timestamp(0, 0)


@dataclass(frozen=True)
class ZeroTimestampUpdateTest(BaseTestCase):
    """Update command followed by a find that checks the stored document.

    Attributes:
        docs: Documents inserted before the update.
        update: One entry of the ``updates`` array.
        check: Filter of the follow-up find; it matches only for the expected stored document.
    """

    docs: Any = None
    update: Any = None
    check: Any = None


# Property [Zero Timestamp In Writes]: a top-level Timestamp(0, 0) of a replacement document is
# replaced by a later time; one set by an operator, or nested in a replacement, stays zero.
TESTS: list[ZeroTimestampUpdateTest] = [
    ZeroTimestampUpdateTest(
        "replacement_top_level_zero_replaced",
        docs=[{"_id": 1, "x": 1}],
        update={"q": {"_id": 1}, "u": {"x": ZERO, "n": {"in": ZERO}}},
        check={"x": {"$gt": ZERO}, "n.in": ZERO},
        expected=[{"_id": 1}],
        msg="A replacement should store a later time for a top-level zero timestamp and keep a "
        "nested one",
    ),
    ZeroTimestampUpdateTest(
        "upsert_set_zero_kept",
        docs=[],
        update={"q": {"_id": 1, "x": ZERO}, "u": {"$set": {"y": ZERO}}, "upsert": True},
        check={"x": ZERO, "y": ZERO},
        expected=[{"_id": 1}],
        msg="An upsert from a zero equality with $set should keep both zero timestamps",
    ),
    ZeroTimestampUpdateTest(
        "upsert_replacement_top_level_replaced_nested_kept",
        docs=[],
        update={
            "q": {"_id": 1},
            "u": {"y": ZERO, "n": {"in": [ZERO]}},
            "upsert": True,
        },
        check={"y": {"$gt": ZERO}, "n.in": ZERO},
        expected=[{"_id": 1}],
        msg="An upserted replacement should replace a top-level zero timestamp and keep a "
        "nested one",
    ),
]


@pytest.mark.parametrize("test", pytest_params(TESTS))
def test_update_zero_timestamp(collection, test: ZeroTimestampUpdateTest):
    """Test Timestamp(0, 0) in update and upsert documents."""
    collection.database.create_collection(collection.name)
    if test.docs:
        collection.insert_many(test.docs)
    execute_command(collection, {"update": collection.name, "updates": [test.update]})
    result = execute_command(
        collection,
        {"find": collection.name, "filter": test.check, "projection": {"_id": 1}},
    )
    assertResult(result, expected=test.expected, msg=test.msg)


# Property [Upsert Result]: an upsert whose query and update hold Timestamp(0, 0) reports the new
# document in upserted.
UPSERT_REPORT_TESTS = [test for test in TESTS if test.update.get("upsert")]


@pytest.mark.parametrize("test", pytest_params(UPSERT_REPORT_TESTS))
def test_update_zero_timestamp_upserted(collection, test: ZeroTimestampUpdateTest):
    """Test an upsert with Timestamp(0, 0) reports the upserted document."""
    collection.database.create_collection(collection.name)
    result = execute_command(collection, {"update": collection.name, "updates": [test.update]})
    assertProperties(
        result,
        {"n": Eq(1), "upserted": Len(1), "upserted.0._id": Eq(1)},
        msg="An upsert with Timestamp(0, 0) values should report the upserted document",
        raw_res=True,
    )
