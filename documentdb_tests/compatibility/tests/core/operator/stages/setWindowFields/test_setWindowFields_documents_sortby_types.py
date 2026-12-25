"""
Tests for the sortBy values a $setWindowFields documents window accepts.

A documents window counts positions in sortBy order and does not check the sortBy type,
so a sortBy value of any BSON type, a missing sortBy field included, is accepted where a
range window would reject it, and its document takes part in its neighbours' frames.

Unless stated, the documents are two dates one minute apart (values 1 and 2) and a third
document (value 4) with the sortBy value under test, and the operator is $sum. Rows are
compared in sortBy order, so the third document comes first when its value sorts before
the dates and last when it sorts after them.
"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Any

import pytest
from bson import Decimal128, Int64, MaxKey, MinKey, Regex, Timestamp

from documentdb_tests.compatibility.tests.core.operator.window.utils.window_test_case import (
    run_window_operator,
)
from documentdb_tests.framework.assertions import assertSuccess
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_case import BaseTestCase
from documentdb_tests.framework.test_constants import BSON_TYPE_SAMPLES, BsonType

DATE = datetime(2021, 1, 1, tzinfo=timezone.utc)
# The sortBy field of the third document, or {} where the field is missing.
BEFORE_DATES: list[tuple[str, dict[str, Any]]] = [
    ("int", {"key": 5}),
    ("long", {"key": Int64(5)}),
    ("double", {"key": 5.5}),
    ("decimal128", {"key": Decimal128("5")}),
    ("string", {"key": "x"}),
    ("object", {"key": {"a": 1}}),
    ("array", {"key": ["x"]}),
    ("empty_array", {"key": []}),
    ("bin_data", {"key": BSON_TYPE_SAMPLES[BsonType.BIN_DATA]}),
    ("object_id", {"key": BSON_TYPE_SAMPLES[BsonType.OBJECT_ID]}),
    ("bool", {"key": True}),
    ("min_key", {"key": MinKey()}),
    ("null", {"key": None}),
    ("missing", {}),
]
AFTER_DATES: list[tuple[str, dict[str, Any]]] = [
    ("timestamp", {"key": Timestamp(1, 1)}),
    ("regex", {"key": Regex("a")}),
    ("max_key", {"key": MaxKey()}),
    ("javascript", {"key": BSON_TYPE_SAMPLES[BsonType.JAVASCRIPT]}),
]
# Per window: its bounds and the (_id, sum) rows in sortBy order when the third document
# sorts before the dates, and when it sorts after them.
WINDOWS: list[tuple[str, list[Any], list[tuple[int, int]], list[tuple[int, int]]]] = [
    (
        "unbounded_to_current",
        ["unbounded", "current"],
        [(3, 4), (1, 5), (2, 7)],
        [(1, 1), (2, 3), (3, 7)],
    ),
    (
        "current_to_unbounded",
        ["current", "unbounded"],
        [(3, 7), (1, 3), (2, 2)],
        [(1, 7), (2, 6), (3, 4)],
    ),
    (
        "current_to_current",
        ["current", "current"],
        [(3, 4), (1, 1), (2, 2)],
        [(1, 1), (2, 2), (3, 4)],
    ),
]


def _two_dates_and(third: dict[str, Any]) -> list[dict[str, Any]]:
    return [
        {"_id": 1, "key": DATE, "value": 1},
        {"_id": 2, "key": DATE + timedelta(minutes=1), "value": 2},
        {"_id": 3, "value": 4, **third},
    ]


def _rows(rows: list[tuple[int, int]]) -> list[dict[str, int]]:
    return [{"_id": i, "result": w} for i, w in rows]


@dataclass(frozen=True)
class DocumentsSortByTest(BaseTestCase):
    """Documents and the documents window bounds."""

    docs: list = field(default_factory=list)
    bounds: list = field(default_factory=list)


DOCUMENTS_SORTBY_TESTS: list[DocumentsSortByTest] = [
    # Property [Any Type Before The Dates]: accepted, and in its neighbours' frames.
    *[
        DocumentsSortByTest(
            f"{name}_before_dates_{window}",
            docs=_two_dates_and(third),
            bounds=bounds,
            expected=_rows(before),
            msg=f"a documents window {bounds} accepts a {name} sortBy before the dates",
        )
        for name, third in BEFORE_DATES
        for window, bounds, before, _ in WINDOWS
    ],
    # Property [Any Type After The Dates]: accepted, and in its neighbours' frames.
    *[
        DocumentsSortByTest(
            f"{name}_after_dates_{window}",
            docs=_two_dates_and(third),
            bounds=bounds,
            expected=_rows(after),
            msg=f"a documents window {bounds} accepts a {name} sortBy after the dates",
        )
        for name, third in AFTER_DATES
        for window, bounds, _, after in WINDOWS
    ],
    # Property [Beside Numbers]: a string after the numbers is in the offset frames.
    DocumentsSortByTest(
        "string_after_numbers_minus1_to_1",
        docs=[
            {"_id": 1, "key": 1, "value": 1},
            {"_id": 2, "key": 2, "value": 2},
            {"_id": 3, "key": "x", "value": 4},
        ],
        bounds=[-1, 1],
        expected=_rows([(1, 3), (2, 7), (3, 6)]),
        msg="a documents window [-1, 1] accepts a string sortBy after the numbers",
    ),
]


@pytest.mark.parametrize("test", pytest_params(DOCUMENTS_SORTBY_TESTS))
def test_documents_sortby_types(collection, test):
    """Test a documents window accepts a sortBy value of any type."""
    result = run_window_operator(
        collection,
        "$sum",
        test.docs,
        window={"documents": test.bounds},
        sort_by={"key": 1},
        partition_by=None,
        extra_stages=[{"$project": {"result": 1}}],
    )
    assertSuccess(result, test.expected, msg=test.msg)
