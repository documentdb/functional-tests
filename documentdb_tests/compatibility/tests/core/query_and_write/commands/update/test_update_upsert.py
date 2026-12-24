"""Tests for update command upsert behavior."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import pytest

from documentdb_tests.framework.assertions import (
    assertResult,
    assertSuccess,
    assertSuccessPartial,
)
from documentdb_tests.framework.error_codes import NOT_EXACT_VALUE_FIELD_ERROR
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_case import BaseTestCase


@dataclass(frozen=True)
class UpsertDocTest(BaseTestCase):
    """Test case for upsert document state verification."""

    setup_docs: Any = None
    updates: Any = None
    find_filter: Any = None
    projection: Any = None
    expected_docs: Any = None


def run_upsert(collection, test: UpsertDocTest):
    """Insert optional setup docs, run update, return find result."""
    if test.setup_docs:
        collection.insert_one(test.setup_docs)
    execute_command(collection, {"update": collection.name, "updates": test.updates})
    find = {"find": collection.name, "filter": test.find_filter}
    if test.projection is not None:
        find["projection"] = test.projection
    return execute_command(collection, find)


# Property [Upsert Document Creation]: upsert extracts equality fields from query,
# ignores range operators, creates nested docs from dotted fields, and applies operators.
DOC_TESTS: list[UpsertDocTest] = [
    UpsertDocTest(
        "extracts_equality_fields",
        updates=[{"q": {"_id": 1, "a": 1, "b": 2}, "u": {"$set": {"c": 3}}, "upsert": True}],
        find_filter={"_id": 1},
        expected_docs=[{"_id": 1, "a": 1, "b": 2, "c": 3}],
        msg="upsert should extract equality fields from query into new doc.",
    ),
    UpsertDocTest(
        "range_query_not_extracted",
        updates=[{"q": {"_id": 1, "x": {"$gt": 5}}, "u": {"$set": {"y": 1}}, "upsert": True}],
        find_filter={"_id": 1},
        expected_docs=[{"_id": 1, "y": 1}],
        msg="upsert should not extract range ($gt) fields into new doc.",
    ),
    UpsertDocTest(
        "id_in_query_used",
        updates=[{"q": {"_id": 42}, "u": {"$set": {"x": 1}}, "upsert": True}],
        find_filter={"_id": 42},
        expected_docs=[{"_id": 42, "x": 1}],
        msg="upsert should use _id from query for new doc.",
    ),
    UpsertDocTest(
        "dotted_field_creates_nested",
        updates=[{"q": {"_id": 1, "a.b": 5}, "u": {"$set": {"c": 1}}, "upsert": True}],
        find_filter={"_id": 1},
        expected_docs=[{"_id": 1, "a": {"b": 5}, "c": 1}],
        msg="upsert should create nested doc from dotted field in query.",
    ),
    UpsertDocTest(
        "with_replacement",
        updates=[{"q": {"_id": 1}, "u": {"x": 10, "y": 20}, "upsert": True}],
        find_filter={"_id": 1},
        expected_docs=[{"_id": 1, "x": 10, "y": 20}],
        msg="upsert with replacement should create doc from replacement fields.",
    ),
    UpsertDocTest(
        "setOnInsert_applies_on_insert",
        updates=[{"q": {"_id": 1}, "u": {"$setOnInsert": {"a": 1, "b": 2}}, "upsert": True}],
        find_filter={"_id": 1},
        expected_docs=[{"_id": 1, "a": 1, "b": 2}],
        msg="$setOnInsert should set fields when upsert inserts a new doc.",
    ),
    UpsertDocTest(
        "setOnInsert_ignored_on_match",
        setup_docs={"_id": 1, "x": 10},
        updates=[{"q": {"_id": 1}, "u": {"$setOnInsert": {"a": 99}}, "upsert": True}],
        find_filter={"_id": 1},
        expected_docs=[{"_id": 1, "x": 10}],
        msg="$setOnInsert should not apply when document already exists.",
    ),
]

# Property [Upsert Filter Extraction]: the new document takes dotted paths that share a
# prefix as one subdocument and a dollar-prefixed path component; an empty $in or $all
# adds no field.
FILTER_EXTRACTION_TESTS: list[UpsertDocTest] = [
    UpsertDocTest(
        "shared_prefix_dotted_paths_nest_together",
        updates=[
            {
                "q": {"_id": 1, "dims.h": 2, "dims.w": 3},
                "u": {"$set": {"flag": True}},
                "upsert": True,
            }
        ],
        find_filter={"_id": 1},
        expected_docs=[{"_id": 1, "dims": {"h": 2, "w": 3}, "flag": True}],
        msg="upsert should nest two dotted filter paths with one prefix in one subdocument.",
    ),
    UpsertDocTest(
        "in_empty_array_not_extracted",
        updates=[{"q": {"qty": {"$in": []}}, "u": {"$set": {"flag": True}}, "upsert": True}],
        find_filter={},
        projection={"_id": 0},
        expected_docs=[{"flag": True}],
        msg="upsert should not add a field from an empty $in.",
    ),
    UpsertDocTest(
        "all_empty_array_not_extracted",
        updates=[{"q": {"qty": {"$all": []}}, "u": {"$set": {"flag": True}}, "upsert": True}],
        find_filter={},
        projection={"_id": 0},
        expected_docs=[{"flag": True}],
        msg="upsert should not add a field from an empty $all.",
    ),
    UpsertDocTest(
        "dollar_prefixed_component_path_stored",
        updates=[{"q": {"_id": 1, "meta.$code": 4}, "u": {"$set": {"flag": True}}, "upsert": True}],
        find_filter={"_id": 1},
        expected_docs=[{"_id": 1, "meta": {"$code": 4}, "flag": True}],
        msg="upsert should store a dollar-prefixed filter path component as a field.",
    ),
    UpsertDocTest(
        "replacement_with_dollar_key_upsert_stores_field",
        updates=[{"q": {"_id": 1}, "u": {"label": "new", "$tag": 1}, "upsert": True}],
        find_filter={"_id": 1},
        expected_docs=[{"_id": 1, "label": "new", "$tag": 1}],
        msg="upsert should insert a replacement with a top-level dollar-prefixed key.",
    ),
]


# Property [Rejected Upsert State]: an upsert the server rejects inserts nothing and leaves
# stored documents unchanged.
REJECTED_STATE_TESTS: list[UpsertDocTest] = [
    UpsertDocTest(
        "all_two_elements_upsert_inserts_nothing",
        updates=[
            {
                "q": {"_id": 1, "qty": {"$all": [7, 8]}},
                "u": {"$set": {"flag": True}},
                "upsert": True,
            }
        ],
        find_filter={},
        expected_docs=[],
        msg="A rejected upsert with a two-element $all should insert nothing.",
    ),
    UpsertDocTest(
        "dotted_id_replacement_upsert_leaves_collection_unchanged",
        setup_docs={"_id": 1, "label": "old"},
        updates=[
            {"q": {"_id.region": "west", "_id.seq": 2}, "u": {"label": "new"}, "upsert": True}
        ],
        find_filter={},
        expected_docs=[{"_id": 1, "label": "old"}],
        msg="A rejected replacement upsert under a dotted _id filter should insert nothing"
        " and leave the stored document unchanged.",
    ),
]


@pytest.mark.parametrize(
    "test", pytest_params(DOC_TESTS + FILTER_EXTRACTION_TESTS + REJECTED_STATE_TESTS)
)
def test_update_upsert_docs(collection, test: UpsertDocTest):
    """Test upsert produces correct document state."""
    result = run_upsert(collection, test)
    assertSuccess(result, test.expected_docs, msg=test.msg)


# Property [Upsert Errors]: upsert rejects a filter that matches one field twice.
ERROR_TESTS: list[UpsertDocTest] = [
    UpsertDocTest(
        "and_equality_and_in_same_field_errors",
        updates=[
            {
                "q": {"_id": 1, "$and": [{"qty": 7}, {"qty": {"$in": [7]}}]},
                "u": {"$set": {"flag": True}},
                "upsert": True,
            }
        ],
        error_code=NOT_EXACT_VALUE_FIELD_ERROR,
        msg="upsert should reject an equality and a one-element $in on one field with error 54.",
    ),
]


@pytest.mark.parametrize("test", pytest_params(ERROR_TESTS))
def test_update_upsert_errors(collection, test: UpsertDocTest):
    """Test rejected upserts return the expected error."""
    if test.setup_docs:
        collection.insert_one(test.setup_docs)
    result = execute_command(collection, {"update": collection.name, "updates": test.updates})
    assertResult(result, error_code=test.error_code, msg=test.msg)


# Property [Upsert Response]: upsert reports correct response metadata including
# n, nModified, and upserted array with index and _id.
def test_update_upsert_response_insert(collection):
    """Test upsert response when inserting new document."""
    result = execute_command(
        collection,
        {
            "update": collection.name,
            "updates": [{"q": {"_id": 99}, "u": {"$set": {"x": 1}}, "upsert": True}],
        },
    )
    assertSuccessPartial(
        result, {"ok": 1.0, "n": 1, "nModified": 0, "upserted": [{"index": 0, "_id": 99}]}
    )


def test_update_upsert_response_update(collection):
    """Test upsert response when matching existing document."""
    collection.insert_one({"_id": 1, "x": 1})
    result = execute_command(
        collection,
        {
            "update": collection.name,
            "updates": [{"q": {"_id": 1}, "u": {"$set": {"x": 99}}, "upsert": True}],
        },
    )
    assertSuccess(result, {"ok": 1.0, "n": 1, "nModified": 1}, raw_res=True)


def test_update_setOnInsert_without_upsert_noop(collection):
    """Test $setOnInsert without upsert:true does nothing on no match."""
    result = execute_command(
        collection,
        {
            "update": collection.name,
            "updates": [{"q": {"_id": 1}, "u": {"$setOnInsert": {"a": 1}}}],
        },
    )
    assertSuccess(result, {"ok": 1.0, "n": 0, "nModified": 0}, raw_res=True)
