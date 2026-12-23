"""
Tests for the _id findAndModify reports in lastErrorObject when an upsert inserts a document.

Covers the BSON type of the reported _id for MinKey, MaxKey, double, decimal128,
int64, timestamp and boolean values, and for document _ids that hold an array or
a decimal128 field.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import pytest
from bson import MaxKey, MinKey

from documentdb_tests.framework.assertions import assertSuccess
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_case import BaseTestCase
from documentdb_tests.framework.test_constants import (
    DECIMAL128_HALF,
    DECIMAL128_ONE_AND_HALF,
    DOUBLE_TWO_AND_HALF,
    INT64_MAX,
    TS_MAX_UNSIGNED32,
)


@dataclass(frozen=True)
class UpsertIdTest(BaseTestCase):
    """A findAndModify upsert on an empty collection by the query _id value."""

    value: Any = None


def _upserted(value: Any) -> dict:
    """The reply of a findAndModify whose upsert inserted a document with _id value."""
    return {
        "lastErrorObject": {"n": 1, "updatedExisting": False, "upserted": value},
        "value": None,
        "ok": 1.0,
    }


# Property [Upserted Id Type]: the _id an upsert takes from the query is reported
# in lastErrorObject.upserted with the value and BSON type the query holds.
TYPE_TESTS: list[UpsertIdTest] = [
    UpsertIdTest(
        "upserted_id_min_key",
        value=MinKey(),
        expected=_upserted(MinKey()),
        msg="Should report a MinKey _id as MinKey",
    ),
    UpsertIdTest(
        "upserted_id_max_key",
        value=MaxKey(),
        expected=_upserted(MaxKey()),
        msg="Should report a MaxKey _id as MaxKey",
    ),
    UpsertIdTest(
        "upserted_id_double",
        value=DOUBLE_TWO_AND_HALF,
        expected=_upserted(DOUBLE_TWO_AND_HALF),
        msg="Should report a double _id as the same double",
    ),
    UpsertIdTest(
        "upserted_id_decimal",
        value=DECIMAL128_ONE_AND_HALF,
        expected=_upserted(DECIMAL128_ONE_AND_HALF),
        msg="Should report a decimal128 _id as the same decimal128",
    ),
    UpsertIdTest(
        "upserted_id_long",
        value=INT64_MAX,
        expected=_upserted(INT64_MAX),
        msg="Should report an int64 _id as the same int64",
    ),
    UpsertIdTest(
        "upserted_id_timestamp",
        value=TS_MAX_UNSIGNED32,
        expected=_upserted(TS_MAX_UNSIGNED32),
        msg="Should report a timestamp _id with the high bit of its seconds set unchanged",
    ),
    UpsertIdTest(
        "upserted_id_bool_false",
        value=False,
        expected=_upserted(False),
        msg="Should report a false _id as boolean false",
    ),
    UpsertIdTest(
        "upserted_id_id_doc_int_array",
        value={"v": [5, 6]},
        expected=_upserted({"v": [5, 6]}),
        msg="Should report a document _id holding an int array unchanged",
    ),
    UpsertIdTest(
        "upserted_id_id_doc_decimal",
        value={"v": DECIMAL128_HALF},
        expected=_upserted({"v": DECIMAL128_HALF}),
        msg="Should report a decimal128 field of a document _id as decimal128",
    ),
]


@pytest.mark.parametrize("test", pytest_params(TYPE_TESTS))
def test_findAndModify_upsert_id_types(collection, test: UpsertIdTest):
    """Test the _id a findAndModify upsert reports for each _id value."""
    result = execute_command(
        collection,
        {
            "findAndModify": collection.name,
            "query": {"_id": test.value},
            "update": {"$set": {"n": 1}},
            "upsert": True,
        },
    )
    assertSuccess(result, test.expected, raw_res=True, msg=test.msg)
