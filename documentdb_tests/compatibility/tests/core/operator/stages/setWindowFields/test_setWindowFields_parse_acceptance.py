"""
Tests for $setWindowFields specifications that parse and run.
"""

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Callable, Optional

import pytest
from bson import Decimal128, Int64

from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_case import BaseTestCase


@dataclass(frozen=True)
class SetwindowfieldsParseAcceptanceCase(BaseTestCase):
    """Test case: setup documents, setup commands, the command under test, an optional read."""

    docs: Optional[list] = None
    steps: tuple = ()
    command: Optional[Callable[[str], Any]] = None
    check: Optional[Callable[[str], Any]] = None
    raw: bool = False
    post: Optional[Callable[[Any], Any]] = None
    props: bool = False


DOCS = [
    {"_id": 1, "g": "x", "a": 1, "d": datetime(2024, 1, 1, 0, 0, 0, 0, tzinfo=timezone.utc)},
    {"_id": 2, "g": "x", "a": 2, "d": datetime(2024, 1, 2, 0, 0, 0, 0, tzinfo=timezone.utc)},
    {"_id": 3, "g": "y", "a": 3, "d": datetime(2024, 1, 3, 0, 0, 0, 0, tzinfo=timezone.utc)},
    {"_id": 4, "g": "y", "a": 4, "d": datetime(2024, 1, 4, 0, 0, 0, 0, tzinfo=timezone.utc)},
    {"_id": 5, "g": "y", "a": 5, "d": datetime(2024, 1, 5, 0, 0, 0, 0, tzinfo=timezone.utc)},
]


