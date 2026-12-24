"""
Tests for the argument and the keys next to $linearFill.

The argument is one expression: a field path, a constant, an operator expression, $meta.
Keys next to the operator give error 9 at parse time: a window (also null or empty), a second
operator and any other key. The errors of the expression are its own: $meta "textScore"
without $text gives error 40218.
"""

from dataclasses import dataclass, field
from typing import Any

import pytest

from documentdb_tests.compatibility.tests.core.operator.window.linearFill.utils.linear_fill import (
    KEEP_RESULT,
    aggregate_command,
    linear_fill_pipeline,
    numbered,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import (
    FAILED_TO_PARSE_ERROR,
    QUERY_METADATA_NOT_AVAILABLE_ERROR,
)
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_case import BaseTestCase


def run_linear_fill(collection, docs: list[dict[str, Any]], **kwargs: Any) -> Any:
    """Insert the documents and run $linearFill over them (kwargs: see linear_fill_pipeline)."""
    collection.insert_many(docs)
    pipeline = linear_fill_pipeline(**kwargs)
    return execute_command(collection, aggregate_command(collection, pipeline))


def run_pipeline(collection, docs: list[dict[str, Any]], pipeline: list[dict[str, Any]]) -> Any:
    """Insert the documents (if any) and run the pipeline."""
    if docs:
        collection.insert_many(docs)
    return execute_command(collection, aggregate_command(collection, pipeline))


@dataclass(frozen=True)
class KeyTest(BaseTestCase):
    """Keys put next to the operator, in the order they are written after it."""

    keys: dict = field(default_factory=dict)


NEXT_KEY_TESTS: list[KeyTest] = [
    KeyTest(
        "window_documents",
        keys={"window": {"documents": ["unbounded", "current"]}},
        error_code=FAILED_TO_PARSE_ERROR,
        msg="a window with documents bounds is rejected",
    ),
    KeyTest(
        "window_range",
        keys={"window": {"range": ["unbounded", "unbounded"]}},
        error_code=FAILED_TO_PARSE_ERROR,
        msg="a window with range bounds is rejected",
    ),
    KeyTest(
        "window_null",
        keys={"window": None},
        error_code=FAILED_TO_PARSE_ERROR,
        msg="a null window is rejected",
    ),
    KeyTest(
        "window_empty",
        keys={"window": {}},
        error_code=FAILED_TO_PARSE_ERROR,
        msg="an empty window is rejected",
    ),
    KeyTest(
        "second_operator",
        keys={"$sum": "$v"},
        error_code=FAILED_TO_PARSE_ERROR,
        msg="a second operator in one output field is rejected",
    ),
    KeyTest(
        "second_window_operator",
        keys={"$locf": "$v"},
        error_code=FAILED_TO_PARSE_ERROR,
        msg="another window operator next to it is rejected",
    ),
    KeyTest(
        "unknown_key",
        keys={"foo": 1},
        error_code=FAILED_TO_PARSE_ERROR,
        msg="an unknown key is rejected",
    ),
    KeyTest(
        "internal_sort_key",
        keys={"$__sort_by": "t"},
        error_code=FAILED_TO_PARSE_ERROR,
        msg="a key that no user may write is an unknown key",
    ),
]


@pytest.mark.parametrize("test", pytest_params(NEXT_KEY_TESTS))
def test_linearFill_keys_next_to_operator(collection, test):
    """Test a key next to $linearFill gives error 9."""
    result = run_linear_fill(collection, numbered(1, None, 3), operator_extra=test.keys)
    assertResult(result, error_code=test.error_code, msg=test.msg)


def test_linearFill_internal_key_before_operator(collection):
    """Test a user key that names the engine's own sort key, written first, is rejected."""
    stage = {
        "$setWindowFields": {
            "sortBy": {"t": 1},
            "output": {"result": {"$__sort_by": "t", "$linearFill": "$v"}},
        }
    }
    result = run_pipeline(collection, numbered(1, None, 3), [stage] + KEEP_RESULT)
    assertResult(
        result, error_code=FAILED_TO_PARSE_ERROR, msg="a key before the operator is rejected"
    )


def test_linearFill_meta_without_text(collection):
    """Test $meta "textScore" as the argument fails without $text, as in any expression."""
    result = run_linear_fill(collection, numbered(1, None, 3), expression={"$meta": "textScore"})
    assertResult(
        result,
        error_code=QUERY_METADATA_NOT_AVAILABLE_ERROR,
        msg="the text score is not available without $text",
    )


def test_linearFill_meta_argument_after_text(collection):
    """Test $meta "textScore" as the argument fills between the scores of the documents."""
    collection.create_index([("s", "text")])
    collection.insert_many(
        [
            {"_id": 1, "t": 1, "s": "cat dog"},
            {"_id": 2, "t": 2, "s": "cat"},
            {"_id": 3, "t": 3, "s": "cat cat cat"},
            {"_id": 4, "t": 4, "s": "dog"},
        ]
    )
    # Keep the score of each document in a field, and null the input of the second document.
    # Its filled value is the line from the score at t=1 to the score at t=3, at t=2.
    pipeline: list[dict[str, Any]] = [
        {"$match": {"$text": {"$search": "cat dog"}}},
        {"$addFields": {"score": {"$meta": "textScore"}}},
        {
            "$setWindowFields": {
                "sortBy": {"t": 1},
                "output": {
                    "filled": {
                        "$linearFill": {"$cond": [{"$eq": ["$t", 2]}, None, {"$meta": "textScore"}]}
                    }
                },
            }
        },
        {"$sort": {"t": 1}},
        {"$group": {"_id": None, "score": {"$push": "$score"}, "filled": {"$push": "$filled"}}},
        {
            "$project": {
                "_id": 0,
                "point_kept": {
                    "$eq": [{"$arrayElemAt": ["$filled", 0]}, {"$arrayElemAt": ["$score", 0]}]
                },
                "midpoint": {
                    "$lt": [
                        {
                            "$abs": {
                                "$subtract": [
                                    {"$arrayElemAt": ["$filled", 1]},
                                    {
                                        "$divide": [
                                            {
                                                "$add": [
                                                    {"$arrayElemAt": ["$score", 0]},
                                                    {"$arrayElemAt": ["$score", 2]},
                                                ]
                                            },
                                            2,
                                        ]
                                    },
                                ]
                            }
                        },
                        1e-9,
                    ]
                },
            }
        },
    ]
    result = run_pipeline(collection, [], pipeline)
    assertResult(
        result,
        expected=[{"point_kept": True, "midpoint": True}],
        msg="a null input between two scores is on the line between them",
    )
