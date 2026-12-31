"""
Tests for $bucketAuto with a granularity series and a zero key.
"""

from dataclasses import dataclass
from typing import Any, Callable, Optional

import pytest

from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_case import BaseTestCase


@dataclass(frozen=True)
class BucketautoGranularityZeroKeyCase(BaseTestCase):
    """Test case: setup documents, setup commands, the command under test, an optional read."""

    docs: Optional[list] = None
    steps: tuple = ()
    command: Optional[Callable[[str], Any]] = None
    check: Optional[Callable[[str], Any]] = None
    raw: bool = False
    post: Optional[Callable[[Any], Any]] = None
    props: bool = False


# Property [Zero Key With Granularity]: $bucketAuto handles a zero key with each granularity
# series.
TESTS: list[BucketautoGranularityZeroKeyCase] = [
    BucketautoGranularityZeroKeyCase(
        "zero_double_R5",
        docs=[{"_id": 1, "a": 0.0}],
        command=lambda c: {
            "aggregate": c,
            "pipeline": [{"$bucketAuto": {"groupBy": "$a", "buckets": 1, "granularity": "R5"}}],
            "cursor": {},
        },
        expected=[{"_id": {"min": 0.0, "max": 0.0}, "count": 1}],
        msg="Should bucket a 0.0 key with granularity R5",
    ),
    BucketautoGranularityZeroKeyCase(
        "zero_double_POWERSOF2",
        docs=[{"_id": 1, "a": 0.0}],
        command=lambda c: {
            "aggregate": c,
            "pipeline": [
                {"$bucketAuto": {"groupBy": "$a", "buckets": 1, "granularity": "POWERSOF2"}}
            ],
            "cursor": {},
        },
        expected=[{"_id": {"min": 0.0, "max": 0.0}, "count": 1}],
        msg="Should bucket a 0.0 key with granularity POWERSOF2",
    ),
    BucketautoGranularityZeroKeyCase(
        "zero_double_1_2_5",
        docs=[{"_id": 1, "a": 0.0}],
        command=lambda c: {
            "aggregate": c,
            "pipeline": [{"$bucketAuto": {"groupBy": "$a", "buckets": 1, "granularity": "1-2-5"}}],
            "cursor": {},
        },
        expected=[{"_id": {"min": 0.0, "max": 0.0}, "count": 1}],
        msg="Should bucket a 0.0 key with granularity 1-2-5",
    ),
    BucketautoGranularityZeroKeyCase(
        "zero_double_E6",
        docs=[{"_id": 1, "a": 0.0}],
        command=lambda c: {
            "aggregate": c,
            "pipeline": [{"$bucketAuto": {"groupBy": "$a", "buckets": 1, "granularity": "E6"}}],
            "cursor": {},
        },
        expected=[{"_id": {"min": 0.0, "max": 0.0}, "count": 1}],
        msg="Should bucket a 0.0 key with granularity E6",
    ),
    BucketautoGranularityZeroKeyCase(
        "negative_zero_double_R5",
        docs=[{"_id": 1, "a": -0.0}],
        command=lambda c: {
            "aggregate": c,
            "pipeline": [{"$bucketAuto": {"groupBy": "$a", "buckets": 1, "granularity": "R5"}}],
            "cursor": {},
        },
        expected=[{"_id": {"min": -0.0, "max": -0.0}, "count": 1}],
        msg="Should bucket a -0.0 key with granularity R5",
    ),
]


@pytest.mark.parametrize("test", pytest_params(TESTS))
def test_bucketAuto_granularity_zero_key(collection, test):
    """$bucketAuto handles a zero key with each granularity series."""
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