# Property [Parse Validation]: $setWindowFields accepts these partition, sort and window forms.
TESTS: list[SetwindowfieldsParseAcceptanceCase] = [
    SetwindowfieldsParseAcceptanceCase(
        "partition_by_current_system_variable_accepted",
        docs=DOCS,
        command=lambda c: {
            "aggregate": c,
            "pipeline": [
                {"$setWindowFields": {"partitionBy": "$$CURRENT", "output": {}}},
                {"$sort": {"_id": 1}},
            ],
            "cursor": {},
        },
        expected=[
            {
                "_id": 1,
                "g": "x",
                "a": 1,
                "d": datetime(2024, 1, 1, 0, 0, 0, 0, tzinfo=timezone.utc),
            },
            {
                "_id": 2,
                "g": "x",
                "a": 2,
                "d": datetime(2024, 1, 2, 0, 0, 0, 0, tzinfo=timezone.utc),
            },
            {
                "_id": 3,
                "g": "y",
                "a": 3,
                "d": datetime(2024, 1, 3, 0, 0, 0, 0, tzinfo=timezone.utc),
            },
            {
                "_id": 4,
                "g": "y",
                "a": 4,
                "d": datetime(2024, 1, 4, 0, 0, 0, 0, tzinfo=timezone.utc),
            },
            {
                "_id": 5,
                "g": "y",
                "a": 5,
                "d": datetime(2024, 1, 5, 0, 0, 0, 0, tzinfo=timezone.utc),
            },
        ],
        msg=("Should accept a system variable as the partition key with an empty " "output"),
    ),
    SetwindowfieldsParseAcceptanceCase(
        "partitioned_sorted_cumulative_documents_window_accepted",
        docs=DOCS,
        command=lambda c: {
            "aggregate": c,
            "pipeline": [
                {
                    "$setWindowFields": {
                        "partitionBy": "$g",
                        "sortBy": {"a": 1},
                        "output": {
                            "s": {"$sum": 1, "window": {"documents": ["unbounded", "current"]}}
                        },
                    }
                },
                {"$sort": {"_id": 1}},
            ],
            "cursor": {},
        },
        expected=[
            {
                "_id": 1,
                "g": "x",
                "a": 1,
                "d": datetime(2024, 1, 1, 0, 0, 0, 0, tzinfo=timezone.utc),
                "s": 1,
            },
            {
                "_id": 2,
                "g": "x",
                "a": 2,
                "d": datetime(2024, 1, 2, 0, 0, 0, 0, tzinfo=timezone.utc),
                "s": 2,
            },
            {
                "_id": 3,
                "g": "y",
                "a": 3,
                "d": datetime(2024, 1, 3, 0, 0, 0, 0, tzinfo=timezone.utc),
                "s": 1,
            },
            {
                "_id": 4,
                "g": "y",
                "a": 4,
                "d": datetime(2024, 1, 4, 0, 0, 0, 0, tzinfo=timezone.utc),
                "s": 2,
            },
            {
                "_id": 5,
                "g": "y",
                "a": 5,
                "d": datetime(2024, 1, 5, 0, 0, 0, 0, tzinfo=timezone.utc),
                "s": 3,
            },
        ],
        msg="Should accept a partitioned, sorted cumulative documents window",
    ),
    SetwindowfieldsParseAcceptanceCase(
        "documents_unbounded_both_accepted",
        docs=DOCS,
        command=lambda c: {
            "aggregate": c,
            "pipeline": [
                {
                    "$setWindowFields": {
                        "sortBy": {"a": 1},
                        "output": {
                            "s": {"$sum": "$a", "window": {"documents": ["unbounded", "unbounded"]}}
                        },
                    }
                },
                {"$sort": {"_id": 1}},
            ],
            "cursor": {},
        },
        expected=[
            {
                "_id": 1,
                "g": "x",
                "a": 1,
                "d": datetime(2024, 1, 1, 0, 0, 0, 0, tzinfo=timezone.utc),
                "s": 15,
            },
            {
                "_id": 2,
                "g": "x",
                "a": 2,
                "d": datetime(2024, 1, 2, 0, 0, 0, 0, tzinfo=timezone.utc),
                "s": 15,
            },
            {
                "_id": 3,
                "g": "y",
                "a": 3,
                "d": datetime(2024, 1, 3, 0, 0, 0, 0, tzinfo=timezone.utc),
                "s": 15,
            },
            {
                "_id": 4,
                "g": "y",
                "a": 4,
                "d": datetime(2024, 1, 4, 0, 0, 0, 0, tzinfo=timezone.utc),
                "s": 15,
            },
            {
                "_id": 5,
                "g": "y",
                "a": 5,
                "d": datetime(2024, 1, 5, 0, 0, 0, 0, tzinfo=timezone.utc),
                "s": 15,
            },
        ],
        msg="Should accept a documents window that is unbounded on both sides",
    ),
    SetwindowfieldsParseAcceptanceCase(
        "documents_negative_lower_unbounded_upper_accepted",
        docs=DOCS,
        command=lambda c: {
            "aggregate": c,
            "pipeline": [
                {
                    "$setWindowFields": {
                        "sortBy": {"a": 1},
                        "output": {"s": {"$sum": "$a", "window": {"documents": [-3, "unbounded"]}}},
                    }
                },
                {"$sort": {"_id": 1}},
            ],
            "cursor": {},
        },
        expected=[
            {
                "_id": 1,
                "g": "x",
                "a": 1,
                "d": datetime(2024, 1, 1, 0, 0, 0, 0, tzinfo=timezone.utc),
                "s": 15,
            },
            {
                "_id": 2,
                "g": "x",
                "a": 2,
                "d": datetime(2024, 1, 2, 0, 0, 0, 0, tzinfo=timezone.utc),
                "s": 15,
            },
            {
                "_id": 3,
                "g": "y",
                "a": 3,
                "d": datetime(2024, 1, 3, 0, 0, 0, 0, tzinfo=timezone.utc),
                "s": 15,
            },
            {
                "_id": 4,
                "g": "y",
                "a": 4,
                "d": datetime(2024, 1, 4, 0, 0, 0, 0, tzinfo=timezone.utc),
                "s": 15,
            },
            {
                "_id": 5,
                "g": "y",
                "a": 5,
                "d": datetime(2024, 1, 5, 0, 0, 0, 0, tzinfo=timezone.utc),
                "s": 14,
            },
        ],
        msg="Should accept a documents window from a negative offset to unbounded",
    ),
    SetwindowfieldsParseAcceptanceCase(
        "documents_unbounded_lower_positive_upper_accepted",
        docs=DOCS,
        command=lambda c: {
            "aggregate": c,
            "pipeline": [
                {
                    "$setWindowFields": {
                        "sortBy": {"a": 1},
                        "output": {"s": {"$sum": "$a", "window": {"documents": ["unbounded", 5]}}},
                    }
                },
                {"$sort": {"_id": 1}},
            ],
            "cursor": {},
        },
        expected=[
            {
                "_id": 1,
                "g": "x",
                "a": 1,
                "d": datetime(2024, 1, 1, 0, 0, 0, 0, tzinfo=timezone.utc),
                "s": 15,
            },
            {
                "_id": 2,
                "g": "x",
                "a": 2,
                "d": datetime(2024, 1, 2, 0, 0, 0, 0, tzinfo=timezone.utc),
                "s": 15,
            },
            {
                "_id": 3,
                "g": "y",
                "a": 3,
                "d": datetime(2024, 1, 3, 0, 0, 0, 0, tzinfo=timezone.utc),
                "s": 15,
            },
            {
                "_id": 4,
                "g": "y",
                "a": 4,
                "d": datetime(2024, 1, 4, 0, 0, 0, 0, tzinfo=timezone.utc),
                "s": 15,
            },
            {
                "_id": 5,
                "g": "y",
                "a": 5,
                "d": datetime(2024, 1, 5, 0, 0, 0, 0, tzinfo=timezone.utc),
                "s": 15,
            },
        ],
        msg="Should accept a documents window from unbounded to a positive offset",
    ),
    SetwindowfieldsParseAcceptanceCase(
        "max_documents_negative_lower_unbounded_upper_accepted",
        docs=DOCS,
        command=lambda c: {
            "aggregate": c,
            "pipeline": [
                {
                    "$setWindowFields": {
                        "sortBy": {"a": 1},
                        "output": {"s": {"$max": "$a", "window": {"documents": [-3, "unbounded"]}}},
                    }
                },
                {"$sort": {"_id": 1}},
            ],
            "cursor": {},
        },
        expected=[
            {
                "_id": 1,
                "g": "x",
                "a": 1,
                "d": datetime(2024, 1, 1, 0, 0, 0, 0, tzinfo=timezone.utc),
                "s": 5,
            },
            {
                "_id": 2,
                "g": "x",
                "a": 2,
                "d": datetime(2024, 1, 2, 0, 0, 0, 0, tzinfo=timezone.utc),
                "s": 5,
            },
            {
                "_id": 3,
                "g": "y",
                "a": 3,
                "d": datetime(2024, 1, 3, 0, 0, 0, 0, tzinfo=timezone.utc),
                "s": 5,
            },
            {
                "_id": 4,
                "g": "y",
                "a": 4,
                "d": datetime(2024, 1, 4, 0, 0, 0, 0, tzinfo=timezone.utc),
                "s": 5,
            },
            {
                "_id": 5,
                "g": "y",
                "a": 5,
                "d": datetime(2024, 1, 5, 0, 0, 0, 0, tzinfo=timezone.utc),
                "s": 5,
            },
        ],
        msg=("Should accept $max over a documents window from a negative offset to " "unbounded"),
    ),
    SetwindowfieldsParseAcceptanceCase(
        "range_decimal128_and_int64_bounds_accepted",
        docs=DOCS,
        command=lambda c: {
            "aggregate": c,
            "pipeline": [
                {
                    "$setWindowFields": {
                        "sortBy": {"a": 1},
                        "output": {
                            "s": {
                                "$sum": "$a",
                                "window": {"range": [Decimal128("-0.75"), Int64(3)]},
                            }
                        },
                    }
                },
                {"$sort": {"_id": 1}},
            ],
            "cursor": {},
        },
        expected=[
            {
                "_id": 1,
                "g": "x",
                "a": 1,
                "d": datetime(2024, 1, 1, 0, 0, 0, 0, tzinfo=timezone.utc),
                "s": 10,
            },
            {
                "_id": 2,
                "g": "x",
                "a": 2,
                "d": datetime(2024, 1, 2, 0, 0, 0, 0, tzinfo=timezone.utc),
                "s": 14,
            },
            {
                "_id": 3,
                "g": "y",
                "a": 3,
                "d": datetime(2024, 1, 3, 0, 0, 0, 0, tzinfo=timezone.utc),
                "s": 12,
            },
            {
                "_id": 4,
                "g": "y",
                "a": 4,
                "d": datetime(2024, 1, 4, 0, 0, 0, 0, tzinfo=timezone.utc),
                "s": 9,
            },
            {
                "_id": 5,
                "g": "y",
                "a": 5,
                "d": datetime(2024, 1, 5, 0, 0, 0, 0, tzinfo=timezone.utc),
                "s": 5,
            },
        ],
        msg="Should accept a range window whose bounds are a Decimal128 and an Int64",
    ),
    SetwindowfieldsParseAcceptanceCase(
        "documents_constant_expression_bounds_accepted",
        docs=DOCS,
        command=lambda c: {
            "aggregate": c,
            "pipeline": [
                {
                    "$setWindowFields": {
                        "sortBy": {"a": 1},
                        "output": {
                            "s": {
                                "$sum": "$a",
                                "window": {"documents": [{"$add": [2, 2]}, {"$add": [2, 2]}]},
                            }
                        },
                    }
                },
                {"$sort": {"_id": 1}},
            ],
            "cursor": {},
        },
        expected=[
            {
                "_id": 1,
                "g": "x",
                "a": 1,
                "d": datetime(2024, 1, 1, 0, 0, 0, 0, tzinfo=timezone.utc),
                "s": 5,
            },
            {
                "_id": 2,
                "g": "x",
                "a": 2,
                "d": datetime(2024, 1, 2, 0, 0, 0, 0, tzinfo=timezone.utc),
                "s": 0,
            },
            {
                "_id": 3,
                "g": "y",
                "a": 3,
                "d": datetime(2024, 1, 3, 0, 0, 0, 0, tzinfo=timezone.utc),
                "s": 0,
            },
            {
                "_id": 4,
                "g": "y",
                "a": 4,
                "d": datetime(2024, 1, 4, 0, 0, 0, 0, tzinfo=timezone.utc),
                "s": 0,
            },
            {
                "_id": 5,
                "g": "y",
                "a": 5,
                "d": datetime(2024, 1, 5, 0, 0, 0, 0, tzinfo=timezone.utc),
                "s": 0,
            },
        ],
        msg="Should accept constant expressions as documents window bounds",
    ),
    SetwindowfieldsParseAcceptanceCase(
        "range_constant_expression_bounds_accepted",
        docs=DOCS,
        command=lambda c: {
            "aggregate": c,
            "pipeline": [
                {
                    "$setWindowFields": {
                        "sortBy": {"a": 1},
                        "output": {
                            "s": {
                                "$sum": "$a",
                                "window": {"range": [{"$add": [2, 2]}, {"$add": [2, 2]}]},
                            }
                        },
                    }
                },
                {"$sort": {"_id": 1}},
            ],
            "cursor": {},
        },
        expected=[
            {
                "_id": 1,
                "g": "x",
                "a": 1,
                "d": datetime(2024, 1, 1, 0, 0, 0, 0, tzinfo=timezone.utc),
                "s": 5,
            },
            {
                "_id": 2,
                "g": "x",
                "a": 2,
                "d": datetime(2024, 1, 2, 0, 0, 0, 0, tzinfo=timezone.utc),
                "s": 0,
            },
            {
                "_id": 3,
                "g": "y",
                "a": 3,
                "d": datetime(2024, 1, 3, 0, 0, 0, 0, tzinfo=timezone.utc),
                "s": 0,
            },
            {
                "_id": 4,
                "g": "y",
                "a": 4,
                "d": datetime(2024, 1, 4, 0, 0, 0, 0, tzinfo=timezone.utc),
                "s": 0,
            },
            {
                "_id": 5,
                "g": "y",
                "a": 5,
                "d": datetime(2024, 1, 5, 0, 0, 0, 0, tzinfo=timezone.utc),
                "s": 0,
            },
        ],
        msg="Should accept constant expressions as range window bounds",
    ),
    SetwindowfieldsParseAcceptanceCase(
        "time_range_constant_expression_bounds_accepted",
        docs=DOCS,
        command=lambda c: {
            "aggregate": c,
            "pipeline": [
                {
                    "$setWindowFields": {
                        "sortBy": {"d": 1},
                        "output": {
                            "s": {
                                "$sum": "$a",
                                "window": {
                                    "range": [{"$add": [2, 2]}, {"$add": [2, 2]}],
                                    "unit": "hour",
                                },
                            }
                        },
                    }
                },
                {"$sort": {"_id": 1}},
            ],
            "cursor": {},
        },
        expected=[
            {
                "_id": 1,
                "g": "x",
                "a": 1,
                "d": datetime(2024, 1, 1, 0, 0, 0, 0, tzinfo=timezone.utc),
                "s": 0,
            },
            {
                "_id": 2,
                "g": "x",
                "a": 2,
                "d": datetime(2024, 1, 2, 0, 0, 0, 0, tzinfo=timezone.utc),
                "s": 0,
            },
            {
                "_id": 3,
                "g": "y",
                "a": 3,
                "d": datetime(2024, 1, 3, 0, 0, 0, 0, tzinfo=timezone.utc),
                "s": 0,
            },
            {
                "_id": 4,
                "g": "y",
                "a": 4,
                "d": datetime(2024, 1, 4, 0, 0, 0, 0, tzinfo=timezone.utc),
                "s": 0,
            },
            {
                "_id": 5,
                "g": "y",
                "a": 5,
                "d": datetime(2024, 1, 5, 0, 0, 0, 0, tzinfo=timezone.utc),
                "s": 0,
            },
        ],
        msg="Should accept constant expressions as range bounds with a time unit",
    ),
    SetwindowfieldsParseAcceptanceCase(
        "sum_cumulative_documents_window_sorted_by_date_accepted",
        docs=DOCS,
        command=lambda c: {
            "aggregate": c,
            "pipeline": [
                {
                    "$setWindowFields": {
                        "sortBy": {"d": 1},
                        "output": {
                            "s": {"$sum": "$a", "window": {"documents": ["unbounded", "current"]}}
                        },
                    }
                },
                {"$sort": {"_id": 1}},
            ],
            "cursor": {},
        },
        expected=[
            {
                "_id": 1,
                "g": "x",
                "a": 1,
                "d": datetime(2024, 1, 1, 0, 0, 0, 0, tzinfo=timezone.utc),
                "s": 1,
            },
            {
                "_id": 2,
                "g": "x",
                "a": 2,
                "d": datetime(2024, 1, 2, 0, 0, 0, 0, tzinfo=timezone.utc),
                "s": 3,
            },
            {
                "_id": 3,
                "g": "y",
                "a": 3,
                "d": datetime(2024, 1, 3, 0, 0, 0, 0, tzinfo=timezone.utc),
                "s": 6,
            },
            {
                "_id": 4,
                "g": "y",
                "a": 4,
                "d": datetime(2024, 1, 4, 0, 0, 0, 0, tzinfo=timezone.utc),
                "s": 10,
            },
            {
                "_id": 5,
                "g": "y",
                "a": 5,
                "d": datetime(2024, 1, 5, 0, 0, 0, 0, tzinfo=timezone.utc),
                "s": 15,
            },
        ],
        msg=("Should accept $sum over a cumulative documents window sorted by a date " "field"),
    ),
    SetwindowfieldsParseAcceptanceCase(
        "avg_cumulative_documents_window_sorted_by_date_accepted",
        docs=DOCS,
        command=lambda c: {
            "aggregate": c,
            "pipeline": [
                {
                    "$setWindowFields": {
                        "sortBy": {"d": 1},
                        "output": {
                            "s": {"$avg": "$a", "window": {"documents": ["unbounded", "current"]}}
                        },
                    }
                },
                {"$sort": {"_id": 1}},
            ],
            "cursor": {},
        },
        expected=[
            {
                "_id": 1,
                "g": "x",
                "a": 1,
                "d": datetime(2024, 1, 1, 0, 0, 0, 0, tzinfo=timezone.utc),
                "s": 1.0,
            },
            {
                "_id": 2,
                "g": "x",
                "a": 2,
                "d": datetime(2024, 1, 2, 0, 0, 0, 0, tzinfo=timezone.utc),
                "s": 1.5,
            },
            {
                "_id": 3,
                "g": "y",
                "a": 3,
                "d": datetime(2024, 1, 3, 0, 0, 0, 0, tzinfo=timezone.utc),
                "s": 2.0,
            },
            {
                "_id": 4,
                "g": "y",
                "a": 4,
                "d": datetime(2024, 1, 4, 0, 0, 0, 0, tzinfo=timezone.utc),
                "s": 2.5,
            },
            {
                "_id": 5,
                "g": "y",
                "a": 5,
                "d": datetime(2024, 1, 5, 0, 0, 0, 0, tzinfo=timezone.utc),
                "s": 3.0,
            },
        ],
        msg=("Should accept $avg over a cumulative documents window sorted by a date " "field"),
    ),
    SetwindowfieldsParseAcceptanceCase(
        "max_cumulative_documents_window_sorted_by_date_accepted",
        docs=DOCS,
        command=lambda c: {
            "aggregate": c,
            "pipeline": [
                {
                    "$setWindowFields": {
                        "sortBy": {"d": 1},
                        "output": {
                            "s": {"$max": "$a", "window": {"documents": ["unbounded", "current"]}}
                        },
                    }
                },
                {"$sort": {"_id": 1}},
            ],
            "cursor": {},
        },
        expected=[
            {
                "_id": 1,
                "g": "x",
                "a": 1,
                "d": datetime(2024, 1, 1, 0, 0, 0, 0, tzinfo=timezone.utc),
                "s": 1,
            },
            {
                "_id": 2,
                "g": "x",
                "a": 2,
                "d": datetime(2024, 1, 2, 0, 0, 0, 0, tzinfo=timezone.utc),
                "s": 2,
            },
            {
                "_id": 3,
                "g": "y",
                "a": 3,
                "d": datetime(2024, 1, 3, 0, 0, 0, 0, tzinfo=timezone.utc),
                "s": 3,
            },
            {
                "_id": 4,
                "g": "y",
                "a": 4,
                "d": datetime(2024, 1, 4, 0, 0, 0, 0, tzinfo=timezone.utc),
                "s": 4,
            },
            {
                "_id": 5,
                "g": "y",
                "a": 5,
                "d": datetime(2024, 1, 5, 0, 0, 0, 0, tzinfo=timezone.utc),
                "s": 5,
            },
        ],
        msg=("Should accept $max over a cumulative documents window sorted by a date " "field"),
    ),
    SetwindowfieldsParseAcceptanceCase(
        "min_cumulative_documents_window_sorted_by_date_accepted",
        docs=DOCS,
        command=lambda c: {
            "aggregate": c,
            "pipeline": [
                {
                    "$setWindowFields": {
                        "sortBy": {"d": 1},
                        "output": {
                            "s": {"$min": "$a", "window": {"documents": ["unbounded", "current"]}}
                        },
                    }
                },
                {"$sort": {"_id": 1}},
            ],
            "cursor": {},
        },
        expected=[
            {
                "_id": 1,
                "g": "x",
                "a": 1,
                "d": datetime(2024, 1, 1, 0, 0, 0, 0, tzinfo=timezone.utc),
                "s": 1,
            },
            {
                "_id": 2,
                "g": "x",
                "a": 2,
                "d": datetime(2024, 1, 2, 0, 0, 0, 0, tzinfo=timezone.utc),
                "s": 1,
            },
            {
                "_id": 3,
                "g": "y",
                "a": 3,
                "d": datetime(2024, 1, 3, 0, 0, 0, 0, tzinfo=timezone.utc),
                "s": 1,
            },
            {
                "_id": 4,
                "g": "y",
                "a": 4,
                "d": datetime(2024, 1, 4, 0, 0, 0, 0, tzinfo=timezone.utc),
                "s": 1,
            },
            {
                "_id": 5,
                "g": "y",
                "a": 5,
                "d": datetime(2024, 1, 5, 0, 0, 0, 0, tzinfo=timezone.utc),
                "s": 1,
            },
        ],
        msg=("Should accept $min over a cumulative documents window sorted by a date " "field"),
    ),
    SetwindowfieldsParseAcceptanceCase(
        "max_over_one_field_object_literal_accepted",
        docs=DOCS,
        command=lambda c: {
            "aggregate": c,
            "pipeline": [
                {
                    "$setWindowFields": {
                        "sortBy": {"a": 1},
                        "output": {
                            "s": {
                                "$max": {"field": 5},
                                "window": {"documents": ["unbounded", "current"]},
                            }
                        },
                    }
                },
                {"$sort": {"_id": 1}},
            ],
            "cursor": {},
        },
        expected=[
            {
                "_id": 1,
                "g": "x",
                "a": 1,
                "d": datetime(2024, 1, 1, 0, 0, 0, 0, tzinfo=timezone.utc),
                "s": {"field": 5},
            },
            {
                "_id": 2,
                "g": "x",
                "a": 2,
                "d": datetime(2024, 1, 2, 0, 0, 0, 0, tzinfo=timezone.utc),
                "s": {"field": 5},
            },
            {
                "_id": 3,
                "g": "y",
                "a": 3,
                "d": datetime(2024, 1, 3, 0, 0, 0, 0, tzinfo=timezone.utc),
                "s": {"field": 5},
            },
            {
                "_id": 4,
                "g": "y",
                "a": 4,
                "d": datetime(2024, 1, 4, 0, 0, 0, 0, tzinfo=timezone.utc),
                "s": {"field": 5},
            },
            {
                "_id": 5,
                "g": "y",
                "a": 5,
                "d": datetime(2024, 1, 5, 0, 0, 0, 0, tzinfo=timezone.utc),
                "s": {"field": 5},
            },
        ],
        msg="Should accept $max over an object literal that holds one field",
    ),
]


@pytest.mark.parametrize("test", pytest_params(TESTS))
def test_setWindowFields_parse_acceptance(collection, test):
    """$setWindowFields accepts these partition, sort and window forms."""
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
