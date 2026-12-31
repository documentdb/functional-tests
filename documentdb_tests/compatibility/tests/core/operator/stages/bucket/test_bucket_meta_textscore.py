"""
Tests for $bucket over the text score metadata.
"""

from dataclasses import dataclass
from typing import Any, Callable, Optional

import pytest

from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_case import BaseTestCase


@dataclass(frozen=True)
class BucketMetaTextscoreCase(BaseTestCase):
    """Test case: setup documents, setup commands, the command under test, an optional read."""

    docs: Optional[list] = None
    steps: tuple = ()
    command: Optional[Callable[[str], Any]] = None
    check: Optional[Callable[[str], Any]] = None
    raw: bool = False
    post: Optional[Callable[[Any], Any]] = None
    props: bool = False


# Property [Meta Text Score]: $bucket accepts the text score as groupBy and in output
# expressions.
TESTS: list[BucketMetaTextscoreCase] = [
    BucketMetaTextscoreCase(
        "groupby_meta_textscore_lands_in_wide_bucket",
        docs=[{"_id": 1, "t": "apple pie"}, {"_id": 2, "t": "apple pie"}],
        steps=(
            lambda c: {"createIndexes": c, "indexes": [{"key": {"t": "text"}, "name": "t_text"}]},
        ),
        command=lambda c: {
            "aggregate": c,
            "pipeline": [
                {"$match": {"$text": {"$search": "apple"}}},
                {"$bucket": {"groupBy": {"$meta": "textScore"}, "boundaries": [0, 1000000]}},
            ],
            "cursor": {},
        },
        expected=[{"_id": 0, "count": 2}],
        msg=("Should place both matched documents in the bucket that holds any " "positive score"),
    ),
    BucketMetaTextscoreCase(
        "output_sum_meta_textscore_positive",
        docs=[{"_id": 1, "t": "apple pie"}, {"_id": 2, "t": "apple pie"}],
        steps=(
            lambda c: {"createIndexes": c, "indexes": [{"key": {"t": "text"}, "name": "t_text"}]},
        ),
        command=lambda c: {
            "aggregate": c,
            "pipeline": [
                {"$match": {"$text": {"$search": "apple"}}},
                {
                    "$bucket": {
                        "groupBy": {"$literal": 1},
                        "boundaries": [0, 10],
                        "output": {"n": {"$sum": 1}, "total": {"$sum": {"$meta": "textScore"}}},
                    }
                },
                {"$project": {"_id": 0, "n": 1, "positive": {"$gt": ["$total", 0]}}},
            ],
            "cursor": {},
        },
        expected=[{"n": 2, "positive": True}],
        msg="Should count both documents and sum a positive text score in the output",
    ),
]


@pytest.mark.parametrize("test", pytest_params(TESTS))
def test_bucket_meta_textscore(collection, test):
    """$bucket accepts the text score as groupBy and in output expressions."""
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
