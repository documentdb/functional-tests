"""Tests for findAndModify with a $text query: remove and update of the matching document, the old
and new document returned, textScore sort and projection, an unknown $meta keyword in fields,
and the text index after the update rewrites the indexed field."""

import pytest
from pymongo import IndexModel

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult, assertSuccess
from documentdb_tests.framework.error_codes import UNSUPPORTED_META_FIELD_ERROR
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.property_checks import Eq, Gt, IsType

TEXT_INDEX = [IndexModel([("body", "text")])]
DOCS = [
    {"_id": 1, "body": "red"},
    {"_id": 2, "body": "blue"},
    {"_id": 3, "body": "red blue"},
    {"_id": 4, "body": "green"},
]
SCORE_SORT = {"s": {"$meta": "textScore"}}

# Property [findAndModify With A Text Filter]: findAndModify picks the document a $text query
# matches
# (the best-scoring one under a textScore sort) and returns it before or after the change.
FAM_TEXT_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        "remove_text_match",
        indexes=TEXT_INDEX,
        docs=DOCS,
        command={"query": {"$text": {"$search": "green"}}, "remove": True},
        expected={"value": Eq({"_id": 4, "body": "green"}), "ok": Eq(1.0)},
        msg="remove should return the document the $text query matches",
    ),
    CommandTestCase(
        "update_returns_old_document",
        indexes=TEXT_INDEX,
        docs=DOCS,
        command={
            "query": {"$text": {"$search": "green"}},
            "update": [{"$set": {"seen": 1}}],
            "new": False,
        },
        expected={"value": Eq({"_id": 4, "body": "green"}), "ok": Eq(1.0)},
        msg="update with new false should return the matched document before the change",
    ),
    CommandTestCase(
        "update_returns_new_document",
        indexes=TEXT_INDEX,
        docs=DOCS[:3] + [{"_id": 4, "body": "green", "seen": 1}],
        command={
            "query": {"$text": {"$search": "green"}},
            "update": [{"$set": {"seen": {"$add": ["$seen", 1]}}}],
            "new": True,
        },
        expected={"value": Eq({"_id": 4, "body": "green", "seen": 2}), "ok": Eq(1.0)},
        msg="update with new true should return the matched document after the change",
    ),
    CommandTestCase(
        "remove_projects_text_score",
        indexes=TEXT_INDEX,
        docs=DOCS,
        command={
            "query": {"$text": {"$search": "green"}},
            "fields": {"s": {"$meta": "textScore"}},
            "remove": True,
        },
        expected={
            "value._id": Eq(4),
            "value.body": Eq("green"),
            "value.s": [IsType("double"), Gt(0)],
        },
        msg="remove with a textScore projection should return the document with a positive score",
    ),
    CommandTestCase(
        "remove_sorted_by_text_score",
        indexes=TEXT_INDEX,
        docs=DOCS,
        command={"query": {"$text": {"$search": "red blue"}}, "sort": SCORE_SORT, "remove": True},
        expected={"value": Eq({"_id": 3, "body": "red blue"}), "ok": Eq(1.0)},
        msg="remove sorted by textScore should pick the document holding both terms",
    ),
    CommandTestCase(
        "update_sorted_by_text_score_returns_new",
        indexes=TEXT_INDEX,
        docs=DOCS,
        command={
            "query": {"$text": {"$search": "red blue"}},
            "sort": SCORE_SORT,
            "update": {"$set": {"seen": 1}},
            "new": True,
        },
        expected={"value": Eq({"_id": 3, "body": "red blue", "seen": 1}), "ok": Eq(1.0)},
        msg="update sorted by textScore should change the document holding both terms",
    ),
    CommandTestCase(
        "fields_unknown_meta_keyword_rejected",
        indexes=TEXT_INDEX,
        docs=DOCS,
        command={
            "query": {"$text": {"$search": "green"}},
            "update": {"$inc": {"v": 1}},
            "fields": {"s": {"$meta": "others"}},
        },
        error_code=UNSUPPORTED_META_FIELD_ERROR,
        msg="An unknown $meta keyword in fields should fail with 17308",
    ),
]


@pytest.mark.parametrize("test", pytest_params(FAM_TEXT_TESTS))
def test_findAndModify_text_filter(database_client, collection, test):
    """Verify findAndModify chooses and changes the document a $text query matches."""
    collection = test.prepare(database_client, collection)
    ctx = CommandContext.from_collection(collection)
    command = {"findAndModify": collection.name, **test.build_command(ctx)}
    result = execute_command(collection, command)
    assertResult(
        result,
        expected=test.build_expected(ctx),
        error_code=test.error_code,
        msg=test.msg,
        raw_res=True,
    )


def test_findAndModify_text_update_indexed_field_reindexes(collection):
    """Verify a findAndModify that rewrites the indexed field makes the new term searchable."""
    collection.create_index([("body", "text")])
    collection.insert_many(DOCS)
    execute_command(
        collection,
        {
            "findAndModify": collection.name,
            "query": {"$text": {"$search": "red blue"}},
            "sort": SCORE_SORT,
            "update": {"$set": {"body": "purple"}},
            "new": True,
        },
    )
    result = execute_command(
        collection, {"find": collection.name, "filter": {"$text": {"$search": "purple"}}}
    )
    assertSuccess(
        result,
        [{"_id": 3, "body": "purple"}],
        msg="The term written by findAndModify should be found by $text",
    )
