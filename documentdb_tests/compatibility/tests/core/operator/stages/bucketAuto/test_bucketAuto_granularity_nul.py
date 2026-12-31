"""
Tests for $bucketAuto granularity strings that hold a NUL character.
"""

from dataclasses import dataclass
from typing import Any, Callable, Optional

import pytest

from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import (
    BUCKET_AUTO_GRANULARITY_UNKNOWN_ERROR,
)
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_case import BaseTestCase


@dataclass(frozen=True)
class BucketautoGranularityNulCase(BaseTestCase):
    """Test case: setup documents, setup commands, the command under test, an optional read."""

    docs: Optional[list] = None
    steps: tuple = ()
    command: Optional[Callable[[str], Any]] = None
    check: Optional[Callable[[str], Any]] = None
    raw: bool = False
    post: Optional[Callable[[Any], Any]] = None
    props: bool = False


# Property [Granularity String With NUL]: $bucketAuto rejects a granularity that is not exactly
# a series name.
TESTS: list[BucketautoGranularityNulCase] = [
    BucketautoGranularityNulCase(
        "granularity_series_followed_by_nul_rejected",
        docs=[{"_id": 1, "a": 3}],
        command=lambda c: {
            "aggregate": c,
            "pipeline": [{"$bucketAuto": {"groupBy": "$a", "buckets": 1, "granularity": "R5\x00"}}],
            "cursor": {},
        },
        error_code=BUCKET_AUTO_GRANULARITY_UNKNOWN_ERROR,
        msg="Should reject a series name followed by a NUL character",
    ),
    BucketautoGranularityNulCase(
        "granularity_nul_only_rejected",
        docs=[{"_id": 1, "a": 3}],
        command=lambda c: {
            "aggregate": c,
            "pipeline": [{"$bucketAuto": {"groupBy": "$a", "buckets": 1, "granularity": "\x00"}}],
            "cursor": {},
        },
        error_code=BUCKET_AUTO_GRANULARITY_UNKNOWN_ERROR,
        msg="Should reject a granularity made only of a NUL character",
    ),
]


@pytest.mark.parametrize("test", pytest_params(TESTS))
def test_bucketAuto_granularity_nul(collection, test):
    """$bucketAuto rejects a granularity that is not exactly a series name."""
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
