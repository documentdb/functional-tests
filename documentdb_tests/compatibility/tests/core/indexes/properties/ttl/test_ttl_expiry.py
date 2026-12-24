"""Tests for TTL index background expiry.

Validates which documents a TTL pass deletes and which it keeps: past and
future dates, values of every other BSON type, arrays and missing fields,
the expireAfterSeconds window, nested key paths, a 120-byte key name, two
TTL indexes on one collection, TTL indexes in several collections and
databases, and the deleted-documents counter.
"""

import time
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any

import pytest
from bson import Binary, Code, Int64, MaxKey, MinKey, ObjectId, Regex, Timestamp

from documentdb_tests.framework.assertions import assertSuccess
from documentdb_tests.framework.executor import execute_admin_command, execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_case import BaseTestCase
from documentdb_tests.framework.test_constants import (
    DECIMAL128_ONE_AND_HALF,
    OID_EPOCH,
    TS_EPOCH,
)

pytestmark = [pytest.mark.index, pytest.mark.ttl, pytest.mark.slow, pytest.mark.no_parallel]

# Offsets from the time the documents are inserted; resolved to dates at insert time.
HOUR_AGO = -timedelta(hours=1)
TEN_MINUTES_AGO = -timedelta(minutes=10)
HOUR_AHEAD = timedelta(hours=1)
TWO_HOURS_AHEAD = timedelta(hours=2)

# Three default 60-second monitor intervals.
EXPIRY_TIMEOUT_SECONDS = 180


def _object_id_at(offset: timedelta):
    """An ObjectId whose embedded time is the insert time plus offset."""
    return lambda now: ObjectId.from_datetime(now + offset)


def _timestamp_at(offset: timedelta):
    """A Timestamp whose seconds are the insert time plus offset."""
    return lambda now: Timestamp(int((now + offset).timestamp()), 1)


def _resolve(value: Any, now: datetime) -> Any:
    """Replace every timedelta offset in a value with the date it names, and
    every value builder with the value it builds for the insert time."""
    if isinstance(value, timedelta):
        return now + value
    if callable(value):
        return value(now)
    if isinstance(value, dict):
        return {k: _resolve(v, now) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_resolve(v, now) for v in value]
    return value


@pytest.fixture
def ttl_monitor_interval(collection):
    """Shorten the TTL monitor interval to 1 second where the server allows it.

    Where the server refuses the parameter, the test still runs and waits for
    passes at the server's own interval. The fixture talks to the admin
    database directly, so its commands are setup, not commands under test.
    """
    admin = collection.database.client.admin
    try:
        original = admin.command({"getParameter": 1, "ttlMonitorSleepSecs": 1})
        admin.command({"setParameter": 1, "ttlMonitorSleepSecs": 1})
    except Exception:
        original = None
    yield
    if original is not None:
        admin.command({"setParameter": 1, "ttlMonitorSleepSecs": original["ttlMonitorSleepSecs"]})


def _create_and_insert(collection, indexes: list, docs: list) -> None:
    """Insert the documents, then create the TTL indexes; a setup error stops the test."""
    now = datetime.now(timezone.utc)
    collection.insert_many([_resolve(d, now) for d in docs])
    result = execute_command(collection, {"createIndexes": collection.name, "indexes": indexes})
    if isinstance(result, Exception):
        raise result


def _wait_until_removed(targets: list) -> None:
    """Poll until no (collection, _id list) target holds any of its listed _ids."""
    deadline = time.monotonic() + EXPIRY_TIMEOUT_SECONDS
    while time.monotonic() < deadline:
        left = 0
        for coll, ids in targets:
            res = execute_command(coll, {"count": coll.name, "query": {"_id": {"$in": list(ids)}}})
            left += res.get("n", 1) if isinstance(res, dict) else 1
        if left == 0:
            return
        time.sleep(1)


def _remaining_ids(collection):
    return execute_command(
        collection,
        {"find": collection.name, "projection": {"_id": 1}, "sort": {"_id": 1}},
    )


@dataclass(frozen=True)
class TtlExpiryCase(BaseTestCase):
    """A TTL expiry case.

    Attributes:
        indexes: TTL index specs created on the collection.
        docs: Documents inserted; timedelta values become dates relative to the insert.
        removed: _ids a pass must delete; the test waits until they are gone.
        expected: _ids that remain after the pass, sorted.
    """

    indexes: tuple = ()
    docs: tuple = ()
    removed: tuple = ()


TTL_INDEX = {"key": {"expiresAt": 1}, "name": "expiresAt_ttl", "expireAfterSeconds": 0}

# A 120-byte field name for the TTL key.
LONG_KEY = "expires_" + "k" * 112

