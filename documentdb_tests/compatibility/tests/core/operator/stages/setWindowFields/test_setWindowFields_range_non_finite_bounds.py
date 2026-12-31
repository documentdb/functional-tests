"""
Tests for $setWindowFields range windows with NaN and infinite bounds.
"""

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Callable, Optional

import pytest
from bson import Decimal128

from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import (
    FAILED_TO_PARSE_ERROR,
    WINDOW_LOWER_BOUND_EXCEEDS_UPPER_ERROR,
)
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_case import BaseTestCase


@dataclass(frozen=True)
class SetwindowfieldsRangeNonFiniteBoundsCase(BaseTestCase):
    """Test case: setup documents, setup commands, the command under test, an optional read."""

    docs: Optional[list] = None
    steps: tuple = ()
    command: Optional[Callable[[str], Any]] = None
    check: Optional[Callable[[str], Any]] = None
    raw: bool = False
    post: Optional[Callable[[Any], Any]] = None
    props: bool = False


KD = [
    {"_id": 0, "k": 0, "v": 0, "d": datetime(2024, 1, 1, 0, 0, 0, 0, tzinfo=timezone.utc)},
    {"_id": 1, "k": 1, "v": 1, "d": datetime(2024, 1, 2, 0, 0, 0, 0, tzinfo=timezone.utc)},
    {"_id": 2, "k": 2, "v": 2, "d": datetime(2024, 1, 3, 0, 0, 0, 0, tzinfo=timezone.utc)},
    {"_id": 3, "k": 3, "v": 3, "d": datetime(2024, 1, 4, 0, 0, 0, 0, tzinfo=timezone.utc)},
]


