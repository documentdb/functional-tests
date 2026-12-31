"""
Tests for a wrong-typed sortBy value that the range window check does not reach.

The sortBy type check of a range window is made for each document as the stage reaches
it, and a wrong-typed document is in no frame. So a $limit that stops reading before the
wrong-typed document, which sorts after the documents of the window's type, returns the
documents before it, and a frame ending at "unbounded" stops at the last value of the
window's type; a $match that removes the document before the stage, and an empty
collection, give no error. A wrong-typed value that sorts first (null, MinKey, a number
among dates) is the first document, so a $limit does not keep it from the check.

Unless stated, the documents are two values of the window's type (1 and 2, or two dates
one minute apart) with value 1 and 2, and a third document with value 4. Rows are compared
in the stage's output order, which is sortBy order, since the sortBy values are distinct.
"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Any, Optional

import pytest
from bson import MaxKey, MinKey, Timestamp

from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import (
    RANGE_SORTBY_NOT_NUMERIC_ERROR,
    TIME_RANGE_SORTBY_NOT_DATE_ERROR,
)
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_case import BaseTestCase

DATE = datetime(2021, 1, 1, tzinfo=timezone.utc)
SUM = {"sum": {"$sum": "$value"}}
SUM_AND_MEMBERS = {"sum": {"$sum": "$value"}, "members": {"$push": "$_id"}}
# The sortBy values after the numbers in BSON order.
AFTER_NUMBERS: list[tuple[str, Any]] = [
    ("string", "x"),
    ("object", {"a": 1}),
    ("bool", True),
    ("date", DATE),
]
# Per frame: its bounds and the sums and _ids of the first two documents.
LIMIT_2_FRAMES: list[tuple[str, list[Any], list[int], list[list[int]]]] = [
    ("unbounded_to_0", ["unbounded", 0], [1, 3], [[1], [1, 2]]),
    ("0_to_0", [0, 0], [1, 2], [[1], [2]]),
    ("0_to_unbounded", [0, "unbounded"], [3, 2], [[1, 2], [2]]),
    ("minus1_to_unbounded", [-1, "unbounded"], [3, 3], [[1, 2], [1, 2]]),
    ("whole", ["unbounded", "unbounded"], [3, 3], [[1, 2], [1, 2]]),
]


def _numbers_and(third: Any) -> list[dict[str, Any]]:
    return [
        {"_id": 1, "key": 1, "value": 1},
        {"_id": 2, "key": 2, "value": 2},
        {"_id": 3, "key": third, "value": 4},
    ]


def _dates_and(third: Any) -> list[dict[str, Any]]:
    return [
        {"_id": 1, "key": DATE, "value": 1},
        {"_id": 2, "key": DATE + timedelta(minutes=1), "value": 2},
        {"_id": 3, "key": third, "value": 4},
    ]


def _sums(sums: list[int]) -> list[dict[str, int]]:
    return [{"_id": i, "sum": w} for i, w in enumerate(sums, start=1)]


@dataclass(frozen=True)
class NotReachedTest(BaseTestCase):
    """Documents, stages before the window stage, the window, its outputs and a $limit."""

    docs: list = field(default_factory=list)
    before: list = field(default_factory=list)
    bounds: list = field(default_factory=list)
    unit: Optional[str] = None
    outputs: dict = field(default_factory=lambda: SUM)
    limit: Optional[int] = None


NOT_REACHED_TESTS: list[NotReachedTest] = [
    # Property [Limit Before The Bad Document]: the documents before it are returned.
    *[
        NotReachedTest(
            f"{name}_after_numbers_{frame}_limit_2",
            docs=_numbers_and(value),
            bounds=bounds,
            outputs=SUM_AND_MEMBERS,
            limit=2,
            expected=[{"_id": i, "sum": w, "members": m} for i, w, m in zip([1, 2], sums, members)],
            msg=f"$limit 2 stops before a {name} sortBy in range {bounds}",
        )
        for name, value in AFTER_NUMBERS
        for frame, bounds, sums, members in LIMIT_2_FRAMES
    ],
    NotReachedTest(
        "string_after_numbers_minus5_to_5_limit_1",
        docs=[*_numbers_and("x")[:2], {"_id": 3, "key": "x", "value": 100}],
        bounds=[-5, 5],
        limit=1,
        expected=_sums([3]),
        msg="an offset frame next to a string sortBy holds only the numbers",
    ),
    NotReachedTest(
        "timestamp_after_dates_0_to_unbounded_limit_1",
        docs=_dates_and(Timestamp(1, 1)),
        bounds=[0, "unbounded"],
        unit="minute",
        limit=1,
        expected=_sums([3]),
        msg="a time frame ending at unbounded stops at the dates before a Timestamp",
    ),
    # Property [Wrong Type Sorts First]: a $limit does not keep the first document from the check.
    NotReachedTest(
        "null_first_numeric_unbounded_to_0_limit_1",
        docs=_numbers_and(None),
        bounds=["unbounded", 0],
        limit=1,
        error_code=RANGE_SORTBY_NOT_NUMERIC_ERROR,
        msg="a null sortBy sorts before the numbers and is checked under $limit 1",
    ),
    NotReachedTest(
        "null_first_time_unbounded_to_0_limit_1",
        docs=_dates_and(None),
        bounds=["unbounded", 0],
        unit="minute",
        limit=1,
        error_code=TIME_RANGE_SORTBY_NOT_DATE_ERROR,
        msg="a null sortBy sorts before the dates and is checked under $limit 1",
    ),
    NotReachedTest(
        "number_before_dates_0_to_unbounded_limit_1",
        docs=_dates_and(5),
        bounds=[0, "unbounded"],
        unit="minute",
        limit=1,
        error_code=TIME_RANGE_SORTBY_NOT_DATE_ERROR,
        msg="a number sorts before the dates and is checked under $limit 1",
    ),
    NotReachedTest(
        "min_key_first_0_to_unbounded_limit_1",
        docs=_numbers_and(MinKey()),
        bounds=[0, "unbounded"],
        limit=1,
        error_code=RANGE_SORTBY_NOT_NUMERIC_ERROR,
        msg="MinKey sorts first and is checked under $limit 1",
    ),
    # Property [Sorts Last]: MaxKey sorts after every type and is not reached.
    NotReachedTest(
        "max_key_last_0_to_unbounded_limit_2",
        docs=_numbers_and(MaxKey()),
        bounds=[0, "unbounded"],
        limit=2,
        expected=_sums([3, 2]),
        msg="MaxKey sorts after the numbers and is not reached under $limit 2",
    ),
    NotReachedTest(
        "time_max_key_last_0_to_unbounded_limit_2",
        docs=_dates_and(MaxKey()),
        bounds=[0, "unbounded"],
        unit="minute",
        limit=2,
        expected=_sums([3, 2]),
        msg="MaxKey sorts after the dates and is not reached under $limit 2",
    ),
    # Property [Input Boundaries]: no document of the wrong type reaches the stage.
    NotReachedTest(
        "empty_collection_0_to_0",
        bounds=[0, 0],
        expected=[],
        msg="a range window over an empty collection returns no documents",
    ),
    NotReachedTest(
        "match_removes_bad_document_unbounded_to_0",
        docs=_numbers_and("x"),
        before=[{"$match": {"key": {"$type": "number"}}}],
        bounds=["unbounded", 0],
        expected=_sums([1, 3]),
        msg="a $match before the stage removes the string sortBy",
    ),
]


@pytest.mark.parametrize("test", pytest_params(NOT_REACHED_TESTS))
def test_range_sortby_error_not_reached(collection, test):
    """Test a range window whose wrong-typed sortBy value is or is not reached."""
    if test.docs:
        collection.insert_many(test.docs)
    else:
        collection.database.create_collection(collection.name)
    window = {"range": test.bounds}
    if test.unit is not None:
        window["unit"] = test.unit
    outputs = {name: {**spec, "window": window} for name, spec in test.outputs.items()}
    pipeline = [*test.before, {"$setWindowFields": {"sortBy": {"key": 1}, "output": outputs}}]
    if test.limit is not None:
        pipeline.append({"$limit": test.limit})
    pipeline.append({"$project": {name: 1 for name in test.outputs}})
    result = execute_command(
        collection, {"aggregate": collection.name, "pipeline": pipeline, "cursor": {}}
    )
    assertResult(result, expected=test.expected, error_code=test.error_code, msg=test.msg)
