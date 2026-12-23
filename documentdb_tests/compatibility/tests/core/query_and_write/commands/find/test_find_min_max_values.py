"""Tests for find min and max bounds on a single key: bound semantics, bound values of each type,
and index variants."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

import pytest
from bson import Decimal128, Int64, MaxKey, MinKey, ObjectId
from pymongo import IndexModel

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_constants import (
    FLOAT_INFINITY,
    FLOAT_NAN,
    FLOAT_NEGATIVE_INFINITY,
    INT32_MAX,
    INT32_MIN,
    INT64_MAX,
    INT64_MIN,
)

D2: list[dict[str, Any]] = [
    {"_id": 10 * x + y, "x": x, "y": y} for x in range(1, 4) for y in range(1, 4)
]
S5: list[dict[str, Any]] = [{"_id": i, "x": i} for i in range(1, 6)]
DUP_DOCS: list[dict[str, Any]] = [
    {"_id": i, "x": x} for i, x in enumerate([1, 2, 2, 2, 3], start=1)
]
STR_DOCS: list[dict[str, Any]] = [
    {"_id": i, "x": x} for i, x in enumerate(["", "Ab", "ab", "b", "\u00e9", "\u4e2d"], start=1)
]
BEFORE_EPOCH = datetime(1969, 12, 31, 23, 59, 59, 999000, tzinfo=timezone.utc)
Y2000 = datetime(2000, 1, 1, tzinfo=timezone.utc)
DATE_DOCS: list[dict[str, Any]] = [
    {"_id": i, "x": x}
    for i, x in enumerate(
        [
            BEFORE_EPOCH,
            datetime(1970, 1, 1, tzinfo=timezone.utc),
            datetime(1999, 12, 31, tzinfo=timezone.utc),
            Y2000,
        ],
        start=1,
    )
]
OID_2 = ObjectId("000000000000000000000002")
OID_3 = ObjectId("000000000000000000000003")
OID_DOCS: list[dict[str, Any]] = [{"_id": i, "x": ObjectId(f"{i:024x}")} for i in range(1, 4)]
BOOL_DOCS: list[dict[str, Any]] = [{"_id": 1, "x": False}, {"_id": 2, "x": True}]
OBJ_DOCS: list[dict[str, Any]] = [{"_id": k, "x": {"k": k}} for k in (1, 5, 9)]
ARR_DOCS: list[dict[str, Any]] = [
    {"_id": 1, "x": [1, 2]},
    {"_id": 2, "x": [5]},
    {"_id": 3, "x": []},
]
NULL_DOCS: list[dict[str, Any]] = [
    {"_id": 1, "x": None},
    {"_id": 2},
    {"_id": 3, "x": 1},
    {"_id": 4, "x": 2},
]
NAN_DOCS: list[dict[str, Any]] = [
    {"_id": i, "x": x}
    for i, x in enumerate([FLOAT_NAN, FLOAT_NEGATIVE_INFINITY, -1.5, 0.0, FLOAT_INFINITY], start=1)
]
LIMIT_DOCS: list[dict[str, Any]] = [
    {"_id": i, "x": x}
    for i, x in enumerate([INT64_MIN, INT32_MIN, 0, INT32_MAX, INT64_MAX], start=1)
]
XTYPE1_DOCS: list[dict[str, Any]] = [
    {"_id": 1, "x": 1},
    {"_id": 2, "x": "a"},
    {"_id": 3, "x": {"k": 1}},
    {"_id": 4, "x": ObjectId("000000000000000000000001")},
    {"_id": 5, "x": True},
    {"_id": 6, "x": Y2000},
]
NUM_DOCS: list[dict[str, Any]] = [
    {"_id": i, "x": x} for i, x in enumerate([1, 2, 2.5, 3, 4], start=1)
]
NESTED_DOCS: list[dict[str, Any]] = [{"_id": i, "a": {"b": i}} for i in range(1, 6)]
NESTED_MISSING_DOCS: list[dict[str, Any]] = [
    {"_id": 1, "a": {"b": 1}},
    {"_id": 2, "a": {}},
    {"_id": 3, "a": 1},
    {"_id": 4},
    {"_id": 5, "a": {"b": 3}},
]
NESTED_ARR_DOCS: list[dict[str, Any]] = [
    {"_id": 1, "a": {"b": [1, 5]}},
    {"_id": 2, "a": {"b": 3}},
    {"_id": 3, "a": {"b": [7, 8]}},
]
MK1_DOCS: list[dict[str, Any]] = [
    {"_id": 1, "x": [1, 5]},
    {"_id": 2, "x": [3]},
    {"_id": 3, "x": [7, 8]},
]
GEO_DOCS: list[dict[str, Any]] = [
    {"_id": i, "loc": {"type": "Point", "coordinates": [i, i]}} for i in range(3)
]

# Property [Single Key Bounds]: min is inclusive, max is exclusive, in the key's own direction.
SINGLE_KEY_BOUNDS_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        "desc1_min",
        docs=S5,
        indexes=[IndexModel([("x", -1)])],
        command=lambda ctx: {"find": ctx.collection, "hint": {"x": -1}, "min": {"x": 3}},
        expected=[{"_id": 3, "x": 3}, {"_id": 2, "x": 2}, {"_id": 1, "x": 1}],
        msg="Min on a descending key should return the bound and lower values in descending order.",
    ),
    CommandTestCase(
        "desc1_max",
        docs=S5,
        indexes=[IndexModel([("x", -1)])],
        command=lambda ctx: {"find": ctx.collection, "hint": {"x": -1}, "max": {"x": 3}},
        expected=[{"_id": 5, "x": 5}, {"_id": 4, "x": 4}],
        msg="Max on a descending key should return the values above the bound in descending order.",
    ),
    CommandTestCase(
        "desc1_both",
        docs=S5,
        indexes=[IndexModel([("x", -1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"x": -1},
            "min": {"x": 4},
            "max": {"x": 2},
        },
        expected=[{"_id": 4, "x": 4}, {"_id": 3, "x": 3}],
        msg="Min above max on a descending key should return the values between them.",
    ),
    CommandTestCase(
        "bounds_between_values",
        docs=S5,
        indexes=[IndexModel([("x", 1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"x": 1},
            "min": {"x": 1.5},
            "max": {"x": 3.5},
        },
        expected=[{"_id": 2, "x": 2}, {"_id": 3, "x": 3}],
        msg="Bounds that fall between values should return the values between them.",
    ),
    CommandTestCase(
        "bounds_outside_values",
        docs=S5,
        indexes=[IndexModel([("x", 1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"x": 1},
            "min": {"x": 10},
            "max": {"x": 20},
        },
        expected=[],
        msg="Bounds above every value should return no documents.",
    ),
    CommandTestCase(
        "duplicates",
        docs=DUP_DOCS,
        indexes=[IndexModel([("x", 1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"x": 1},
            "min": {"x": 2},
            "max": {"x": 3},
        },
        expected=[{"_id": 2, "x": 2}, {"_id": 3, "x": 2}, {"_id": 4, "x": 2}],
        msg="A min on a repeated value should return every document with that value.",
    ),
    CommandTestCase(
        "empty_collection",
        docs=[],
        indexes=[IndexModel([("x", 1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"x": 1},
            "min": {"x": 1},
            "max": {"x": 5},
        },
        expected=[],
        msg="Min and max on an empty collection should return no documents.",
    ),
]

# Property [Bound Value Types]: bounds compare by BSON order for values of each type.
BOUND_VALUE_TYPES_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        "value_string",
        docs=STR_DOCS,
        indexes=[IndexModel([("x", 1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"x": 1},
            "min": {"x": "Ab"},
            "max": {"x": "b"},
        },
        expected=[{"_id": 2, "x": "Ab"}, {"_id": 3, "x": "ab"}],
        msg="String bounds should follow binary order, upper case before lower case.",
    ),
    CommandTestCase(
        "value_date",
        docs=DATE_DOCS,
        indexes=[IndexModel([("x", 1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"x": 1},
            "min": {"x": BEFORE_EPOCH},
            "max": {"x": Y2000},
        },
        expected=[
            {"_id": 1, "x": datetime(1969, 12, 31, 23, 59, 59, 999000, tzinfo=timezone.utc)},
            {"_id": 2, "x": datetime(1970, 1, 1, tzinfo=timezone.utc)},
            {"_id": 3, "x": datetime(1999, 12, 31, tzinfo=timezone.utc)},
        ],
        msg="Date bounds before 1970 and at 2000 should return the dates between them.",
    ),
    CommandTestCase(
        "value_objectid",
        docs=OID_DOCS,
        indexes=[IndexModel([("x", 1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"x": 1},
            "min": {"x": OID_2},
            "max": {"x": OID_3},
        },
        expected=[{"_id": 2, "x": ObjectId("000000000000000000000002")}],
        msg="ObjectId bounds should return the ids between them.",
    ),
    CommandTestCase(
        "value_bool",
        docs=BOOL_DOCS,
        indexes=[IndexModel([("x", 1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"x": 1},
            "min": {"x": False},
            "max": {"x": True},
        },
        expected=[{"_id": 1, "x": False}],
        msg="A false min and a true max should return only false.",
    ),
    CommandTestCase(
        "value_object",
        docs=OBJ_DOCS,
        indexes=[IndexModel([("x", 1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"x": 1},
            "min": {"x": {"k": 2}},
            "max": {"x": {"k": 9}},
        },
        expected=[{"_id": 5, "x": {"k": 5}}],
        msg="Embedded document bounds should compare field by field.",
    ),
    CommandTestCase(
        "value_array",
        docs=ARR_DOCS,
        indexes=[IndexModel([("x", 1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"x": 1},
            "min": {"x": [1]},
            "max": {"x": [6]},
        },
        expected=[],
        msg="Array bounds should sort after every scalar element key and select none of them.",
    ),
    CommandTestCase(
        "value_null_missing",
        docs=NULL_DOCS,
        indexes=[IndexModel([("x", 1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"x": 1},
            "min": {"x": None},
            "max": {"x": 2},
        },
        expected=[{"_id": 1, "x": None}, {"_id": 2}, {"_id": 3, "x": 1}],
        msg="A null min should include null and missing values.",
    ),
    CommandTestCase(
        "value_nan_infinity",
        docs=NAN_DOCS,
        indexes=[IndexModel([("x", 1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"x": 1},
            "min": {"x": FLOAT_NAN},
            "max": {"x": FLOAT_INFINITY},
        },
        expected=[
            {"_id": 1, "x": FLOAT_NAN},
            {"_id": 2, "x": FLOAT_NEGATIVE_INFINITY},
            {"_id": 3, "x": -1.5},
            {"_id": 4, "x": 0.0},
        ],
        msg=(
            "A NaN min should start before every number and an Infinity max should "
            "exclude Infinity."
        ),
    ),
    CommandTestCase(
        "value_minkey_maxkey",
        docs=S5,
        indexes=[IndexModel([("x", 1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"x": 1},
            "min": {"x": MinKey()},
            "max": {"x": MaxKey()},
        },
        expected=[
            {"_id": 1, "x": 1},
            {"_id": 2, "x": 2},
            {"_id": 3, "x": 3},
            {"_id": 4, "x": 4},
            {"_id": 5, "x": 5},
        ],
        msg="MinKey and MaxKey bounds should return every document.",
    ),
    CommandTestCase(
        "value_int_limits",
        docs=LIMIT_DOCS,
        indexes=[IndexModel([("x", 1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"x": 1},
            "min": {"x": INT32_MIN},
            "max": {"x": INT64_MAX},
        },
        expected=[{"_id": 2, "x": INT32_MIN}, {"_id": 3, "x": 0}, {"_id": 4, "x": INT32_MAX}],
        msg=(
            "Bounds at the integer limits should include the int32 minimum and exclude "
            "the int64 maximum."
        ),
    ),
    CommandTestCase(
        "cross_type_order",
        docs=XTYPE1_DOCS,
        indexes=[IndexModel([("x", 1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"x": 1},
            "min": {"x": 5},
            "max": {"x": True},
        },
        expected=[
            {"_id": 2, "x": "a"},
            {"_id": 3, "x": {"k": 1}},
            {"_id": 4, "x": ObjectId("000000000000000000000001")},
        ],
        msg="Bounds of two types should return the values of the types between them.",
    ),
    CommandTestCase(
        "numeric_equivalence",
        docs=NUM_DOCS,
        indexes=[IndexModel([("x", 1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"x": 1},
            "min": {"x": Int64(2)},
            "max": {"x": Decimal128("4")},
        },
        expected=[{"_id": 2, "x": 2}, {"_id": 3, "x": 2.5}, {"_id": 4, "x": 3}],
        msg="Long and decimal bounds should select the same documents as equal int bounds.",
    ),
]

# Property [Index Variants]: nested paths, array keys, _id, hashed and 2dsphere keys.
INDEX_VARIANTS_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        "nested_path_single",
        docs=NESTED_DOCS,
        indexes=[IndexModel([("a.b", 1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"a.b": 1},
            "min": {"a.b": 2},
            "max": {"a.b": 4},
        },
        expected=[{"_id": 2, "a": {"b": 2}}, {"_id": 3, "a": {"b": 3}}],
        msg="Bounds on a dotted key should bound the nested value.",
    ),
    CommandTestCase(
        "nested_path_desc",
        docs=NESTED_DOCS,
        indexes=[IndexModel([("a.b", -1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"a.b": -1},
            "min": {"a.b": 4},
            "max": {"a.b": 2},
        },
        expected=[{"_id": 4, "a": {"b": 4}}, {"_id": 3, "a": {"b": 3}}],
        msg="Bounds on a descending dotted key should bound in descending order.",
    ),
    CommandTestCase(
        "nested_path_missing",
        docs=NESTED_MISSING_DOCS,
        indexes=[IndexModel([("a.b", 1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"a.b": 1},
            "min": {"a.b": None},
            "max": {"a.b": 3},
        },
        expected=[{"_id": 2, "a": {}}, {"_id": 3, "a": 1}, {"_id": 4}, {"_id": 1, "a": {"b": 1}}],
        msg="Documents without the dotted path should sort as null.",
    ),
    CommandTestCase(
        "nested_path_array",
        docs=NESTED_ARR_DOCS,
        indexes=[IndexModel([("a.b", 1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"a.b": 1},
            "min": {"a.b": 4},
            "max": {"a.b": 6},
        },
        expected=[{"_id": 1, "a": {"b": [1, 5]}}],
        msg="A nested array in range by one element should be returned once.",
    ),
    CommandTestCase(
        "multikey_single",
        docs=MK1_DOCS,
        indexes=[IndexModel([("x", 1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"x": 1},
            "min": {"x": 4},
            "max": {"x": 6},
        },
        expected=[{"_id": 1, "x": [1, 5]}],
        msg="An array in range by one element should be returned once.",
    ),
    CommandTestCase(
        "id_index",
        docs=S5,
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"_id": 1},
            "min": {"_id": 2},
            "max": {"_id": 4},
        },
        expected=[{"_id": 2, "x": 2}, {"_id": 3, "x": 3}],
        msg="Bounds on the _id index should return the ids between them.",
    ),
    CommandTestCase(
        "hashed_single",
        docs=S5,
        indexes=[IndexModel([("x", "hashed")])],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"x": "hashed"},
            "min": {"x": FLOAT_NEGATIVE_INFINITY},
            "sort": {"_id": 1},
        },
        expected=[
            {"_id": 1, "x": 1},
            {"_id": 2, "x": 2},
            {"_id": 3, "x": 3},
            {"_id": 4, "x": 4},
            {"_id": 5, "x": 5},
        ],
        msg=(
            "Min of negative infinity on a hashed index should be accepted and return "
            "every document (acceptance only: the bound excludes no document)."
        ),
    ),
    CommandTestCase(
        "hashed_compound",
        docs=D2,
        indexes=[IndexModel([("x", 1), ("y", "hashed")])],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"x": 1, "y": "hashed"},
            "min": {"x": 2, "y": MinKey()},
            "sort": {"_id": 1},
        },
        expected=[
            {"_id": 21, "x": 2, "y": 1},
            {"_id": 22, "x": 2, "y": 2},
            {"_id": 23, "x": 2, "y": 3},
            {"_id": 31, "x": 3, "y": 1},
            {"_id": 32, "x": 3, "y": 2},
            {"_id": 33, "x": 3, "y": 3},
        ],
        msg=(
            "Min with MinKey on the hashed key of a compound index should return every "
            "document from the first key value onward."
        ),
    ),
    CommandTestCase(
        "geo_2dsphere",
        docs=GEO_DOCS,
        indexes=[IndexModel([("loc", "2dsphere")])],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"loc": "2dsphere"},
            "max": {"loc": {"type": "Point", "coordinates": [1, 1]}},
        },
        expected=[
            {"_id": 0, "loc": {"type": "Point", "coordinates": [0, 0]}},
            {"_id": 1, "loc": {"type": "Point", "coordinates": [1, 1]}},
            {"_id": 2, "loc": {"type": "Point", "coordinates": [2, 2]}},
        ],
        msg=(
            "Max on a 2dsphere index should be accepted and return every document "
            "(acceptance only: the bound excludes no document)."
        ),
    ),
]

TEST_FIND_MIN_MAX_VALUES_TESTS = (
    SINGLE_KEY_BOUNDS_TESTS + BOUND_VALUE_TYPES_TESTS + INDEX_VARIANTS_TESTS
)


@pytest.mark.parametrize("test", pytest_params(TEST_FIND_MIN_MAX_VALUES_TESTS))
def test_find_min_max_values(database_client, collection, test):
    """Test find min and max bounds on a single key."""
    collection = test.prepare(database_client, collection)
    ctx = CommandContext.from_collection(collection)
    result = execute_command(collection, test.build_command(ctx))
    assertResult(
        result,
        expected=test.build_expected(ctx),
        error_code=test.error_code,
        msg=test.msg,
        nan=True,
    )
