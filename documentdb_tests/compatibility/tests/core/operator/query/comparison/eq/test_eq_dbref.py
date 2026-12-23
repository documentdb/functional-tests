"""Tests for implicit equality with DBRef-shaped documents ($ref, $id, $db).

Covers which key orders and extra fields match stored references, array values of
references, and the $-prefixed keys that are rejected when the field document is not a
reference.
"""

import pytest
from bson import SON, DBRef

from documentdb_tests.compatibility.tests.core.operator.query.utils.query_test_case import (
    QueryTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import BAD_VALUE_ERROR
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

DOCS = [
    {"_id": 1, "r": DBRef("c", 1)},
    {"_id": 2, "r": DBRef("c", 1, "d")},
    {"_id": 3, "r": DBRef("c", 2)},
    {"_id": 4, "r": SON([("$ref", "c"), ("$id", 1), ("x", 5)])},
    {"_id": 5, "r": SON([("$id", 3), ("$ref", "e")])},
    {"_id": 6, "r": [DBRef("c", 1), DBRef("e", 7)]},
]

# Property [DBRef Document Match]: a field document that starts with $ref and $id (with
# $db or other fields after them) is compared as a whole document, so key order and
# every field count; an array element that equals it matches too.
DBREF_DOCUMENT_MATCH_TESTS: list[QueryTestCase] = [
    QueryTestCase(
        id="dbref_ref_and_id",
        filter={"r": SON([("$ref", "c"), ("$id", 1)])},
        expected=[{"_id": 1}, {"_id": 6}],
        msg="{$ref, $id} should match the equal reference and the array that holds it",
    ),
    QueryTestCase(
        id="dbref_ref_id_and_db",
        filter={"r": SON([("$ref", "c"), ("$id", 1), ("$db", "d")])},
        expected=[{"_id": 2}],
        msg="{$ref, $id, $db} should match only the reference with that database",
    ),
    QueryTestCase(
        id="dbref_id_before_ref_no_match",
        filter={"r": SON([("$id", 1), ("$ref", "c")])},
        expected=[],
        msg="{$id, $ref} should not match references stored as {$ref, $id}",
    ),
    QueryTestCase(
        id="dbref_with_extra_field",
        filter={"r": SON([("$ref", "c"), ("$id", 1), ("x", 5)])},
        expected=[{"_id": 4}],
        msg="{$ref, $id} with an extra field should match only the document with that field",
    ),
    QueryTestCase(
        id="dbref_id_ref_stored_order_matches",
        filter={"r": SON([("$id", 3), ("$ref", "e")])},
        expected=[{"_id": 5}],
        msg="{$id, $ref} should match a document stored in that key order",
    ),
    QueryTestCase(
        id="dbref_array_of_dbref_documents",
        filter={"r": [SON([("$ref", "c"), ("$id", 1)]), SON([("$ref", "e"), ("$id", 7)])]},
        expected=[{"_id": 6}],
        msg="An array of two reference documents should match the equal stored array",
    ),
    QueryTestCase(
        id="dbref_plain_key_first_no_match",
        filter={"r": SON([("k", 1), ("$ref", "c")])},
        expected=[],
        msg="A document whose first key is not $-prefixed should be a plain value with no match",
    ),
    QueryTestCase(
        id="dbref_keys_at_top_level",
        filter=SON([("$ref", "c"), ("$id", 1)]),
        expected=[],
        msg="$ref and $id as top-level filter fields should match no document",
    ),
]

# Property [DBRef Member Errors]: a field document made only of $id, $ref or $db, or of
# $db with one of the others, is not a reference and its first key is rejected as an
# unknown operator.
DBREF_MEMBER_ERROR_TESTS: list[QueryTestCase] = [
    QueryTestCase(
        id="dbref_id_only_error",
        filter={"r": {"$id": 1}},
        error_code=BAD_VALUE_ERROR,
        msg="{$id} alone should be rejected with error 2",
    ),
    QueryTestCase(
        id="dbref_ref_only_error",
        filter={"r": {"$ref": "c"}},
        error_code=BAD_VALUE_ERROR,
        msg="{$ref} alone should be rejected with error 2",
    ),
    QueryTestCase(
        id="dbref_db_only_error",
        filter={"r": {"$db": "d"}},
        error_code=BAD_VALUE_ERROR,
        msg="{$db} alone should be rejected with error 2",
    ),
    QueryTestCase(
        id="dbref_db_and_id_error",
        filter={"r": SON([("$db", "d"), ("$id", 1)])},
        error_code=BAD_VALUE_ERROR,
        msg="{$db, $id} should be rejected with error 2",
    ),
    QueryTestCase(
        id="dbref_db_and_ref_error",
        filter={"r": SON([("$db", "d"), ("$ref", "c")])},
        error_code=BAD_VALUE_ERROR,
        msg="{$db, $ref} should be rejected with error 2",
    ),
]

ALL_TESTS = DBREF_DOCUMENT_MATCH_TESTS + DBREF_MEMBER_ERROR_TESTS


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_eq_dbref(collection, test):
    """Verifies equality with DBRef-shaped field documents."""
    collection.insert_many(DOCS)
    result = execute_command(
        collection,
        {
            "find": collection.name,
            "filter": test.filter,
            "projection": {"_id": 1},
            "sort": {"_id": 1},
        },
    )
    assertResult(result, expected=test.expected, error_code=test.error_code, msg=test.msg)
