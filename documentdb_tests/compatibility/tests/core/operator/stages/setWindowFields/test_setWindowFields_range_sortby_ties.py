"""
Tests for tied sortBy values in a $setWindowFields range window.

A bound of 0 is the current document's sortBy value, so it takes in every document tied
with it. The "current" keyword is the current document's position, so of two tied
documents only the later one has the other in an ["unbounded", "current"] frame. Numbers
of different numeric types that are equal are one sortBy value; long values that a double
could not tell apart stay distinct; NaN is the lowest number and -0.0 ties 0.0. Dates at
one instant tie in a time range window.

Summed values are powers of two, so a sum names the documents of the frame. Where tied
documents get different sums, rows are compared as (key, result) after sorting on both,
so no expectation depends on the order of tied documents.
"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Any, Optional

import pytest
from bson import Decimal128, Int64

from documentdb_tests.compatibility.tests.core.operator.window.utils.window_test_case import (
    run_window_operator,
)
from documentdb_tests.framework.assertions import assertSuccess
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_case import BaseTestCase
from documentdb_tests.framework.test_constants import DOUBLE_NEGATIVE_ZERO, FLOAT_NAN

DATE = datetime(2021, 1, 1, tzinfo=timezone.utc)
# Per "current" form: its bounds and (key, result) rows; then the 0 form of the same frame.
# The documents are {key 1, value 1}, {key 1, value 1} and {key 2, value 4}.
PAIRS: list[tuple[str, list[Any], list[tuple[int, int]]]] = [
    ("unbounded_to_current", ["unbounded", "current"], [(1, 1), (1, 2), (2, 6)]),
    ("unbounded_to_0", ["unbounded", 0], [(1, 2), (1, 2), (2, 6)]),
    ("current_to_unbounded", ["current", "unbounded"], [(1, 5), (1, 6), (2, 4)]),
    ("0_to_unbounded", [0, "unbounded"], [(1, 6), (1, 6), (2, 4)]),
    ("current_to_current", ["current", "current"], [(1, 1), (1, 1), (2, 4)]),
    ("0_to_0", [0, 0], [(1, 2), (1, 2), (2, 4)]),
]
# Per window: the unit, and the sortBy value stored for key k.
WINDOWS: list[tuple[str, Optional[str], Any]] = [
    ("numeric", None, lambda k: k),
    ("time", "minute", lambda k: DATE + timedelta(minutes=k)),
]


@dataclass(frozen=True)
class TieTest(BaseTestCase):
    """Sort keys (with value 2^i unless given), the range bounds and the unit."""

    keys: list = field(default_factory=list)
    values: Optional[list] = None
    bounds: list = field(default_factory=list)
    unit: Optional[str] = None


CURRENT_KEYWORD_TESTS: list[TieTest] = [
    # Property [Current Keyword Versus 0]: "current" is the position, 0 takes in the tie.
    TieTest(
        f"{window}_{frame}",
        keys=[to_key(1), to_key(1), to_key(2)],
        values=[1, 1, 4],
        bounds=bounds,
        unit=unit,
        expected=[{"key": to_key(k), "result": w} for k, w in rows],
        msg=f"{window} range {bounds} over two tied documents",
    )
    for window, unit, to_key in WINDOWS
    for frame, bounds, rows in PAIRS
]

# Per frame: the bounds and the sums over five dates, two at one instant, two one
# minute later and one two minutes later.
ONE_INSTANT_FRAMES: list[tuple[str, list[Any], list[int]]] = [
    ("0_to_0", [0, 0], [3, 3, 12, 12, 16]),
    ("0_to_unbounded", [0, "unbounded"], [31, 31, 28, 28, 16]),
]


def _by_id(sums: list[int]) -> list[dict[str, int]]:
    return [{"_id": i, "result": w} for i, w in enumerate(sums)]


EQUAL_VALUE_TESTS: list[TieTest] = [
    # Property [Numeric Equivalence]: equal numbers of different types are one value.
    TieTest(
        "numeric_types_one_value_unbounded_to_0",
        keys=[1, 1.0, Int64(1), Decimal128("1"), 2],
        bounds=["unbounded", 0],
        expected=_by_id([15, 15, 15, 15, 31]),
        msg="int, double, long and decimal128 one are one sortBy value",
    ),
    TieTest(
        "long_above_2_53_0_to_0",
        keys=[Int64(2**53), Int64(2**53 + 1), Int64(2**53 + 1)],
        bounds=[0, 0],
        expected=_by_id([1, 6, 6]),
        msg="long values a double could not tell apart stay distinct",
    ),
    TieTest(
        "nan_and_signed_zero_0_to_unbounded",
        keys=[FLOAT_NAN, DOUBLE_NEGATIVE_ZERO, 0.0, 1],
        bounds=[0, "unbounded"],
        expected=_by_id([15, 14, 14, 8]),
        msg="NaN is the lowest number and -0.0 ties 0.0",
    ),
    # Property [One Instant]: dates at one instant tie in a time range window.
    *[
        TieTest(
            f"time_one_instant_{frame}",
            keys=[DATE + timedelta(minutes=m) for m in [0, 0, 1, 1, 2]],
            bounds=bounds,
            unit="minute",
            expected=_by_id(sums),
            msg=f"dates at one instant tie in time range {bounds}",
        )
        for frame, bounds, sums in ONE_INSTANT_FRAMES
    ],
]


def _docs(test: TieTest) -> list[dict[str, Any]]:
    values = test.values or [2**i for i in range(len(test.keys))]
    return [
        {"_id": i, "key": key, "value": value}
        for i, (key, value) in enumerate(zip(test.keys, values))
    ]


def _window(test: TieTest) -> dict[str, Any]:
    if test.unit is None:
        return {"range": test.bounds}
    return {"range": test.bounds, "unit": test.unit}


@pytest.mark.parametrize("test", pytest_params(CURRENT_KEYWORD_TESTS))
def test_range_sortby_current_keyword_ties(collection, test):
    """Test the "current" keyword and a 0 bound over tied sortBy values."""
    result = run_window_operator(
        collection,
        "$sum",
        _docs(test),
        window=_window(test),
        sort_by={"key": 1},
        partition_by=None,
        extra_stages=[
            {"$project": {"_id": 0, "key": 1, "result": 1}},
            {"$sort": {"key": 1, "result": 1}},
        ],
    )
    assertSuccess(result, test.expected, msg=test.msg)


@pytest.mark.parametrize("test", pytest_params(EQUAL_VALUE_TESTS))
def test_range_sortby_equal_value_ties(collection, test):
    """Test equal sortBy values tie in a range window."""
    result = run_window_operator(
        collection,
        "$sum",
        _docs(test),
        window=_window(test),
        sort_by={"key": 1},
        partition_by=None,
        extra_stages=[{"$sort": {"_id": 1}}, {"$project": {"result": 1}}],
    )
    assertSuccess(result, test.expected, msg=test.msg)
