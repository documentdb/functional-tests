"""Tests for find projections that an index can serve without reading the documents."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

import pytest
from bson import Binary, MaxKey, MinKey, ObjectId, Timestamp
from pymongo import IndexModel

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_constants import (
    DECIMAL128_ONE_AND_HALF,
    DOUBLE_HALF,
    INT64_MIN,
)

pytestmark = pytest.mark.find


@dataclass(frozen=True)
class CoveredFindCase(CommandTestCase):
    """Find case with an optional transform applied to the returned documents."""

    transform: Callable[[Any], Any] | None = None


def _find(filter_: dict, projection: dict, sort: dict | None, hint: str) -> Callable:
    """Build the find command for a case, with the collection name filled in at run time."""

    def build(ctx: CommandContext) -> dict:
        cmd: dict[str, Any] = {
            "find": ctx.collection,
            "filter": filter_,
            "projection": projection,
            "hint": hint,
        }
        if sort is not None:
            cmd["sort"] = sort
        return cmd

    return build


def _with_field_order(docs: list[dict]) -> list[dict]:
    """Pair each document with its field names in returned order, so field order is compared."""
    return [{"fields": list(doc), "doc": dict(doc)} for doc in docs]


_ROWS = [
    {"_id": 1, "a": 1, "b": 2},
    {"_id": 2, "a": 2},
    {"_id": 3, "a": 3, "b": 4},
    {"_id": 4, "a": 7, "b": 1},
]

_VALUE_CLASSES = [
    None,
    MinKey(),
    MaxKey(),
    INT64_MIN,
    7,
    DOUBLE_HALF,
    DECIMAL128_ONE_AND_HALF,
    "plain",
    "q" * 1500,
    ObjectId("5f3c9a1e8b2d4c6e7a9b0c1d"),
    False,
    datetime(2031, 5, 17, 4, 5, 6, tzinfo=timezone.utc),
    Timestamp(7, 9),
    {"k": "w"},
    Binary(b"\x05\x06", 128),
]
_VALUE_DOCS = [{"_id": i, "v": v} for i, v in enumerate(_VALUE_CLASSES)]
_VALUES_IN_ORDER = [
    MinKey(),
    None,
    INT64_MIN,
    DOUBLE_HALF,
    DECIMAL128_ONE_AND_HALF,
    7,
    "plain",
    "q" * 1500,
    {"k": "w"},
    Binary(b"\x05\x06", 128),
    ObjectId("5f3c9a1e8b2d4c6e7a9b0c1d"),
    False,
    datetime(2031, 5, 17, 4, 5, 6, tzinfo=timezone.utc),
    Timestamp(7, 9),
    MaxKey(),
]

# Property [Covered Projection]: a projection over indexed fields returns the indexed
# values, in the requested sort direction, whichever index columns hold them.
COVERED_PROJECTION_TESTS: list[CoveredFindCase] = [
    CoveredFindCase(
        "single_field",
        docs=_ROWS,
        indexes=[IndexModel([("a", 1)])],
        command=_find({"a": {"$gte": 0}}, {"_id": 0, "a": 1}, {"a": 1}, "a_1"),
        expected=[{"a": 1}, {"a": 2}, {"a": 3}, {"a": 7}],
        msg="Should return only the indexed field for each matching document in ascending order",
    ),
    CoveredFindCase(
        "descending_order",
        docs=_ROWS,
        indexes=[IndexModel([("a", 1)])],
        command=_find({"a": {"$gte": 0}}, {"_id": 0, "a": 1}, {"a": -1}, "a_1"),
        expected=[{"a": 7}, {"a": 3}, {"a": 2}, {"a": 1}],
        msg="Should return the indexed field in descending order when sorted descending",
    ),
    CoveredFindCase(
        "compound_equality_desc",
        docs=[{"_id": i, "p": 5, "q": 10 * i} for i in (1, 2, 3)],
        indexes=[IndexModel([("p", 1), ("q", 1)])],
        command=_find({"p": 5}, {"_id": 0, "p": 1, "q": 1}, {"q": -1}, "p_1_q_1"),
        expected=[{"p": 5, "q": 30}, {"p": 5, "q": 20}, {"p": 5, "q": 10}],
        msg="Should return both index columns, ordered by the second column descending",
    ),
    CoveredFindCase(
        "id_in_index",
        docs=_ROWS,
        indexes=[IndexModel([("_id", 1), ("a", 1)])],
        command=_find({"_id": {"$gte": 0}}, {"a": 1}, {"_id": -1}, "_id_1_a_1"),
        expected=[{"_id": 4, "a": 7}, {"_id": 3, "a": 3}, {"_id": 2, "a": 2}, {"_id": 1, "a": 1}],
        msg="Should return _id with the indexed field when _id is an index column",
    ),
    CoveredFindCase(
        "id_trailing_index_column",
        docs=[{"_id": i, "k": 2 * i} for i in (1, 2, 3)],
        indexes=[IndexModel([("k", 1), ("_id", 1)])],
        command=_find({}, {"_id": 0, "k": 1}, {"k": 1}, "k_1__id_1"),
        expected=[{"k": 2}, {"k": 4}, {"k": 6}],
        msg="Should omit _id when it is the trailing index column and the projection excludes it",
    ),
]

# Property [Absent Field as Null]: when an index serves the projection, a field that a
# document lacks is returned as null.
ABSENT_FIELD_TESTS: list[CoveredFindCase] = [
    CoveredFindCase(
        "two_fields_absent_null",
        docs=_ROWS,
        indexes=[IndexModel([("a", 1), ("b", 1)])],
        command=_find({"a": {"$gte": 0}}, {"_id": 0, "a": 1, "b": 1}, {"a": 1}, "a_1_b_1"),
        expected=[{"a": 1, "b": 2}, {"a": 2, "b": None}, {"a": 3, "b": 4}, {"a": 7, "b": 1}],
        msg="Should return null for an indexed field that a document does not have",
    ),
]

# Property [Key Order]: fields of a projection served by an index come back in index key
# order, not in the order of the projection.
KEY_ORDER_TESTS: list[CoveredFindCase] = [
    CoveredFindCase(
        "index_order_keys",
        docs=[*_ROWS, {"_id": 5, "a": 9, "b": 9}],
        indexes=[IndexModel([("b", 1), ("a", 1)])],
        command=_find({"b": {"$gte": 0}}, {"_id": 0, "a": 1, "b": 1}, {"b": 1}, "b_1_a_1"),
        expected=[
            {"fields": ["b", "a"], "doc": {"b": 1, "a": 7}},
            {"fields": ["b", "a"], "doc": {"b": 2, "a": 1}},
            {"fields": ["b", "a"], "doc": {"b": 4, "a": 3}},
            {"fields": ["b", "a"], "doc": {"b": 9, "a": 9}},
        ],
        transform=_with_field_order,
        msg="Should return fields in index key order with the first index column first",
    ),
]

# Property [Value Fidelity]: indexed values of every kind come back unchanged.
VALUE_FIDELITY_TESTS: list[CoveredFindCase] = [
    CoveredFindCase(
        "bson_value_types",
        docs=_VALUE_DOCS,
        indexes=[IndexModel([("v", 1)])],
        command=_find({}, {"_id": 0, "v": 1}, {"v": 1}, "v_1"),
        expected=[{"v": v} for v in _VALUES_IN_ORDER],
        msg="Should return every indexed value class unchanged in BSON sort order",
    ),
    CoveredFindCase(
        "bson_value_types_desc",
        docs=_VALUE_DOCS,
        indexes=[IndexModel([("v", 1)])],
        command=_find({}, {"_id": 0, "v": 1}, {"v": -1}, "v_1"),
        expected=[{"v": v} for v in reversed(_VALUES_IN_ORDER)],
        msg="Should return every indexed value class unchanged in reverse BSON sort order",
    ),
    CoveredFindCase(
        "embedded_nul_string",
        docs=[{"_id": 1, "t": "left\x00right"}],
        indexes=[IndexModel([("t", 1)])],
        command=_find({}, {"_id": 0, "t": 1}, None, "t_1"),
        expected=[{"t": "left\x00right"}],
        msg="Should return a string with an embedded NUL character unchanged",
    ),
]

# Property [Fetch Counterpart]: when a projected field is outside the index, or the index
# is multikey, the documents supply the values and an absent field stays absent.
FETCH_COUNTERPART_TESTS: list[CoveredFindCase] = [
    CoveredFindCase(
        "fetch_field_outside_index",
        docs=[{"_id": 1, "a": 1, "b": 2, "c": 3}, {"_id": 2, "a": 2}],
        indexes=[IndexModel([("a", 1), ("b", 1)])],
        command=_find({"a": {"$gte": 0}}, {"_id": 0, "a": 1, "b": 1, "c": 1}, {"a": 1}, "a_1_b_1"),
        expected=[{"a": 1, "b": 2, "c": 3}, {"a": 2}],
        msg="Should omit an absent field when a projected field lies outside the index",
    ),
    CoveredFindCase(
        "multikey_fetch",
        docs=[{"_id": 1, "a": [1, 2], "b": 1}, {"_id": 2, "a": 3, "b": 2}],
        indexes=[IndexModel([("a", 1), ("b", 1)])],
        command=_find({"a": {"$gte": 0}}, {"_id": 0, "a": 1, "b": 1}, {"b": 1}, "a_1_b_1"),
        expected=[{"a": [1, 2], "b": 1}, {"a": 3, "b": 2}],
        msg="Should return array values as stored when the index is multikey",
    ),
]

ALL_TESTS = (
    COVERED_PROJECTION_TESTS
    + ABSENT_FIELD_TESTS
    + KEY_ORDER_TESTS
    + VALUE_FIDELITY_TESTS
    + FETCH_COUNTERPART_TESTS
)


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_find_covered_projection(database_client, collection, test):
    """Test find projections served from an index."""
    collection = test.prepare(database_client, collection)
    ctx = CommandContext.from_collection(collection)
    result = execute_command(collection, test.build_command(ctx))
    assertResult(
        result,
        expected=test.build_expected(ctx),
        error_code=test.error_code,
        msg=test.msg,
        transform=test.transform,
    )
