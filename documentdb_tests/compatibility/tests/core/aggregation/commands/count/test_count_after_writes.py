"""Tests for the count command after documents are written, deleted or dropped."""

from __future__ import annotations

import pytest

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params


def _insert_one_by_one(count):
    """Return a setup that inserts ``count`` documents with one write each."""

    def setup(collection):
        for i in range(count):
            collection.insert_one({"_id": i, "k": 1})

    return setup


def _delete_all(collection):
    collection.delete_many({})


def _delete_one_from_two(collection):
    collection.insert_many([{"_id": 0, "k": 1}, {"_id": 1, "k": 1}])
    collection.delete_one({"_id": 0})


def _delete_all_then_delete_one(collection):
    collection.insert_many([{"_id": 0, "k": 1}])
    collection.delete_many({})
    collection.delete_one({})


def _drop_collection(collection):
    collection.insert_many([{"_id": 0, "k": 1}, {"_id": 1, "k": 1}])
    collection.drop()


def _drop_database(collection):
    collection.insert_many([{"_id": 0, "k": 1}, {"_id": 1, "k": 1}])
    collection.database.client.drop_database(collection.database.name)


def _upsert_into_empty(collection):
    collection.update_one({}, {"$set": {"_id": 0, "k": 1}}, upsert=True)


def _insert_many_onto_one(collection):
    collection.insert_one({"_id": 0, "k": 1})
    collection.insert_many([{"_id": 1, "k": 1}, {"_id": 2, "k": 1}, {"_id": 3, "k": 1}])


def _count(ctx):
    return {"count": ctx.collection}


def _count_query(ctx):
    return {"count": ctx.collection, "query": {"k": 1}}


# Property [Count After Writes]: count reports the number of documents the
# collection holds after single inserts, bulk inserts, upserts, deletes and
# drops, with or without a query.
COUNT_AFTER_WRITES_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        "count_after_two_single_inserts",
        docs=[],
        setup=_insert_one_by_one(2),
        command=_count,
        expected={"n": 2, "ok": 1.0},
        msg="count should return 2 after two single-document inserts",
    ),
    CommandTestCase(
        "count_after_delete_one",
        docs=[],
        setup=_delete_one_from_two,
        command=_count,
        expected={"n": 1, "ok": 1.0},
        msg="count should return 1 after deleting one of two documents",
    ),
    CommandTestCase(
        "count_after_delete_many_all",
        docs=[{"_id": i, "k": 1} for i in range(3)],
        setup=_delete_all,
        command=_count,
        expected={"n": 0, "ok": 1.0},
        msg="count should return 0 after deleting every document",
    ),
    CommandTestCase(
        "count_query_after_delete_many_all",
        docs=[{"_id": i, "k": 1} for i in range(3)],
        setup=_delete_all,
        command=_count_query,
        expected={"n": 0, "ok": 1.0},
        msg="count with a query should return 0 after deleting every document",
    ),
    CommandTestCase(
        "count_after_delete_one_on_empty",
        docs=[],
        setup=_delete_all_then_delete_one,
        command=_count,
        expected={"n": 0, "ok": 1.0},
        msg="count should return 0 after a delete on an already emptied collection",
    ),
    CommandTestCase(
        "count_after_hundred_single_inserts",
        docs=[],
        setup=_insert_one_by_one(100),
        command=_count,
        expected={"n": 100, "ok": 1.0},
        msg="count should return 100 after one hundred single-document inserts",
    ),
    CommandTestCase(
        "count_query_after_hundred_single_inserts",
        docs=[],
        setup=_insert_one_by_one(100),
        command=_count_query,
        expected={"n": 100, "ok": 1.0},
        msg="count with a query should return 100 after one hundred single-document inserts",
    ),
    CommandTestCase(
        "count_after_drop",
        docs=[],
        setup=_drop_collection,
        command=_count,
        expected={"n": 0, "ok": 1.0},
        msg="count should return 0 after the collection is dropped",
    ),
    CommandTestCase(
        "count_after_drop_database",
        docs=[],
        setup=_drop_database,
        command=_count,
        expected={"n": 0, "ok": 1.0},
        msg="count should return 0 after the database is dropped",
    ),
    CommandTestCase(
        "count_after_upsert_into_empty",
        docs=[],
        setup=_upsert_into_empty,
        command=_count,
        expected={"n": 1, "ok": 1.0},
        msg="count should return 1 after an upsert into an empty collection",
    ),
    CommandTestCase(
        "count_query_after_upsert_into_empty",
        docs=[],
        setup=_upsert_into_empty,
        command=_count_query,
        expected={"n": 1, "ok": 1.0},
        msg="count with a query should return 1 after an upsert into an empty collection",
    ),
    CommandTestCase(
        "count_after_insert_many_onto_one",
        docs=[],
        setup=_insert_many_onto_one,
        command=_count,
        expected={"n": 4, "ok": 1.0},
        msg="count should return 4 after a bulk insert of three onto one document",
    ),
    CommandTestCase(
        "count_query_after_insert_many_onto_one",
        docs=[],
        setup=_insert_many_onto_one,
        command=_count_query,
        expected={"n": 4, "ok": 1.0},
        msg="count with a query should return 4 after a bulk insert of three onto one document",
    ),
]


@pytest.mark.parametrize("test", pytest_params(COUNT_AFTER_WRITES_TESTS))
def test_count_after_writes(database_client, collection, test):
    """Test count after documents are written, deleted or dropped."""
    collection = test.prepare(database_client, collection)
    test.setup(collection)
    ctx = CommandContext.from_collection(collection)
    result = execute_command(collection, test.build_command(ctx))
    assertResult(
        result,
        expected=test.build_expected(ctx),
        error_code=test.error_code,
        msg=test.msg,
        raw_res=True,
    )
