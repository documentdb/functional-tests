"""Tests for $setWindowFields range and time-range windows with both bounds unbounded.

Covers the whole-partition result and the per-document sortBy type check that still applies when
neither bound needs an offset.
"""

from __future__ import annotations

from datetime import datetime, timezone

import pytest

from documentdb_tests.compatibility.tests.core.operator.stages.utils.stage_test_case import (
    StageTestCase,
    populate_collection,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import (
    RANGE_DATE_SORTBY_NEEDS_UNIT_ERROR,
    RANGE_SORTBY_NOT_NUMERIC_ERROR,
    TIME_RANGE_SORTBY_NOT_DATE_ERROR,
)
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_constants import FLOAT_INFINITY

# Property [Unbounded Both Range]: range ["unbounded", "unbounded"] gives every document the
# whole-partition result for any numeric sortBy value.
RANGE_UNBOUNDED_FRAME_TESTS_0: list[StageTestCase] = [
    StageTestCase(
        "range_unbounded_numeric_sum",
        docs=[{"_id": 1, "k": 1, "x": 1}, {"_id": 2, "k": 3, "x": 2}, {"_id": 3, "k": 2, "x": 4}],
        pipeline=[
            {
                "$setWindowFields": {
                    "sortBy": {"k": 1},
                    "output": {
                        "s": {"$sum": "$x", "window": {"range": ["unbounded", "unbounded"]}}
                    },
                }
            },
            {"$sort": {"_id": 1}},
        ],
        expected=[
            {"_id": 1, "k": 1, "x": 1, "s": 7},
            {"_id": 2, "k": 3, "x": 2, "s": 7},
            {"_id": 3, "k": 2, "x": 4, "s": 7},
        ],
        msg="Should give every document the whole-partition sum",
    ),
    StageTestCase(
        "range_unbounded_partitioned",
        docs=[
            {"_id": 1, "g": "a", "k": 1, "x": 1},
            {"_id": 2, "g": "b", "k": 2, "x": 2},
            {"_id": 3, "g": "b", "k": 3, "x": 4},
        ],
        pipeline=[
            {
                "$setWindowFields": {
                    "partitionBy": "$g",
                    "sortBy": {"k": 1},
                    "output": {
                        "s": {"$sum": "$x", "window": {"range": ["unbounded", "unbounded"]}}
                    },
                }
            },
            {"$sort": {"_id": 1}},
        ],
        expected=[
            {"_id": 1, "g": "a", "k": 1, "x": 1, "s": 1},
            {"_id": 2, "g": "b", "k": 2, "x": 2, "s": 6},
            {"_id": 3, "g": "b", "k": 3, "x": 4, "s": 6},
        ],
        msg="Should give each partition its own whole-partition sum",
    ),
    StageTestCase(
        "range_unbounded_fractional_sortby",
        docs=[{"_id": 1, "k": 1, "x": 1}, {"_id": 2, "k": 2.5, "x": 2}],
        pipeline=[
            {
                "$setWindowFields": {
                    "sortBy": {"k": 1},
                    "output": {
                        "s": {"$sum": "$x", "window": {"range": ["unbounded", "unbounded"]}}
                    },
                }
            },
            {"$sort": {"_id": 1}},
        ],
        expected=[{"_id": 1, "k": 1, "x": 1, "s": 3}, {"_id": 2, "k": 2.5, "x": 2, "s": 3}],
        msg="Should accept a fractional double sortBy value",
    ),
    StageTestCase(
        "range_unbounded_infinity_sortby",
        docs=[{"_id": 1, "k": 1, "x": 1}, {"_id": 2, "k": FLOAT_INFINITY, "x": 2}],
        pipeline=[
            {
                "$setWindowFields": {
                    "sortBy": {"k": 1},
                    "output": {
                        "s": {"$sum": "$x", "window": {"range": ["unbounded", "unbounded"]}}
                    },
                }
            },
            {"$sort": {"_id": 1}},
        ],
        expected=[
            {"_id": 1, "k": 1, "x": 1, "s": 3},
            {"_id": 2, "k": FLOAT_INFINITY, "x": 2, "s": 3},
        ],
        msg="Should accept an infinite sortBy value",
    ),
    StageTestCase(
        "range_unbounded_empty_collection",
        docs=[],
        pipeline=[
            {
                "$setWindowFields": {
                    "sortBy": {"k": 1},
                    "output": {
                        "s": {"$sum": "$x", "window": {"range": ["unbounded", "unbounded"]}}
                    },
                }
            },
            {"$sort": {"_id": 1}},
        ],
        expected=[],
        msg="Should return no documents for an empty collection",
    ),
]

# Property [Unbounded Both Range Errors]: range ["unbounded", "unbounded"] without unit still
# rejects a sortBy value that is not a number.
RANGE_UNBOUNDED_FRAME_TESTS_1: list[StageTestCase] = [
    StageTestCase(
        "range_unbounded_string_sortby_rejected",
        docs=[{"_id": 1, "k": 1, "x": 1}, {"_id": 2, "k": "s", "x": 2}],
        pipeline=[
            {
                "$setWindowFields": {
                    "sortBy": {"k": 1},
                    "output": {
                        "s": {"$sum": "$x", "window": {"range": ["unbounded", "unbounded"]}}
                    },
                }
            },
            {"$sort": {"_id": 1}},
        ],
        error_code=RANGE_SORTBY_NOT_NUMERIC_ERROR,
        msg="Should reject a string sortBy value with error 5429414",
    ),
    StageTestCase(
        "range_unbounded_null_sortby_rejected",
        docs=[{"_id": 1, "k": 1, "x": 1}, {"_id": 2, "k": None, "x": 2}],
        pipeline=[
            {
                "$setWindowFields": {
                    "sortBy": {"k": 1},
                    "output": {
                        "s": {"$sum": "$x", "window": {"range": ["unbounded", "unbounded"]}}
                    },
                }
            },
            {"$sort": {"_id": 1}},
        ],
        error_code=RANGE_SORTBY_NOT_NUMERIC_ERROR,
        msg="Should reject a null sortBy value with error 5429414",
    ),
    StageTestCase(
        "range_unbounded_missing_sortby_rejected",
        docs=[{"_id": 1, "k": 1, "x": 1}, {"_id": 2, "x": 2}],
        pipeline=[
            {
                "$setWindowFields": {
                    "sortBy": {"k": 1},
                    "output": {
                        "s": {"$sum": "$x", "window": {"range": ["unbounded", "unbounded"]}}
                    },
                }
            },
            {"$sort": {"_id": 1}},
        ],
        error_code=RANGE_SORTBY_NOT_NUMERIC_ERROR,
        msg="Should reject a missing sortBy value with error 5429414",
    ),
    StageTestCase(
        "range_unbounded_date_sortby_no_unit_rejected",
        docs=[
            {"_id": 1, "k": 1, "x": 1},
            {"_id": 2, "k": datetime(2020, 1, 1, tzinfo=timezone.utc), "x": 2},
        ],
        pipeline=[
            {
                "$setWindowFields": {
                    "sortBy": {"k": 1},
                    "output": {
                        "s": {"$sum": "$x", "window": {"range": ["unbounded", "unbounded"]}}
                    },
                }
            },
            {"$sort": {"_id": 1}},
        ],
        error_code=RANGE_DATE_SORTBY_NEEDS_UNIT_ERROR,
        msg="Should reject a date sortBy value without unit with error 5429413",
    ),
]

# Property [Unbounded Both Time Range]: range ["unbounded", "unbounded"] with unit gives every
# document the whole-partition result for date sortBy values.
RANGE_UNBOUNDED_FRAME_TESTS_2: list[StageTestCase] = [
    StageTestCase(
        "time_range_unbounded_date_sum",
        docs=[
            {"_id": 1, "t": datetime(2020, 1, 1, tzinfo=timezone.utc), "x": 1},
            {"_id": 2, "t": datetime(2020, 1, 2, tzinfo=timezone.utc), "x": 2},
            {"_id": 3, "t": datetime(2020, 1, 5, tzinfo=timezone.utc), "x": 4},
        ],
        pipeline=[
            {
                "$setWindowFields": {
                    "sortBy": {"t": 1},
                    "output": {
                        "s": {
                            "$sum": "$x",
                            "window": {"range": ["unbounded", "unbounded"], "unit": "day"},
                        }
                    },
                }
            },
            {"$sort": {"_id": 1}},
        ],
        expected=[
            {"_id": 1, "t": datetime(2020, 1, 1, tzinfo=timezone.utc), "x": 1, "s": 7},
            {"_id": 2, "t": datetime(2020, 1, 2, tzinfo=timezone.utc), "x": 2, "s": 7},
            {"_id": 3, "t": datetime(2020, 1, 5, tzinfo=timezone.utc), "x": 4, "s": 7},
        ],
        msg="Should give every document the whole-partition sum",
    ),
    StageTestCase(
        "time_range_unbounded_pre_1970_dates",
        docs=[
            {"_id": 1, "t": datetime(1960, 1, 1, tzinfo=timezone.utc), "x": 1},
            {"_id": 2, "t": datetime(2020, 1, 1, tzinfo=timezone.utc), "x": 2},
        ],
        pipeline=[
            {
                "$setWindowFields": {
                    "sortBy": {"t": 1},
                    "output": {
                        "s": {
                            "$sum": "$x",
                            "window": {"range": ["unbounded", "unbounded"], "unit": "hour"},
                        }
                    },
                }
            },
            {"$sort": {"_id": 1}},
        ],
        expected=[
            {"_id": 1, "t": datetime(1960, 1, 1, tzinfo=timezone.utc), "x": 1, "s": 3},
            {"_id": 2, "t": datetime(2020, 1, 1, tzinfo=timezone.utc), "x": 2, "s": 3},
        ],
        msg="Should accept dates before 1970",
    ),
]

# Property [Unbounded Both Time Range Errors]: range ["unbounded", "unbounded"] with unit still
# rejects a sortBy value that is not a date.
RANGE_UNBOUNDED_FRAME_TESTS_3: list[StageTestCase] = [
    StageTestCase(
        "time_range_unbounded_string_rejected",
        docs=[
            {"_id": 1, "t": datetime(2020, 1, 1, tzinfo=timezone.utc), "x": 1},
            {"_id": 2, "t": datetime(2020, 1, 2, tzinfo=timezone.utc), "x": 2},
            {"_id": 3, "t": "s", "x": 4},
        ],
        pipeline=[
            {
                "$setWindowFields": {
                    "sortBy": {"t": 1},
                    "output": {
                        "s": {
                            "$sum": "$x",
                            "window": {"range": ["unbounded", "unbounded"], "unit": "day"},
                        }
                    },
                }
            },
            {"$sort": {"_id": 1}},
        ],
        error_code=TIME_RANGE_SORTBY_NOT_DATE_ERROR,
        msg="Should reject a string sortBy value with error 5429513",
    ),
    StageTestCase(
        "time_range_unbounded_number_rejected",
        docs=[
            {"_id": 1, "t": datetime(2020, 1, 1, tzinfo=timezone.utc), "x": 1},
            {"_id": 2, "t": datetime(2020, 1, 2, tzinfo=timezone.utc), "x": 2},
            {"_id": 3, "t": 5, "x": 4},
        ],
        pipeline=[
            {
                "$setWindowFields": {
                    "sortBy": {"t": 1},
                    "output": {
                        "s": {
                            "$sum": "$x",
                            "window": {"range": ["unbounded", "unbounded"], "unit": "hour"},
                        }
                    },
                }
            },
            {"$sort": {"_id": 1}},
        ],
        error_code=TIME_RANGE_SORTBY_NOT_DATE_ERROR,
        msg="Should reject a numeric sortBy value with error 5429513",
    ),
    StageTestCase(
        "time_range_unbounded_null_rejected",
        docs=[
            {"_id": 1, "t": datetime(2020, 1, 1, tzinfo=timezone.utc), "x": 1},
            {"_id": 2, "t": datetime(2020, 1, 2, tzinfo=timezone.utc), "x": 2},
            {"_id": 3, "t": None, "x": 4},
        ],
        pipeline=[
            {
                "$setWindowFields": {
                    "sortBy": {"t": 1},
                    "output": {
                        "s": {
                            "$sum": "$x",
                            "window": {"range": ["unbounded", "unbounded"], "unit": "hour"},
                        }
                    },
                }
            },
            {"$sort": {"_id": 1}},
        ],
        error_code=TIME_RANGE_SORTBY_NOT_DATE_ERROR,
        msg="Should reject a null sortBy value with error 5429513",
    ),
]


RANGE_UNBOUNDED_FRAME_TESTS = (
    RANGE_UNBOUNDED_FRAME_TESTS_0
    + RANGE_UNBOUNDED_FRAME_TESTS_1
    + RANGE_UNBOUNDED_FRAME_TESTS_2
    + RANGE_UNBOUNDED_FRAME_TESTS_3
)


@pytest.mark.aggregate
@pytest.mark.parametrize("test_case", pytest_params(RANGE_UNBOUNDED_FRAME_TESTS))
def test_setWindowFields_range_unbounded_frame(collection, test_case: StageTestCase):
    """Test range and time-range windows with both bounds unbounded."""
    coll = populate_collection(collection, test_case)
    result = execute_command(
        coll,
        {"aggregate": coll.name, "pipeline": test_case.pipeline, "cursor": {}},
    )
    assertResult(
        result,
        expected=test_case.expected,
        error_code=test_case.error_code,
        msg=test_case.msg,
    )
