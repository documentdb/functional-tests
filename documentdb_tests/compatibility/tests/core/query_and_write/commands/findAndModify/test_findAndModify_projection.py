"""
Tests for findAndModify fields projection behavior, text score projection included.
"""

import pytest

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
    IndexModel,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.property_checks import Eq, Gt, IsType

UPDATE_PROJECTION_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        "new-true-returns-post-image-projection",
        docs=[{"_id": 1, "x": 10, "y": 20}],
        command={
            "query": {"_id": 1},
            "update": {"$set": {"x": 99}},
            "fields": {"x": 1},
            "new": True,
        },
        expected={"value": Eq({"_id": 1, "x": 99})},
        msg="fields projection with new:true returns projection of post-modification doc",
    ),
    CommandTestCase(
        "new-false-returns-pre-image-projection",
        docs=[{"_id": 1, "x": 10, "y": 20}],
        command={
            "query": {"_id": 1},
            "update": {"$set": {"x": 99}},
            "fields": {"x": 1},
            "new": False,
        },
        expected={"value": Eq({"_id": 1, "x": 10})},
        msg="fields projection with new:false returns projection of pre-modification doc",
    ),
    CommandTestCase(
        "exclude-id-from-projection",
        docs=[{"_id": 1, "x": 10, "y": 20}],
        command={
            "query": {"_id": 1},
            "update": {"$set": {"x": 99}},
            "fields": {"_id": 0, "x": 1},
        },
        expected={"value": Eq({"x": 10})},
        msg="fields projection with _id:0 omits _id from returned value",
    ),
]

REMOVE_PROJECTION_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        "remove-inclusion-projection",
        docs=[{"_id": 1, "x": 10, "y": 20, "z": 30}],
        command={
            "query": {"_id": 1},
            "remove": True,
            "fields": {"x": 1},
        },
        expected={"value": Eq({"_id": 1, "x": 10})},
        msg="remove with inclusion projection returns _id plus included field",
    ),
    CommandTestCase(
        "remove-exclusion-projection",
        docs=[{"_id": 1, "x": 10, "y": 20}],
        command={
            "query": {"_id": 1},
            "remove": True,
            "fields": {"y": 0},
        },
        expected={"value": Eq({"_id": 1, "x": 10})},
        msg="remove with exclusion projection returns document without excluded field",
    ),
    CommandTestCase(
        "remove-exclude-id-and-field",
        docs=[{"_id": 1, "x": 10, "y": 20}],
        command={
            "query": {"_id": 1},
            "remove": True,
            "fields": {"_id": 0, "x": 0},
        },
        expected={"value": Eq({"y": 20})},
        msg="remove with exclusion of both _id and a field",
    ),
    CommandTestCase(
        "remove-combined-query-sort-projection",
        docs=[
            {"_id": 1, "x": 5, "y": "a"},
            {"_id": 2, "x": 15, "y": "b"},
            {"_id": 3, "x": 25, "y": "c"},
        ],
        command={
            "query": {"x": {"$gt": 10}},
            "remove": True,
            "sort": {"x": -1},
            "fields": {"y": 0},
        },
        expected={"value": Eq({"_id": 3, "x": 25})},
        msg="remove combining range query, exclusion projection, and descending sort",
    ),
]

UPSERT_PROJECTION_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        "projection-on-upsert-new-true",
        docs=[],
        command={
            "query": {"_id": 1},
            "update": {"$set": {"x": 10, "y": 20}},
            "upsert": True,
            "new": True,
            "fields": {"x": 1},
        },
        expected={"value": Eq({"_id": 1, "x": 10})},
        msg="projection on upserted document returns only projected fields",
    ),
]

COMPUTED_PROJECTION_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        "computed-expression-new-true",
        docs=[{"_id": 1, "x": 5}],
        command={
            "query": {"_id": 1},
            "update": {"$set": {"x": 10}},
            "fields": {"doubled": {"$multiply": ["$x", 2]}, "_id": 0},
            "new": True,
        },
        expected={"value": Eq({"doubled": 20})},
        msg="computed expression in fields evaluates against post-image when new:true",
    ),
    CommandTestCase(
        "computed-expression-new-false",
        docs=[{"_id": 1, "x": 5}],
        command={
            "query": {"_id": 1},
            "update": {"$set": {"x": 10}},
            "fields": {"doubled": {"$multiply": ["$x", 2]}, "_id": 0},
            "new": False,
        },
        expected={"value": Eq({"doubled": 10})},
        msg="computed expression in fields evaluates against pre-image when new:false",
    ),
]

