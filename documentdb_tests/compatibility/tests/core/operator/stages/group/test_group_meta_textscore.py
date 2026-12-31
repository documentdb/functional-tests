"""
Tests for $group over the text score metadata.
"""

from dataclasses import dataclass
from typing import Any, Callable, Optional

import pytest

from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_case import BaseTestCase


@dataclass(frozen=True)
class GroupMetaTextscoreCase(BaseTestCase):
    """Test case: setup documents, setup commands, the command under test, an optional read."""

    docs: Optional[list] = None
    steps: tuple = ()
    command: Optional[Callable[[str], Any]] = None
    check: Optional[Callable[[str], Any]] = None
    raw: bool = False
    post: Optional[Callable[[Any], Any]] = None
    props: bool = False


# Property [Meta Text Score]: $group accepts the text score as a key and in accumulators.
TESTS: list[GroupMetaTextscoreCase] = [
    GroupMetaTextscoreCase(
        "id_meta_textscore_equal_scores_form_one_group",
        docs=[{"_id": 1, "t": "apple pie"}, {"_id": 2, "t": "apple pie"}],
        steps=(
            lambda c: {"createIndexes": c, "indexes": [{"key": {"t": "text"}, "name": "t_text"}]},
        ),
        command=lambda c: {
            "aggregate": c,
            "pipeline": [
                {"$match": {"$text": {"$search": "apple"}}},
                {"$group": {"_id": {"$meta": "textScore"}, "n": {"$sum": 1}}},
                {"$project": {"_id": 0, "n": 1, "positive": {"$gt": ["$_id", 0]}}},
            ],
            "cursor": {},
        },
        expected=[{"n": 2, "positive": True}],
        msg=(
            "Should place two documents with equal text scores in one group with a " "positive key"
        ),
    ),
    GroupMetaTextscoreCase(
        "accumulators_meta_textscore_order_scores",
        docs=[
            {"_id": 1, "t": "apple pie pie"},
            {"_id": 2, "t": "apple apple pie"},
            {"_id": 3, "t": "apple apple apple"},
        ],
        steps=(
            lambda c: {"createIndexes": c, "indexes": [{"key": {"t": "text"}, "name": "t_text"}]},
        ),
        command=lambda c: {
            "aggregate": c,
            "pipeline": [
                {"$match": {"$text": {"$search": "apple"}}},
                {"$sort": {"_id": 1}},
                {
                    "$group": {
                        "_id": None,
                        "hi": {"$max": {"$meta": "textScore"}},
                        "lo": {"$min": {"$meta": "textScore"}},
                        "first": {"$first": {"$meta": "textScore"}},
                    }
                },
                {
                    "$project": {
                        "_id": 0,
                        "spread": {"$gt": ["$hi", "$lo"]},
                        "first_is_lowest": {"$eq": ["$first", "$lo"]},
                        "lowest_positive": {"$gt": ["$lo", 0]},
                    }
                },
            ],
            "cursor": {},
        },
        expected=[{"spread": True, "first_is_lowest": True, "lowest_positive": True}],
        msg=(
            "Should give a higher $max than $min over documents with different term "
            "counts, and the lowest score as $first when sorted by _id"
        ),
    ),
]


@pytest.mark.parametrize("test", pytest_params(TESTS))
def test_group_meta_textscore(collection, test):
    """$group accepts the text score as a key and in accumulators."""
    if test.docs:
        collection.insert_many(test.docs)
    for step in test.steps:
        execute_command(collection, step(collection.name))
    result = execute_command(collection, test.command(collection.name))
    if test.check and test.error_code is None:
        result = execute_command(collection, test.check(collection.name))
    assertResult(
        result,
        expected=test.expected,
        error_code=test.error_code,
        msg=test.msg,
        raw_res=test.raw,
        properties=test.props,
        transform=test.post,
    )