# Property [Non-Finite Range Bounds]: Range windows accept the non-finite bounds that keep lower
# at or below upper.
TESTS: list[SetwindowfieldsRangeNonFiniteBoundsCase] = [
    SetwindowfieldsRangeNonFiniteBoundsCase(
        "range_lower_nan_accepted",
        docs=KD,
        command=lambda c: {
            "aggregate": c,
            "pipeline": [
                {
                    "$setWindowFields": {
                        "sortBy": {"k": 1},
                        "output": {"s": {"$sum": "$v", "window": {"range": [float("nan"), 0]}}},
                    }
                },
                {"$sort": {"_id": 1}},
            ],
            "cursor": {},
        },
        expected=[
            {
                "_id": 0,
                "k": 0,
                "v": 0,
                "d": datetime(2024, 1, 1, 0, 0, 0, 0, tzinfo=timezone.utc),
                "s": 0,
            },
            {
                "_id": 1,
                "k": 1,
                "v": 1,
                "d": datetime(2024, 1, 2, 0, 0, 0, 0, tzinfo=timezone.utc),
                "s": 1,
            },
            {
                "_id": 2,
                "k": 2,
                "v": 2,
                "d": datetime(2024, 1, 3, 0, 0, 0, 0, tzinfo=timezone.utc),
                "s": 3,
            },
            {
                "_id": 3,
                "k": 3,
                "v": 3,
                "d": datetime(2024, 1, 4, 0, 0, 0, 0, tzinfo=timezone.utc),
                "s": 6,
            },
        ],
        msg="Should accept NaN as the lower range bound",
    ),
    SetwindowfieldsRangeNonFiniteBoundsCase(
        "range_lower_negative_infinity_accepted",
        docs=KD,
        command=lambda c: {
            "aggregate": c,
            "pipeline": [
                {
                    "$setWindowFields": {
                        "sortBy": {"k": 1},
                        "output": {"s": {"$sum": "$v", "window": {"range": [float("-inf"), 0]}}},
                    }
                },
                {"$sort": {"_id": 1}},
            ],
            "cursor": {},
        },
        expected=[
            {
                "_id": 0,
                "k": 0,
                "v": 0,
                "d": datetime(2024, 1, 1, 0, 0, 0, 0, tzinfo=timezone.utc),
                "s": 0,
            },
            {
                "_id": 1,
                "k": 1,
                "v": 1,
                "d": datetime(2024, 1, 2, 0, 0, 0, 0, tzinfo=timezone.utc),
                "s": 1,
            },
            {
                "_id": 2,
                "k": 2,
                "v": 2,
                "d": datetime(2024, 1, 3, 0, 0, 0, 0, tzinfo=timezone.utc),
                "s": 3,
            },
            {
                "_id": 3,
                "k": 3,
                "v": 3,
                "d": datetime(2024, 1, 4, 0, 0, 0, 0, tzinfo=timezone.utc),
                "s": 6,
            },
        ],
        msg="Should accept negative infinity as the lower range bound",
    ),
    SetwindowfieldsRangeNonFiniteBoundsCase(
        "range_upper_infinity_accepted",
        docs=KD,
        command=lambda c: {
            "aggregate": c,
            "pipeline": [
                {
                    "$setWindowFields": {
                        "sortBy": {"k": 1},
                        "output": {"s": {"$sum": "$v", "window": {"range": [0, float("inf")]}}},
                    }
                },
                {"$sort": {"_id": 1}},
            ],
            "cursor": {},
        },
        expected=[
            {
                "_id": 0,
                "k": 0,
                "v": 0,
                "d": datetime(2024, 1, 1, 0, 0, 0, 0, tzinfo=timezone.utc),
                "s": 6,
            },
            {
                "_id": 1,
                "k": 1,
                "v": 1,
                "d": datetime(2024, 1, 2, 0, 0, 0, 0, tzinfo=timezone.utc),
                "s": 6,
            },
            {
                "_id": 2,
                "k": 2,
                "v": 2,
                "d": datetime(2024, 1, 3, 0, 0, 0, 0, tzinfo=timezone.utc),
                "s": 5,
            },
            {
                "_id": 3,
                "k": 3,
                "v": 3,
                "d": datetime(2024, 1, 4, 0, 0, 0, 0, tzinfo=timezone.utc),
                "s": 3,
            },
        ],
        msg="Should accept infinity as the upper range bound",
    ),
    SetwindowfieldsRangeNonFiniteBoundsCase(
        "range_lower_decimal128_nan_accepted",
        docs=KD,
        command=lambda c: {
            "aggregate": c,
            "pipeline": [
                {
                    "$setWindowFields": {
                        "sortBy": {"k": 1},
                        "output": {
                            "s": {"$sum": "$v", "window": {"range": [Decimal128("NaN"), 0]}}
                        },
                    }
                },
                {"$sort": {"_id": 1}},
            ],
            "cursor": {},
        },
        expected=[
            {
                "_id": 0,
                "k": 0,
                "v": 0,
                "d": datetime(2024, 1, 1, 0, 0, 0, 0, tzinfo=timezone.utc),
                "s": 0,
            },
            {
                "_id": 1,
                "k": 1,
                "v": 1,
                "d": datetime(2024, 1, 2, 0, 0, 0, 0, tzinfo=timezone.utc),
                "s": 1,
            },
            {
                "_id": 2,
                "k": 2,
                "v": 2,
                "d": datetime(2024, 1, 3, 0, 0, 0, 0, tzinfo=timezone.utc),
                "s": 3,
            },
            {
                "_id": 3,
                "k": 3,
                "v": 3,
                "d": datetime(2024, 1, 4, 0, 0, 0, 0, tzinfo=timezone.utc),
                "s": 6,
            },
        ],
        msg="Should accept Decimal128 NaN as the lower range bound",
    ),
    SetwindowfieldsRangeNonFiniteBoundsCase(
        "range_upper_decimal128_infinity_accepted",
        docs=KD,
        command=lambda c: {
            "aggregate": c,
            "pipeline": [
                {
                    "$setWindowFields": {
                        "sortBy": {"k": 1},
                        "output": {
                            "s": {"$sum": "$v", "window": {"range": [0, Decimal128("Infinity")]}}
                        },
                    }
                },
                {"$sort": {"_id": 1}},
            ],
            "cursor": {},
        },
        expected=[
            {
                "_id": 0,
                "k": 0,
                "v": 0,
                "d": datetime(2024, 1, 1, 0, 0, 0, 0, tzinfo=timezone.utc),
                "s": 6,
            },
            {
                "_id": 1,
                "k": 1,
                "v": 1,
                "d": datetime(2024, 1, 2, 0, 0, 0, 0, tzinfo=timezone.utc),
                "s": 6,
            },
            {
                "_id": 2,
                "k": 2,
                "v": 2,
                "d": datetime(2024, 1, 3, 0, 0, 0, 0, tzinfo=timezone.utc),
                "s": 5,
            },
            {
                "_id": 3,
                "k": 3,
                "v": 3,
                "d": datetime(2024, 1, 4, 0, 0, 0, 0, tzinfo=timezone.utc),
                "s": 3,
            },
        ],
        msg="Should accept Decimal128 infinity as the upper range bound",
    ),
    SetwindowfieldsRangeNonFiniteBoundsCase(
        "range_upper_nan_rejected_as_lower_above_upper",
        docs=KD,
        command=lambda c: {
            "aggregate": c,
            "pipeline": [
                {
                    "$setWindowFields": {
                        "sortBy": {"k": 1},
                        "output": {"s": {"$sum": "$v", "window": {"range": [0, float("nan")]}}},
                    }
                },
                {"$sort": {"_id": 1}},
            ],
            "cursor": {},
        },
        error_code=WINDOW_LOWER_BOUND_EXCEEDS_UPPER_ERROR,
        msg="Should reject a range whose upper bound is NaN",
    ),
    SetwindowfieldsRangeNonFiniteBoundsCase(
        "range_lower_infinity_rejected_as_lower_above_upper",
        docs=KD,
        command=lambda c: {
            "aggregate": c,
            "pipeline": [
                {
                    "$setWindowFields": {
                        "sortBy": {"k": 1},
                        "output": {"s": {"$sum": "$v", "window": {"range": [float("inf"), 0]}}},
                    }
                },
                {"$sort": {"_id": 1}},
            ],
            "cursor": {},
        },
        error_code=WINDOW_LOWER_BOUND_EXCEEDS_UPPER_ERROR,
        msg="Should reject a range whose lower bound is infinity",
    ),
    SetwindowfieldsRangeNonFiniteBoundsCase(
        "range_lower_decimal128_infinity_rejected_as_lower_above_upper",
        docs=KD,
        command=lambda c: {
            "aggregate": c,
            "pipeline": [
                {
                    "$setWindowFields": {
                        "sortBy": {"k": 1},
                        "output": {
                            "s": {"$sum": "$v", "window": {"range": [Decimal128("Infinity"), 0]}}
                        },
                    }
                },
                {"$sort": {"_id": 1}},
            ],
            "cursor": {},
        },
        error_code=WINDOW_LOWER_BOUND_EXCEEDS_UPPER_ERROR,
        msg="Should reject a range whose lower bound is Decimal128 infinity",
    ),
    SetwindowfieldsRangeNonFiniteBoundsCase(
        "time_range_nan_bound_rejected",
        docs=KD,
        command=lambda c: {
            "aggregate": c,
            "pipeline": [
                {
                    "$setWindowFields": {
                        "sortBy": {"d": 1},
                        "output": {
                            "s": {
                                "$sum": "$v",
                                "window": {"range": [float("nan"), 0], "unit": "day"},
                            }
                        },
                    }
                },
                {"$sort": {"_id": 1}},
            ],
            "cursor": {},
        },
        error_code=FAILED_TO_PARSE_ERROR,
        msg="Should reject a NaN bound when the range has a time unit",
    ),
    SetwindowfieldsRangeNonFiniteBoundsCase(
        "time_range_infinity_bound_rejected",
        docs=KD,
        command=lambda c: {
            "aggregate": c,
            "pipeline": [
                {
                    "$setWindowFields": {
                        "sortBy": {"d": 1},
                        "output": {
                            "s": {
                                "$sum": "$v",
                                "window": {"range": [0, float("inf")], "unit": "day"},
                            }
                        },
                    }
                },
                {"$sort": {"_id": 1}},
            ],
            "cursor": {},
        },
        error_code=FAILED_TO_PARSE_ERROR,
        msg="Should reject an infinite bound when the range has a time unit",
    ),
]


@pytest.mark.parametrize("test", pytest_params(TESTS))
def test_setWindowFields_range_non_finite_bounds(collection, test):
    """Range windows accept the non-finite bounds that keep lower at or below upper."""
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