TEXT_DOCS = [
    {"_id": 1, "body": "lake", "n": 0},
    {"_id": 2, "body": "lake hill lake", "n": 0},
    {"_id": 3, "body": "river", "n": 0},
]
TEXT_INDEX = [IndexModel([("body", "text")])]
SCORE = {"sc": {"$meta": "textScore"}}

# Property [Text Score Projection]: with a $text query, a textScore projection adds a positive
# double score to the returned pre-image or post-image, and a textScore sort picks the
# document that holds the search term more often.
TEXT_SCORE_PROJECTION_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        "text_score_update_returns_old",
        docs=TEXT_DOCS,
        indexes=TEXT_INDEX,
        command={
            "query": {"$text": {"$search": "hill"}},
            "update": {"$inc": {"n": 1}},
            "fields": SCORE,
            "new": False,
        },
        expected={
            "value._id": Eq(2),
            "value.body": Eq("lake hill lake"),
            "value.n": Eq(0),
            "value.sc": [IsType("double"), Gt(0)],
        },
        msg="update with new false should return the pre-image with a positive text score",
    ),
    CommandTestCase(
        "text_score_update_returns_new",
        docs=TEXT_DOCS,
        indexes=TEXT_INDEX,
        command={
            "query": {"$text": {"$search": "hill"}},
            "update": {"$inc": {"n": 1}},
            "fields": SCORE,
            "new": True,
        },
        expected={
            "value._id": Eq(2),
            "value.body": Eq("lake hill lake"),
            "value.n": Eq(1),
            "value.sc": [IsType("double"), Gt(0)],
        },
        msg="update with new true should return the post-image with a positive text score",
    ),
    CommandTestCase(
        "text_score_remove_sorted_by_score",
        docs=TEXT_DOCS,
        indexes=TEXT_INDEX,
        command={
            "query": {"$text": {"$search": "lake"}},
            "sort": SCORE,
            "fields": SCORE,
            "remove": True,
        },
        expected={
            "value._id": Eq(2),
            "value.body": Eq("lake hill lake"),
            "value.n": Eq(0),
            "value.sc": [IsType("double"), Gt(0)],
        },
        msg="remove sorted by text score should return the more relevant document with its score",
    ),
    CommandTestCase(
        "text_score_update_sorted_returns_old",
        docs=TEXT_DOCS,
        indexes=TEXT_INDEX,
        command={
            "query": {"$text": {"$search": "lake"}},
            "sort": SCORE,
            "update": {"$inc": {"n": 1}},
            "fields": SCORE,
            "new": False,
        },
        expected={
            "value._id": Eq(2),
            "value.body": Eq("lake hill lake"),
            "value.n": Eq(0),
            "value.sc": [IsType("double"), Gt(0)],
        },
        msg="update sorted by text score with new false should return the more relevant pre-image",
    ),
    CommandTestCase(
        "text_score_update_sorted_returns_new",
        docs=TEXT_DOCS,
        indexes=TEXT_INDEX,
        command={
            "query": {"$text": {"$search": "lake"}},
            "sort": SCORE,
            "update": {"$inc": {"n": 1}},
            "fields": SCORE,
            "new": True,
        },
        expected={
            "value._id": Eq(2),
            "value.body": Eq("lake hill lake"),
            "value.n": Eq(1),
            "value.sc": [IsType("double"), Gt(0)],
        },
        msg="update sorted by text score with new true should return the more relevant post-image",
    ),
]

ALL_TESTS: list[CommandTestCase] = (
    UPDATE_PROJECTION_TESTS
    + REMOVE_PROJECTION_TESTS
    + UPSERT_PROJECTION_TESTS
    + COMPUTED_PROJECTION_TESTS
    + TEXT_SCORE_PROJECTION_TESTS
)


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_findAndModify_projection(database_client, collection, test):
    """Test findAndModify fields projection behavior."""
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
