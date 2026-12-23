"""
Tests for the _id the update command reports when an upsert inserts a document.

Covers the BSON type of the reported _id for each type an _id may hold, the _id
values that an upsert rejects, the part of the statement the _id comes from
(query, replacement, $set or $setOnInsert), several upserts in one command, _id
documents that hold arrays, nested arrays and deprecated types, and finding a
stored MinKey or MaxKey _id.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import bson
import pytest
from bson import Binary, Code, Decimal128, Int64, MaxKey, MinKey, Regex
from bson.codec_options import CodecOptions
from bson.raw_bson import RawBSONDocument

from documentdb_tests.framework.assertions import assertProperties, assertResult, assertSuccess
from documentdb_tests.framework.error_codes import (
    BAD_VALUE_ERROR,
    INVALID_BSON_ID_ERROR,
    NOT_EXACT_VALUE_FIELD_ERROR,
)
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.property_checks import Eq, IsType, PerDoc
from documentdb_tests.framework.test_case import BaseTestCase
from documentdb_tests.framework.test_constants import (
    DATE_BEFORE_EPOCH,
    DECIMAL128_HALF,
    DECIMAL128_MAX,
    DECIMAL128_NEGATIVE_ONE_AND_HALF,
    DECIMAL128_ONE_AND_HALF,
    DECIMAL128_TWO_AND_HALF,
    DOUBLE_ONE_AND_HALF,
    DOUBLE_TWO_AND_HALF,
    INT32_MAX,
    INT64_MAX,
    INT64_MIN,
    INT64_ZERO,
    OID_MAX_SIGNED32,
    TS_EPOCH,
    TS_MAX_SIGNED32,
    TS_MAX_UNSIGNED32,
)

RAW_CODEC = CodecOptions(document_class=RawBSONDocument)


def _raw_doc(prefix: dict, undefined_field: str) -> RawBSONDocument:
    """A document of prefix's fields followed by undefined_field holding undefined (0x06).

    bson.encode does not write the deprecated undefined type, so the element is appended by hand.
    """
    elements = bson.encode(prefix)[4:-1] + b"\x06" + undefined_field.encode() + b"\x00"
    return RawBSONDocument((4 + len(elements) + 1).to_bytes(4, "little") + elements + b"\x00")


def _raw_array_doc(field: str) -> RawBSONDocument:
    """{<field>: [undefined]}: a document whose one field is an array holding undefined."""
    array_elements = b"\x060\x00"
    array = (4 + len(array_elements) + 1).to_bytes(4, "little") + array_elements + b"\x00"
    elements = b"\x04" + field.encode() + b"\x00" + array
    return RawBSONDocument((4 + len(elements) + 1).to_bytes(4, "little") + elements + b"\x00")


def _upserted(value: Any) -> dict:
    """The reply of one update statement whose upsert inserted a document with _id value."""
    return {"n": 1, "nModified": 0, "upserted": [{"index": 0, "_id": value}], "ok": 1.0}


def _upsert_query_id(value: Any) -> list:
    """One upsert statement that finds no document by _id value and sets n."""
    return [{"q": {"_id": value}, "u": {"$set": {"n": 1}}, "upsert": True}]


@dataclass(frozen=True)
class UpsertIdTest(BaseTestCase):
    """An update command on an empty collection and the reply it gives."""

    updates: Any = None


# Property [Upserted Id Type]: the _id an upsert takes from the query is reported
# with the value and BSON type the query holds.
TYPE_TESTS: list[UpsertIdTest] = [
    UpsertIdTest(
        "upserted_id_double_fraction",
        updates=_upsert_query_id(DOUBLE_TWO_AND_HALF),
        expected=_upserted(DOUBLE_TWO_AND_HALF),
        msg="Should report a fractional double _id as the same double",
    ),
    UpsertIdTest(
        "upserted_id_double_whole",
        updates=_upsert_query_id(4.0),
        expected=_upserted(4.0),
        msg="Should report a whole-number double _id as a double, not an integer",
    ),
    UpsertIdTest(
        "upserted_id_string",
        updates=_upsert_query_id("upsert key"),
        expected=_upserted("upsert key"),
        msg="Should report a string _id as the same string",
    ),
    UpsertIdTest(
        "upserted_id_object",
        updates=_upsert_query_id({"p": 5, "m": "q"}),
        expected=_upserted({"p": 5, "m": "q"}),
        msg="Should report a document _id as the same document",
    ),
    UpsertIdTest(
        "upserted_id_bin_data",
        updates=_upsert_query_id(Binary(b"\x01\x02", 128)),
        expected=_upserted(Binary(b"\x01\x02", 128)),
        msg="Should report a binData _id with its subtype",
    ),
    UpsertIdTest(
        "upserted_id_object_id",
        updates=_upsert_query_id(OID_MAX_SIGNED32),
        expected=_upserted(OID_MAX_SIGNED32),
        msg="Should report an ObjectId _id as the same ObjectId",
    ),
    UpsertIdTest(
        "upserted_id_bool_true",
        updates=_upsert_query_id(True),
        expected=_upserted(True),
        msg="Should report a true _id as boolean true",
    ),
    UpsertIdTest(
        "upserted_id_bool_false",
        updates=_upsert_query_id(False),
        expected=_upserted(False),
        msg="Should report a false _id as boolean false",
    ),
    UpsertIdTest(
        "upserted_id_date",
        updates=_upsert_query_id(DATE_BEFORE_EPOCH),
        expected=_upserted(DATE_BEFORE_EPOCH),
        msg="Should report a date _id before 1970 as the same date",
    ),
    UpsertIdTest(
        "upserted_id_null",
        updates=_upsert_query_id(None),
        expected=_upserted(None),
        msg="Should report a null _id as null",
    ),
    UpsertIdTest(
        "upserted_id_int",
        updates=_upsert_query_id(INT32_MAX),
        expected=_upserted(INT32_MAX),
        msg="Should report an int32 _id as the same int32",
    ),
    UpsertIdTest(
        "upserted_id_long_max",
        updates=_upsert_query_id(INT64_MAX),
        expected=_upserted(INT64_MAX),
        msg="Should report the largest int64 _id as the same int64",
    ),
    UpsertIdTest(
        "upserted_id_long_min",
        updates=_upsert_query_id(INT64_MIN),
        expected=_upserted(INT64_MIN),
        msg="Should report the smallest int64 _id as the same int64",
    ),
    UpsertIdTest(
        "upserted_id_timestamp",
        updates=_upsert_query_id(TS_MAX_UNSIGNED32),
        expected=_upserted(TS_MAX_UNSIGNED32),
        msg="Should report a timestamp _id with the high bit of its seconds set unchanged",
    ),
    UpsertIdTest(
        "upserted_id_decimal",
        updates=_upsert_query_id(DECIMAL128_ONE_AND_HALF),
        expected=_upserted(DECIMAL128_ONE_AND_HALF),
        msg="Should report a decimal128 _id as the same decimal128",
    ),
    UpsertIdTest(
        "upserted_id_decimal_max",
        updates=_upsert_query_id(DECIMAL128_MAX),
        expected=_upserted(DECIMAL128_MAX),
        msg="Should report the largest decimal128 _id with all 34 digits",
    ),
    UpsertIdTest(
        "upserted_id_min_key",
        updates=_upsert_query_id(MinKey()),
        expected=_upserted(MinKey()),
        msg="Should report a MinKey _id as MinKey",
    ),
    UpsertIdTest(
        "upserted_id_max_key",
        updates=_upsert_query_id(MaxKey()),
        expected=_upserted(MaxKey()),
        msg="Should report a MaxKey _id as MaxKey",
    ),
]

# Property [Upserted Id Rejected]: an upsert rejects an array, regex or undefined
# _id from the update document, and an undefined _id in the query.
REJECTED_TESTS: list[UpsertIdTest] = [
    UpsertIdTest(
        "rejected_array_in_replacement",
        updates=[{"q": {"k": 5}, "u": {"_id": [5, 6]}, "upsert": True}],
        error_code=NOT_EXACT_VALUE_FIELD_ERROR,
        msg="Should reject an array _id in a replacement with error 54",
    ),
    UpsertIdTest(
        "rejected_array_in_set",
        updates=[{"q": {"k": 5}, "u": {"$set": {"_id": [5, 6]}}, "upsert": True}],
        error_code=INVALID_BSON_ID_ERROR,
        msg="Should reject an array _id set by $set with error 53",
    ),
    UpsertIdTest(
        "rejected_regex_in_replacement",
        updates=[{"q": {"k": 5}, "u": {"_id": Regex("^q")}, "upsert": True}],
        error_code=INVALID_BSON_ID_ERROR,
        msg="Should reject a regex _id in a replacement with error 53",
    ),
    UpsertIdTest(
        "rejected_regex_in_set",
        updates=[{"q": {"k": 5}, "u": {"$set": {"_id": Regex("^q")}}, "upsert": True}],
        error_code=INVALID_BSON_ID_ERROR,
        msg="Should reject a regex _id set by $set with error 53",
    ),
    UpsertIdTest(
        "rejected_undefined_in_replacement",
        updates=[{"q": {"k": 5}, "u": _raw_doc({}, "_id"), "upsert": True}],
        error_code=INVALID_BSON_ID_ERROR,
        msg="Should reject an undefined _id in a replacement with error 53",
    ),
    UpsertIdTest(
        "rejected_undefined_in_set_on_insert",
        updates=[{"q": {"k": 5}, "u": {"$setOnInsert": _raw_doc({}, "_id")}, "upsert": True}],
        error_code=INVALID_BSON_ID_ERROR,
        msg="Should reject an undefined _id set by $setOnInsert with error 53",
    ),
    UpsertIdTest(
        "rejected_undefined_in_query",
        updates=[{"q": _raw_doc({}, "_id"), "u": {"$set": {"n": 1}}, "upsert": True}],
        error_code=BAD_VALUE_ERROR,
        msg="Should reject an undefined _id in the upsert query with error 2",
    ),
]

# Property [Upserted Id Source]: the reported _id is the one the replacement,
# $set or $setOnInsert gives, with its BSON type.
SOURCE_TESTS: list[UpsertIdTest] = [
    UpsertIdTest(
        "source_replacement_timestamp",
        updates=[{"q": {"k": 5}, "u": {"_id": TS_MAX_SIGNED32, "k": 6}, "upsert": True}],
        expected=_upserted(TS_MAX_SIGNED32),
        msg="Should report the timestamp _id of the replacement document",
    ),
    UpsertIdTest(
        "source_set_decimal",
        updates=[
            {
                "q": {"k": 5},
                "u": {"$set": {"_id": DECIMAL128_NEGATIVE_ONE_AND_HALF}},
                "upsert": True,
            }
        ],
        expected=_upserted(DECIMAL128_NEGATIVE_ONE_AND_HALF),
        msg="Should report the decimal128 _id that $set gives",
    ),
    UpsertIdTest(
        "source_set_on_insert_long",
        updates=[{"q": {"k": 5}, "u": {"$setOnInsert": {"_id": INT64_ZERO}}, "upsert": True}],
        expected=_upserted(INT64_ZERO),
        msg="Should report the int64 _id that $setOnInsert gives",
    ),
    UpsertIdTest(
        "source_replacement_long_over_decimal_filter",
        updates=[
            {"q": {"_id": Decimal128("9")}, "u": {"_id": Int64(9), "k": 5}, "upsert": True},
        ],
        expected=_upserted(Int64(9)),
        msg="Should report the replacement's int64 _id, not the equal decimal128 of the query",
    ),
]

# Property [Upserted Id Batch]: each upsert of a command is reported with its
# statement index and the BSON type of its _id.
BATCH_TESTS: list[UpsertIdTest] = [
    UpsertIdTest(
        "batch_three_upserts_keep_types",
        updates=(
            _upsert_query_id(MinKey()) + _upsert_query_id(TS_EPOCH) + _upsert_query_id(INT64_MAX)
        ),
        expected={
            "n": 3,
            "nModified": 0,
            "upserted": [
                {"index": 0, "_id": MinKey()},
                {"index": 1, "_id": TS_EPOCH},
                {"index": 2, "_id": INT64_MAX},
            ],
            "ok": 1.0,
        },
        msg="Should report every upsert of the command with its index and _id type",
    ),
]

# Property [Upserted Id Nested]: a document _id is reported with its arrays,
# nested arrays and element types unchanged.
NESTED_TESTS: list[UpsertIdTest] = [
    UpsertIdTest(
        "id_doc_int_array",
        updates=[{"q": {"k": 5}, "u": {"$set": {"_id": {"v": [5, 6]}}}, "upsert": True}],
        expected=_upserted({"v": [5, 6]}),
        msg="Should report a document _id holding an int array unchanged",
    ),
    UpsertIdTest(
        "id_doc_empty_array",
        updates=[{"q": {"k": 5}, "u": {"$set": {"_id": {"v": []}}}, "upsert": True}],
        expected=_upserted({"v": []}),
        msg="Should report a document _id holding an empty array unchanged",
    ),
    UpsertIdTest(
        "id_doc_nested_arrays",
        updates=[{"q": {"k": 5}, "u": {"$set": {"_id": {"v": [[5], [6, 7]]}}}, "upsert": True}],
        expected=_upserted({"v": [[5], [6, 7]]}),
        msg="Should report a document _id holding arrays of arrays unchanged",
    ),
    UpsertIdTest(
        "id_doc_array_mixed_types",
        updates=[
            {
                "q": {"k": 5},
                "u": {
                    "$set": {
                        "_id": {
                            "v": [
                                MinKey(),
                                MaxKey(),
                                DOUBLE_ONE_AND_HALF,
                                DECIMAL128_TWO_AND_HALF,
                                INT64_MAX,
                                TS_EPOCH,
                                False,
                            ]
                        }
                    }
                },
                "upsert": True,
            }
        ],
        expected=_upserted(
            {
                "v": [
                    MinKey(),
                    MaxKey(),
                    DOUBLE_ONE_AND_HALF,
                    DECIMAL128_TWO_AND_HALF,
                    INT64_MAX,
                    TS_EPOCH,
                    False,
                ]
            }
        ),
        msg="Should report each array element of a document _id with its own BSON type",
    ),
    UpsertIdTest(
        "id_doc_decimal",
        updates=[{"q": {"k": 5}, "u": {"$set": {"_id": {"v": DECIMAL128_HALF}}}, "upsert": True}],
        expected=_upserted({"v": DECIMAL128_HALF}),
        msg="Should report a decimal128 field of a document _id as decimal128",
    ),
]


@pytest.mark.parametrize(
    "test", pytest_params(TYPE_TESTS + REJECTED_TESTS + SOURCE_TESTS + BATCH_TESTS + NESTED_TESTS)
)
def test_update_upsert_id_types(collection, test: UpsertIdTest):
    """Test the _id an upsert reports, or the error it gives, for each _id value."""
    result = execute_command(collection, {"update": collection.name, "updates": test.updates})
    assertResult(
        result, expected=test.expected, error_code=test.error_code, raw_res=True, msg=test.msg
    )


def test_update_upserted_id_javascript(collection):
    """Test that a JavaScript _id from the query is reported as the same JavaScript value."""
    result = execute_command(
        collection,
        {"update": collection.name, "updates": _upsert_query_id(Code("function () {}"))},
    )
    assertSuccess(
        result,
        _upserted(Code("function () {}")),
        raw_res=True,
        msg="Should report a JavaScript _id as the same JavaScript value",
    )


# Property [Upserted Id Nested]: an undefined value inside a document _id is
# reported as undefined (type 0x06), read from the raw reply.
RAW_NESTED_TESTS: list[UpsertIdTest] = [
    UpsertIdTest(
        "id_doc_undefined",
        updates=[{"q": {"k": 5}, "u": {"$set": {"_id": _raw_doc({}, "v")}}, "upsert": True}],
        expected=_raw_doc({}, "v").raw,
        msg="Should report an undefined field of a document _id as undefined",
    ),
    UpsertIdTest(
        "id_doc_array_undefined",
        updates=[{"q": {"k": 5}, "u": {"$set": {"_id": _raw_array_doc("v")}}, "upsert": True}],
        expected=_raw_array_doc("v").raw,
        msg="Should report an undefined array element of a document _id as undefined",
    ),
]


@pytest.mark.parametrize("test", pytest_params(RAW_NESTED_TESTS))
def test_update_upsert_id_raw(collection, test: UpsertIdTest):
    """Test the raw bytes of a reported _id that holds a deprecated undefined value."""
    result = execute_command(
        collection,
        {"update": collection.name, "updates": test.updates},
        codec_options=RAW_CODEC,
    )
    assertSuccess(
        result,
        test.expected,
        raw_res=True,
        transform=lambda reply: reply["upserted"][0]["_id"].raw,
        msg=test.msg,
    )


# Property [Upserted Id Source]: with no _id in the query or the update, the
# upsert generates an ObjectId, reports it and stores the document under it.
GENERATED_TESTS: list[UpsertIdTest] = [
    UpsertIdTest(
        "regex_in_query_generates_object_id",
        updates=[{"q": {"_id": Regex("^q")}, "u": {}, "upsert": True}],
        expected={},
        msg="Should generate an ObjectId _id when the query's _id is a regex",
    ),
    UpsertIdTest(
        "generated_id_with_operator",
        updates=[{"q": {"k": 5}, "u": {"$inc": {"m": 1}}, "upsert": True}],
        expected={"k": Eq(5), "m": Eq(1)},
        msg="Should generate an ObjectId _id for an upsert by update operator",
    ),
    UpsertIdTest(
        "generated_id_with_replacement",
        updates=[{"q": {"k": 6}, "u": {"k": 6, "m": 7}, "upsert": True}],
        expected={"k": Eq(6), "m": Eq(7)},
        msg="Should generate an ObjectId _id for an upsert by replacement",
    ),
]


@pytest.mark.parametrize("test", pytest_params(GENERATED_TESTS))
def test_update_upsert_generated_id(collection, test: UpsertIdTest):
    """Test that the generated _id is an ObjectId, is reported, and names the stored document."""
    reply = execute_command(collection, {"update": collection.name, "updates": test.updates})
    reported = reply["upserted"][0]["_id"] if isinstance(reply, dict) else reply
    result = execute_command(collection, {"find": collection.name, "filter": {}})
    assertProperties(
        result,
        PerDoc({"_id": [IsType("objectId"), Eq(reported)], **test.expected}),
        msg=test.msg,
    )


# Property [Upserted Id Stored]: a MinKey or MaxKey _id stored by an upsert is
# found by its own key and not by the other one.
STORED_TESTS: list[UpsertIdTest] = [
    UpsertIdTest(
        "stored_min_key_found_by_id",
        updates=[{"q": {"_id": MinKey()}, "u": {"_id": MinKey(), "k": 5}, "upsert": True}],
        expected=[[{"_id": MinKey(), "k": 5}], []],
        msg="Should find the MinKey _id by MinKey and not by MaxKey",
    ),
    UpsertIdTest(
        "stored_max_key_found_by_id",
        updates=[{"q": {"_id": MaxKey()}, "u": {"_id": MaxKey(), "k": 5}, "upsert": True}],
        expected=[[{"_id": MaxKey(), "k": 5}], []],
        msg="Should find the MaxKey _id by MaxKey and not by MinKey",
    ),
]


@pytest.mark.parametrize("test", pytest_params(STORED_TESTS))
def test_update_upsert_stored_key_id(collection, test: UpsertIdTest):
    """Test finding an upserted MinKey or MaxKey _id by its own key and by the other key."""
    execute_command(collection, {"update": collection.name, "updates": test.updates})
    own = test.updates[0]["q"]["_id"]
    other = MaxKey() if isinstance(own, MinKey) else MinKey()
    batches: Any = []
    for key in (own, other):
        found = execute_command(collection, {"find": collection.name, "filter": {"_id": key}})
        if isinstance(found, Exception):
            batches = found
            break
        batches.append(found["cursor"]["firstBatch"])
    assertSuccess(batches, test.expected, raw_res=True, msg=test.msg)
