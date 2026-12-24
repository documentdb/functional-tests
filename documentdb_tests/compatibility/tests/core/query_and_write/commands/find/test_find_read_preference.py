"""Tests for the $readPreference field of the find command: each mode, its type, its mode
value and its options."""

from __future__ import annotations

from datetime import datetime, timezone

import pytest
from bson import Binary, Code, Decimal128, Int64, MaxKey, MinKey, ObjectId, Regex, Timestamp

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import (
    BAD_VALUE_ERROR,
    MISSING_FIELD_ERROR,
    TYPE_MISMATCH_ERROR,
)
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

DOCS = [{"_id": 1, "v": "p"}, {"_id": 2, "v": "q"}, {"_id": 3, "v": "p"}]
MATCHED = [{"_id": 1, "v": "p"}, {"_id": 3, "v": "p"}]


def _find(read_preference):
    return {
        "filter": {"v": "p"},
        "sort": {"_id": 1},
        "$readPreference": read_preference,
    }


# Property [Read Preference Modes]: find accepts each documented read preference mode
# and returns the documents its filter matches.
FIND_READ_PREFERENCE_MODE_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        f"mode_{tid}",
        docs=DOCS,
        command=_find({"mode": mode}),
        expected=MATCHED,
        msg=f"find should accept read preference mode {mode} and return the matched documents",
    )
    for tid, mode in [
        ("primary", "primary"),
        ("primary_preferred", "primaryPreferred"),
        ("secondary", "secondary"),
        ("secondary_preferred", "secondaryPreferred"),
        ("nearest", "nearest"),
    ]
]

# Property [Read Preference Type Rejection]: a $readPreference value that is not a
# document (and not null) is rejected with a type mismatch.
FIND_READ_PREFERENCE_TYPE_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        f"type_{tid}",
        docs=DOCS,
        command=_find(val),
        error_code=TYPE_MISMATCH_ERROR,
        msg=f"find should reject a {tid} $readPreference with a type mismatch error",
    )
    for tid, val in [
        ("int32", 7),
        ("int64", Int64(70)),
        ("double", 7.25),
        ("decimal128", Decimal128("7.25")),
        ("string", "nearest"),
        ("bool", False),
        ("array", [{"mode": "nearest"}]),
        ("objectid", ObjectId("65a000000000000000000007")),
        ("datetime", datetime(2021, 6, 15, tzinfo=timezone.utc)),
        ("timestamp", Timestamp(7, 3)),
        ("binary", Binary(b"\x07\x08")),
        ("regex", Regex("^near")),
        ("code", Code("return 7")),
        ("code_with_scope", Code("return k", {"k": 7})),
        ("minkey", MinKey()),
        ("maxkey", MaxKey()),
    ]
]

# Property [Read Preference Null]: a null $readPreference is treated as omitted.
FIND_READ_PREFERENCE_NULL_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        "null_as_omitted",
        docs=DOCS,
        command=_find(None),
        expected=MATCHED,
        msg="find should treat a null $readPreference as omitted and return the matched documents",
    ),
]

# Property [Read Preference Mode Validation]: the document must hold a mode, the mode
# must be a string naming a known mode (case-sensitive), and primary takes no tags.
FIND_READ_PREFERENCE_MODE_VALIDATION_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        "empty_document",
        docs=DOCS,
        command=_find({}),
        error_code=MISSING_FIELD_ERROR,
        msg="find should reject an empty $readPreference document as missing its mode",
    ),
    CommandTestCase(
        "document_without_mode",
        docs=DOCS,
        command=_find({"maxStalenessSeconds": 120}),
        error_code=MISSING_FIELD_ERROR,
        msg="find should reject a $readPreference document that has options but no mode",
    ),
    CommandTestCase(
        "unknown_mode",
        docs=DOCS,
        command=_find({"mode": "closest"}),
        error_code=BAD_VALUE_ERROR,
        msg="find should reject a $readPreference mode that names no known mode",
    ),
    CommandTestCase(
        "mode_wrong_case",
        docs=DOCS,
        command=_find({"mode": "SECONDARY"}),
        error_code=BAD_VALUE_ERROR,
        msg="find should reject a $readPreference mode spelled in another case",
    ),
    CommandTestCase(
        "mode_int32",
        docs=DOCS,
        command=_find({"mode": 2}),
        error_code=TYPE_MISMATCH_ERROR,
        msg="find should reject an integer $readPreference mode with a type mismatch error",
    ),
    CommandTestCase(
        "primary_with_tags",
        docs=DOCS,
        command=_find({"mode": "primary", "tags": [{"zone": "east"}]}),
        error_code=BAD_VALUE_ERROR,
        msg="find should reject tag sets with the primary read preference mode",
    ),
]

# Property [Read Preference Options]: a non-primary mode accepts an empty tag set list
# and a maxStalenessSeconds value.
FIND_READ_PREFERENCE_OPTION_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        "secondary_with_empty_tags",
        docs=DOCS,
        command=_find({"mode": "secondary", "tags": []}),
        expected=MATCHED,
        msg="find should accept an empty tag set list with mode secondary",
    ),
    CommandTestCase(
        "secondary_with_max_staleness",
        docs=DOCS,
        command=_find({"mode": "secondaryPreferred", "maxStalenessSeconds": 120}),
        expected=MATCHED,
        msg="find should accept maxStalenessSeconds 120 with mode secondaryPreferred",
    ),
]

FIND_READ_PREFERENCE_TESTS: list[CommandTestCase] = (
    FIND_READ_PREFERENCE_MODE_TESTS
    + FIND_READ_PREFERENCE_TYPE_TESTS
    + FIND_READ_PREFERENCE_NULL_TESTS
    + FIND_READ_PREFERENCE_MODE_VALIDATION_TESTS
    + FIND_READ_PREFERENCE_OPTION_TESTS
)


@pytest.mark.parametrize("test", pytest_params(FIND_READ_PREFERENCE_TESTS))
def test_find_read_preference(database_client, collection, test):
    """Test find command $readPreference handling."""
    collection = test.prepare(database_client, collection)
    ctx = CommandContext.from_collection(collection)
    command = {"find": collection.name, **test.build_command(ctx)}
    result = execute_command(collection, command)
    assertResult(
        result,
        expected=test.build_expected(ctx),
        error_code=test.error_code,
        msg=test.msg,
    )