# Property [Expiry by Value]: a pass deletes a document whose indexed field
# holds a date (or an array holding a date) older than expireAfterSeconds,
# and keeps every other value.
EXPIRY_BY_VALUE_TESTS: list[TtlExpiryCase] = [
    TtlExpiryCase(
        id="future_date_kept",
        indexes=(TTL_INDEX,),
        docs=({"_id": 1, "expiresAt": HOUR_AGO}, {"_id": 2, "expiresAt": HOUR_AHEAD}),
        removed=(1,),
        expected=[{"_id": 2}],
        msg="A pass should delete the past-dated document and keep the future-dated one",
    ),
    TtlExpiryCase(
        id="non_date_values_kept",
        indexes=(TTL_INDEX,),
        docs=(
            {"_id": 1, "expiresAt": HOUR_AGO},
            {"_id": 2, "expiresAt": "yesterday"},
            {"_id": 3, "expiresAt": 5},
            {"_id": 4, "expiresAt": Int64(1_600_000_000_000)},
            {"_id": 5, "expiresAt": 1.5},
            {"_id": 6, "expiresAt": True},
            {"_id": 7, "expiresAt": None},
            {"_id": 8, "expiresAt": {"when": HOUR_AGO}},
            {"_id": 9},
            {"_id": 10, "expiresAt": DECIMAL128_ONE_AND_HALF},
            {"_id": 11, "expiresAt": Binary(b"\x01\x02")},
            {"_id": 12, "expiresAt": OID_EPOCH},
            {"_id": 13, "expiresAt": _object_id_at(HOUR_AGO)},
            {"_id": 14, "expiresAt": Regex("^a")},
            {"_id": 15, "expiresAt": TS_EPOCH},
            {"_id": 16, "expiresAt": _timestamp_at(HOUR_AGO)},
            {"_id": 17, "expiresAt": MinKey()},
            {"_id": 18, "expiresAt": MaxKey()},
        ),
        removed=(1,),
        expected=[{"_id": i} for i in range(2, 19)],
        msg="A pass should keep documents whose indexed field is not a date, including "
        "an ObjectId or Timestamp from the past, or is missing",
    ),
    TtlExpiryCase(
        id="javascript_value_kept",
        indexes=(TTL_INDEX,),
        docs=(
            {"_id": 1, "expiresAt": HOUR_AGO},
            {"_id": 2, "expiresAt": Code("return 1")},
        ),
        removed=(1,),
        expected=[{"_id": 2}],
        msg="A pass should keep a document whose indexed field holds JavaScript code",
    ),
    TtlExpiryCase(
        id="array_earliest_date_counts",
        indexes=(TTL_INDEX,),
        docs=(
            {"_id": 1, "expiresAt": HOUR_AGO},
            {"_id": 2, "expiresAt": [HOUR_AHEAD, HOUR_AGO]},
            {"_id": 3, "expiresAt": [HOUR_AHEAD, TWO_HOURS_AHEAD]},
            {"_id": 4, "expiresAt": []},
        ),
        removed=(1, 2),
        expected=[{"_id": 3}, {"_id": 4}],
        msg="A pass should delete an array holding a past date and keep future-only "
        "and empty arrays",
    ),
]

# Property [Expiry Window]: a date expires only once it is older than
# expireAfterSeconds.
EXPIRY_WINDOW_TESTS: list[TtlExpiryCase] = [
    TtlExpiryCase(
        id="expire_after_seconds_window",
        indexes=({"key": {"expiresAt": 1}, "name": "expiresAt_ttl", "expireAfterSeconds": 1800},),
        docs=(
            {"_id": 1, "expiresAt": HOUR_AGO},
            {"_id": 2, "expiresAt": TEN_MINUTES_AGO},
            {"_id": 3, "expiresAt": HOUR_AHEAD},
        ),
        removed=(1,),
        expected=[{"_id": 2}, {"_id": 3}],
        msg="A pass should keep a date younger than expireAfterSeconds and delete an older one",
    ),
]

# Property [Expiry by Key Path]: a dotted TTL key reads the date at that path only.
EXPIRY_BY_KEY_PATH_TESTS: list[TtlExpiryCase] = [
    TtlExpiryCase(
        id="nested_path_key",
        indexes=(
            {"key": {"meta.expiresAt": 1}, "name": "meta_expiresAt_ttl", "expireAfterSeconds": 0},
        ),
        docs=(
            {"_id": 1, "meta": {"expiresAt": HOUR_AGO}},
            {"_id": 2, "meta": HOUR_AGO},
            {"_id": 3, "meta": {"other": HOUR_AGO}},
            {"_id": 4, "meta": [{"expiresAt": HOUR_AHEAD}, {"expiresAt": HOUR_AGO}]},
        ),
        removed=(1, 4),
        expected=[{"_id": 2}, {"_id": 3}],
        msg="A pass should delete past dates at the dotted path, including through an array, "
        "and keep dates at the parent or a sibling field",
    ),
    TtlExpiryCase(
        id="key_name_120_bytes",
        indexes=({"key": {LONG_KEY: 1}, "name": "wide_key_ttl", "expireAfterSeconds": 0},),
        docs=({"_id": 1, LONG_KEY: HOUR_AGO}, {"_id": 2, LONG_KEY: HOUR_AHEAD}),
        removed=(1,),
        expected=[{"_id": 2}],
        msg="A pass should expire documents by a TTL key with a 120-byte field name",
    ),
]

