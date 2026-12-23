"""
Tests for the documents a $setWindowFields range window delivers before a sortBy type error.

A range window checks each document's sortBy value when processing reaches it, so the
documents that sort before a wrong-typed value are delivered first. Each case reads the
cursor with batchSize 1 or 101 and getMore until the error (utils/cursor_batches.py),
and checks the delivered documents and the error code together. A batch that reaches
the wrong-typed document fails as a whole, so 204 good documents give 204 delivered
documents at batchSize 1 and 202 at batchSize 101.

The good numbers are NaN, -Infinity, the ints 1 to 201 and Infinity, in sort order;
the good dates are 204 dates one minute apart. Each good document's _id is its
position. The delivered "members" list holds the _ids of the document's frame and "sum"
counts them, so each delivered document shows that no frame took in the wrong-typed value.
"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from functools import partial
from typing import Any

import pytest
from bson import Timestamp

from documentdb_tests.compatibility.tests.core.operator.stages.setWindowFields.utils.cursor_batches import (  # noqa: E501
    read_batches,
)
from documentdb_tests.framework.assertions import assertSuccess
from documentdb_tests.framework.error_codes import (
    RANGE_DATE_SORTBY_NEEDS_UNIT_ERROR,
    RANGE_SORTBY_NOT_NUMERIC_ERROR,
    TIME_RANGE_SORTBY_NOT_DATE_ERROR,
)
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.lazy_payload import lazy
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_case import BaseTestCase
from documentdb_tests.framework.test_constants import (
    FLOAT_INFINITY,
    FLOAT_NAN,
    FLOAT_NEGATIVE_INFINITY,
)

NUMBERS = [FLOAT_NAN, FLOAT_NEGATIVE_INFINITY, *range(1, 202), FLOAT_INFINITY]
LAST = len(NUMBERS) - 1
DATES = [datetime(2021, 1, 1, tzinfo=timezone.utc) + timedelta(minutes=p) for p in range(LAST + 1)]
# An offset reaches only the documents of its own run: NaN equals only NaN, and an
# offset added to an infinity stays that infinity. "unbounded" reaches every run.
NUMBER_RUNS = [(0, 0), (1, 1), (2, LAST - 1), (LAST, LAST)]
DATE_RUNS = [(0, LAST)]
FRAMES: dict[str, list[Any]] = {
    "0_to_unbounded": [0, "unbounded"],
    "minus1_to_unbounded": [-1, "unbounded"],
    "whole": ["unbounded", "unbounded"],
    "unbounded_to_0": ["unbounded", 0],
    "0_to_0": [0, 0],
    "minus1_to_1": [-1, 1],
}
DELIVERED = {1: 204, 101: 202}


def _good(values: list) -> list[dict]:
    """One document per value, in sort order, with its position as _id."""
    return [{"_id": p, "partition": "A", "key": v, "value": 1} for p, v in enumerate(values)]


def _frame(bounds: list, p: int, runs: list) -> list[int]:
    """The _ids of the frame of the good document at position p."""
    start, end = next(run for run in runs if run[0] <= p <= run[1])
    first = 0 if bounds[0] == "unbounded" else max(p + bounds[0], start)
    last = LAST if bounds[1] == "unbounded" else min(p + bounds[1], end)
    return list(range(first, last + 1))


def _rows(bounds: list, runs: list, count: int, extra: tuple = ()) -> list[dict]:
    """The first count delivered documents: the good documents, then any extra ones."""
    good = [
        {"_id": p, "sum": len(f), "members": f}
        for p in range(LAST + 1)
        for f in [_frame(bounds, p, runs)]
    ]
    return (good + list(extra))[:count]


def _expected(bounds: list, runs: list, count: int, code: int, extra: tuple = ()) -> dict[str, Any]:
    return {"rows": lazy(partial(_rows, bounds, runs, count, extra)), "error_code": code}


@dataclass(frozen=True)
class StreamedTest(BaseTestCase):
    """Documents, a range window and the cursor batch size."""

    docs: list = field(default_factory=list)
    window: dict = field(default_factory=dict)
    after: list = field(default_factory=list)
    batch_size: int = 1


BAD_AFTER_NUMBERS = [
    ("string", "x", RANGE_SORTBY_NOT_NUMERIC_ERROR),
    ("object", {"a": 1}, RANGE_SORTBY_NOT_NUMERIC_ERROR),
    ("bool", True, RANGE_SORTBY_NOT_NUMERIC_ERROR),
    (
        "date",
        datetime(2021, 1, 1, tzinfo=timezone.utc),
        RANGE_DATE_SORTBY_NEEDS_UNIT_ERROR,
    ),
]
BAD_PARTITION = ({"_id": LAST + 1, "sum": 10, "members": [LAST + 1]},)

STREAMED_TESTS: list[StreamedTest] = [
    # Property [Rows Before The Error]: every frame stops before a value sorting after the numbers.
    *[
        StreamedTest(
            f"{name}_after_numbers_{frame}_batch{size}",
            docs=_good(NUMBERS) + [{"_id": LAST + 1, "partition": "A", "key": bad, "value": 1000}],
            window={"range": bounds},
            batch_size=size,
            expected=_expected(bounds, NUMBER_RUNS, DELIVERED[size], code),
            msg=f"documents before a {name} sortBy are delivered with frames of numbers only",
        )
        for name, bad, code in BAD_AFTER_NUMBERS
        for frame, bounds in FRAMES.items()
        for size in DELIVERED
    ],
    *[
        StreamedTest(
            f"timestamp_after_dates_{frame}_batch{size}",
            docs=_good(DATES)
            + [{"_id": LAST + 1, "partition": "A", "key": Timestamp(1609459200, 1), "value": 1000}],
            window={"range": bounds, "unit": "minute"},
            batch_size=size,
            expected=_expected(
                bounds, DATE_RUNS, DELIVERED[size], TIME_RANGE_SORTBY_NOT_DATE_ERROR
            ),
            msg="documents before a Timestamp sortBy are delivered with frames of dates only",
        )
        for frame, bounds in FRAMES.items()
        for size in DELIVERED
    ],
    # Property [Later Partition]: a later partition's good document comes before its bad one.
    *[
        StreamedTest(
            f"later_partition_{frame}_batch{size}",
            docs=_good(NUMBERS)
            + [
                {"_id": LAST + 1, "partition": "B", "key": 1, "value": 10},
                {"_id": LAST + 2, "partition": "B", "key": "x", "value": 1000},
            ],
            window={"range": bounds},
            batch_size=size,
            expected=_expected(
                bounds,
                NUMBER_RUNS,
                {1: 205, 101: 202}[size],
                RANGE_SORTBY_NOT_NUMERIC_ERROR,
                BAD_PARTITION,
            ),
            msg="the first partition and the good document of the second are delivered",
        )
        for frame, bounds in FRAMES.items()
        for size in DELIVERED
    ],
    # Property [Limit Past The Error]: a $limit larger than the result does not stop the error.
    *[
        StreamedTest(
            f"limit_past_bad_document_{frame}_batch{size}",
            docs=_good(NUMBERS) + [{"_id": LAST + 1, "partition": "A", "key": "x", "value": 1000}],
            window={"range": FRAMES[frame]},
            after=[{"$limit": 1000}],
            batch_size=size,
            expected=_expected(
                FRAMES[frame], NUMBER_RUNS, DELIVERED[size], RANGE_SORTBY_NOT_NUMERIC_ERROR
            ),
            msg="a $limit past the wrong-typed document still ends with its error",
        )
        for frame in ["unbounded_to_0", "0_to_0", "minus1_to_1", "0_to_unbounded"]
        for size in DELIVERED
    ],
]


@pytest.mark.parametrize("test", pytest_params(STREAMED_TESTS))
def test_range_sortby_rows_before_error(collection, test):
    """Test a range window delivers the documents before a wrong-typed sortBy, then fails."""
    collection.insert_many(test.docs)
    stage = {
        "partitionBy": "$partition",
        "sortBy": {"key": 1},
        "output": {
            "sum": {"$sum": "$value", "window": test.window},
            "members": {"$push": "$_id", "window": test.window},
        },
    }
    pipeline = [{"$setWindowFields": stage}, *test.after, {"$project": {"sum": 1, "members": 1}}]
    reply = execute_command(
        collection,
        {
            "aggregate": collection.name,
            "pipeline": pipeline,
            "cursor": {"batchSize": test.batch_size},
        },
    )
    assertSuccess(
        read_batches(collection, reply, test.batch_size), test.expected, raw_res=True, msg=test.msg
    )
