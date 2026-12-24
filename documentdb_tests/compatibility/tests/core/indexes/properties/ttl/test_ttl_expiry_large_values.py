"""Tests for TTL index expiry with large expireAfterSeconds values.

Validates which documents a TTL pass deletes and which it keeps when
expireAfterSeconds is above about 24.8 days, up to one below INT32_MAX,
as an int32 and as an Int64, with dates before 1970 included.
"""

import time
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any

import pytest
from bson import Int64

from documentdb_tests.framework.assertions import assertSuccess
from documentdb_tests.framework.executor import execute_admin_command, execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_case import BaseTestCase
from documentdb_tests.framework.test_constants import DATE_Y2K, INT32_MAX_MINUS_1

pytestmark = [pytest.mark.index, pytest.mark.ttl, pytest.mark.slow, pytest.mark.no_parallel]

# Offsets from the time the documents are inserted; resolved to dates at insert time.
THIRTY_DAYS_AGO = -timedelta(days=30)
TWENTY_DAYS_AGO = -timedelta(days=20)
ONE_DAY_AGO = -timedelta(days=1)
ONE_DAY_AHEAD = timedelta(days=1)

# Fixed dates on both sides of the cutoff that INT32_MAX_MINUS_1 seconds (about 68 years) gives.
DATE_1950 = datetime(1950, 1, 1, tzinfo=timezone.utc)
DATE_DAY_AFTER_EPOCH = datetime(1970, 1, 2, tzinfo=timezone.utc)

# One second above the largest expireAfterSeconds a pass compares directly (about 24.8 days).
JUST_ABOVE_LARGE_BOUND = 2143884
ONE_YEAR_SECONDS = 365 * 24 * 3600

# Three default 60-second monitor intervals.
EXPIRY_TIMEOUT_SECONDS = 180


@pytest.fixture
def ttl_monitor_interval(collection):
    """Shorten the TTL monitor interval to 1 second where the server allows it.

    Where the server refuses the parameter, the test still runs and waits for
    passes at the server's own interval.
    """
    original = execute_admin_command(collection, {"getParameter": 1, "ttlMonitorSleepSecs": 1})
    changed = False
    if isinstance(original, dict) and "ttlMonitorSleepSecs" in original:
        set_result = execute_admin_command(
            collection, {"setParameter": 1, "ttlMonitorSleepSecs": 1}
        )
        changed = not isinstance(set_result, Exception)
    yield
    if changed:
        execute_admin_command(
            collection,
            {"setParameter": 1, "ttlMonitorSleepSecs": original["ttlMonitorSleepSecs"]},
        )


def _resolve(value: Any, now: datetime) -> Any:
    """Replace a timedelta offset with the date it names at the insert time."""
    return now + value if isinstance(value, timedelta) else value


def _create_and_insert(collection, expire_after_seconds: Any, docs: tuple) -> None:
    """Insert the documents, then create the TTL index; a setup error stops the test."""
    now = datetime.now(timezone.utc)
    collection.insert_many([{k: _resolve(v, now) for k, v in d.items()} for d in docs])
    result = execute_command(
        collection,
        {
            "createIndexes": collection.name,
            "indexes": [
                {"key": {"t": 1}, "name": "t_ttl", "expireAfterSeconds": expire_after_seconds}
            ],
        },
    )
    if isinstance(result, Exception):
        raise result


def _wait_until_removed(collection, ids: tuple) -> None:
    """Poll until the collection holds none of the listed _ids, or the timeout passes."""
    deadline = time.monotonic() + EXPIRY_TIMEOUT_SECONDS
    while time.monotonic() < deadline:
        res = execute_command(
            collection, {"count": collection.name, "query": {"_id": {"$in": list(ids)}}}
        )
        if isinstance(res, dict) and res.get("n") == 0:
            return
        time.sleep(1)


@dataclass(frozen=True)
class TtlLargeExpiryCase(BaseTestCase):
    """A TTL expiry case with a large expireAfterSeconds.

    Attributes:
        expire_after_seconds: The TTL index's expireAfterSeconds value.
        docs: Documents inserted; timedelta values become dates relative to the insert.
        removed: _ids a pass must delete; the test waits until they are gone.
        expected: _ids that remain after the pass, sorted.
    """

    expire_after_seconds: Any = None
    docs: tuple = ()
    removed: tuple = ()


# Property [Large expireAfterSeconds]: a TTL pass removes documents older than an
# expireAfterSeconds above about 24.8 days and keeps younger ones, for int32 and
# Int64 values up to one below INT32_MAX, dates before 1970 included.
TTL_LARGE_EXPIRY_TESTS: list[TtlLargeExpiryCase] = [
    TtlLargeExpiryCase(
        id="just_above_large_bound",
        expire_after_seconds=JUST_ABOVE_LARGE_BOUND,
        docs=({"_id": 1, "t": THIRTY_DAYS_AGO}, {"_id": 2, "t": TWENTY_DAYS_AGO}),
        removed=(1,),
        expected=[{"_id": 2}],
        msg="A pass should delete the date older than expireAfterSeconds and keep the "
        "younger one",
    ),
    TtlLargeExpiryCase(
        id="one_year_expiry",
        expire_after_seconds=ONE_YEAR_SECONDS,
        docs=(
            {"_id": 1, "t": DATE_Y2K},
            {"_id": 2, "t": ONE_DAY_AGO},
            {"_id": 3, "t": ONE_DAY_AHEAD},
        ),
        removed=(1,),
        expected=[{"_id": 2}, {"_id": 3}],
        msg="A pass should delete a date older than one year and keep a recent and a "
        "future date",
    ),
    TtlLargeExpiryCase(
        id="near_int32_max_expiry",
        expire_after_seconds=INT32_MAX_MINUS_1,
        docs=(
            {"_id": 1, "t": DATE_1950},
            {"_id": 2, "t": DATE_DAY_AFTER_EPOCH},
            {"_id": 3, "t": DATE_Y2K},
        ),
        removed=(1,),
        expected=[{"_id": 2}, {"_id": 3}],
        msg="A pass should delete only the pre-1970 date older than about 68 years and "
        "keep the later dates",
    ),
    TtlLargeExpiryCase(
        id="near_int32_max_expiry_int64",
        expire_after_seconds=Int64(INT32_MAX_MINUS_1),
        docs=({"_id": 1, "t": DATE_1950}, {"_id": 2, "t": DATE_Y2K}),
        removed=(1,),
        expected=[{"_id": 2}],
        msg="A pass with an Int64 expireAfterSeconds should delete the same expired date "
        "as the int32 value",
    ),
]


@pytest.mark.parametrize("test", pytest_params(TTL_LARGE_EXPIRY_TESTS))
def test_ttl_expiry_large_values(collection, ttl_monitor_interval, test):
    """Test which documents a TTL pass deletes with a large expireAfterSeconds."""
    _create_and_insert(collection, test.expire_after_seconds, test.docs)
    _wait_until_removed(collection, test.removed)
    result = execute_command(
        collection, {"find": collection.name, "projection": {"_id": 1}, "sort": {"_id": 1}}
    )
    assertSuccess(result, test.expected, msg=test.msg)