# Property [Multiple TTL Indexes]: each TTL index of a collection deletes the
# documents it finds expired.
MULTIPLE_TTL_INDEX_TESTS: list[TtlExpiryCase] = [
    TtlExpiryCase(
        id="either_ttl_index_expires",
        indexes=(
            {"key": {"startsAt": 1}, "name": "startsAt_ttl", "expireAfterSeconds": 0},
            {"key": {"endsAt": 1}, "name": "endsAt_ttl", "expireAfterSeconds": 0},
        ),
        docs=(
            {"_id": 1, "startsAt": HOUR_AGO, "endsAt": HOUR_AHEAD},
            {"_id": 2, "startsAt": HOUR_AHEAD, "endsAt": HOUR_AGO},
            {"_id": 3, "startsAt": HOUR_AHEAD, "endsAt": HOUR_AHEAD},
        ),
        removed=(1, 2),
        expected=[{"_id": 3}],
        msg="A pass should delete a document that either TTL index finds expired",
    ),
]

TTL_EXPIRY_TESTS = (
    EXPIRY_BY_VALUE_TESTS
    + EXPIRY_WINDOW_TESTS
    + EXPIRY_BY_KEY_PATH_TESTS
    + MULTIPLE_TTL_INDEX_TESTS
)


@pytest.mark.parametrize("test", pytest_params(TTL_EXPIRY_TESTS))
def test_ttl_expiry(collection, ttl_monitor_interval, test):
    """Test which documents a TTL pass deletes and which it keeps."""
    _create_and_insert(collection, list(test.indexes), list(test.docs))
    _wait_until_removed([(collection, test.removed)])
    assertSuccess(_remaining_ids(collection), test.expected, msg=test.msg)


# Property [Multiple TTL Indexes]: TTL indexes expire documents in every
# collection and database that holds one.
def test_ttl_expiry_in_two_databases(collection, ttl_monitor_interval):
    """Test TTL expiry in two collections of one database and in a second database."""
    client = collection.database.client
    other_db_name = f"{collection.database.name}_2"
    sibling = collection.database[f"{collection.name}_2"]
    other = client[other_db_name][collection.name]
    docs = [{"_id": 1, "expiresAt": HOUR_AGO}, {"_id": 2, "expiresAt": HOUR_AHEAD}]
    colls = [collection, sibling, other]
    try:
        for coll in colls:
            _create_and_insert(coll, [TTL_INDEX], docs)
        _wait_until_removed([(coll, (1,)) for coll in colls])
        results = [_remaining_ids(coll) for coll in colls]
        assertSuccess(
            results,
            [[{"_id": 2}]] * 3,
            raw_res=True,
            transform=lambda rs: [
                r["cursor"]["firstBatch"] if isinstance(r, dict) else repr(r) for r in rs
            ],
            msg="Each collection should lose its past-dated document and keep its future one",
        )
    finally:
        sibling.drop()
        client.drop_database(other_db_name)


def _deleted_documents(server_status):
    return server_status["metrics"]["ttl"]["deletedDocuments"]


# Property [Expiry Metrics]: serverStatus counts the documents TTL passes delete.
def test_ttl_expiry_deleted_documents_metric(collection, ttl_monitor_interval):
    """Test serverStatus metrics.ttl.deletedDocuments grows by the expired documents."""
    before = execute_admin_command(collection, {"serverStatus": 1})
    _create_and_insert(
        collection,
        [TTL_INDEX],
        [
            {"_id": 1, "expiresAt": HOUR_AGO},
            {"_id": 2, "expiresAt": HOUR_AGO},
            {"_id": 3, "expiresAt": HOUR_AGO},
            {"_id": 4, "expiresAt": HOUR_AHEAD},
        ],
    )
    _wait_until_removed([(collection, (1, 2, 3))])
    after = execute_admin_command(collection, {"serverStatus": 1})
    remaining = _remaining_ids(collection)
    deleted_before = _deleted_documents(before)
    assertSuccess(
        {"server_status": after, "remaining": remaining},
        {"deleted_grew_by_at_least_3": True, "remaining": [{"_id": 4}]},
        raw_res=True,
        transform=lambda r: {
            "deleted_grew_by_at_least_3": _deleted_documents(r["server_status"]) - deleted_before
            >= 3,
            "remaining": r["remaining"]["cursor"]["firstBatch"],
        },
        msg="metrics.ttl.deletedDocuments should grow by at least the three expired documents "
        "and the future-dated document should remain",
    )
