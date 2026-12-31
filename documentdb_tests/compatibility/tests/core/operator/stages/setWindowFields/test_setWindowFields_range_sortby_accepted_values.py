"""
Tests for the sortBy values a $setWindowFields range window accepts.

A numeric range window (no unit) accepts a number of every numeric type, including the
boundary values, the signed zeros, NaN and the infinities; a time range window (with a
unit) accepts a date. Every frame shape holds the current document, so a single document
gets its own value. With two dates thirty seconds apart and the unit "minute", a 0 bound is
the current date itself, so it does not reach the other date.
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
from documentdb_tests.framework.test_constants import NOT_A_NUMBER, NUMERIC

DATE = datetime(2021, 1, 1, tzinfo=timezone.utc)
FRAMES: dict[str, list[Any]] = {
    "minus1_to_1": [-1, 1],
    "unbounded_to_0": ["unbounded", 0],
    "0_to_unbounded": [0, "unbounded"],
    "0_to_0": [0, 0],
    "whole": ["unbounded", "unbounded"],
}
# Per operator: its expression and, per frame, the results of the two dates in date order.
TWO_DATES_RESULTS: list[tuple[str, str, Any, dict[str, list[Any]]]] = [
    ("sum", "$sum", "$value", {"unbounded_to_0": [1, 3], "0_to_unbounded": [3, 2]}),
    (
        "push",
        "$push",
        "$value",
        {"unbounded_to_0": [[1], [1, 2]], "0_to_unbounded": [[1, 2], [2]]},
    ),
    (
        "median",
        "$median",
        {"input": "$value", "method": "approximate"},
        {"unbounded_to_0": [1.0, 1.0], "0_to_unbounded": [1.0, 2.0]},
    ),
]


def _value_id(value: Any) -> str:
    """Name a numeric value by its BSON type and its text, for a test id."""
    if isinstance(value, Decimal128):
        kind = "decimal128"
    elif isinstance(value, float):
        kind = "double"
    elif isinstance(value, Int64) or not -(2**31) <= value < 2**31:
        kind = "long"
    else:
        kind = "int"
    text = str(value).lower().replace("-", "minus_").replace("+", "").replace(".", "_")
    return f"{kind}_{text}"


def _by_id(results: list[Any]) -> list[dict[str, Any]]:
    return [{"_id": i, "result": r} for i, r in enumerate(results, start=1)]


@dataclass(frozen=True)
class AcceptedValueTest(BaseTestCase):
    """Documents, the range bounds, the unit and the window operator."""

    docs: list = field(default_factory=list)
    bounds: list = field(default_factory=list)
    unit: Optional[str] = None
    operator: str = "$sum"
    expression: Any = "$value"


ACCEPTED_VALUE_TESTS: list[AcceptedValueTest] = [
    # Property [Every Number]: a numeric range window accepts every numeric value.
    *[
        AcceptedValueTest(
            f"{_value_id(value)}_{frame}",
            docs=[{"_id": 1, "key": value, "value": 1}],
            bounds=bounds,
            expected=_by_id([1]),
            msg=f"a numeric range window accepts the sortBy value {value!r}",
        )
        for value in NUMERIC + NOT_A_NUMBER
        for frame, bounds in FRAMES.items()
    ],
    # Property [Date]: a time range window accepts a date.
    *[
        AcceptedValueTest(
            f"date_{frame}",
            docs=[{"_id": 1, "key": DATE, "value": 1}],
            bounds=bounds,
            unit="minute",
            expected=_by_id([1]),
            msg="a time range window accepts a date sortBy value",
        )
        for frame, bounds in FRAMES.items()
    ],
    # Property [Dates Under The Unit]: a 0 bound does not reach a date 30 seconds away.
    *[
        AcceptedValueTest(
            f"two_dates_30s_apart_{name}_{frame}",
            docs=[
                {"_id": 1, "key": DATE, "value": 1},
                {"_id": 2, "key": DATE + timedelta(seconds=30), "value": 2},
            ],
            bounds=FRAMES[frame],
            unit="minute",
            operator=operator,
            expression=expression,
            expected=_by_id(results),
            msg=f"{operator} over two dates 30 seconds apart in time range {FRAMES[frame]}",
        )
        for name, operator, expression, per_frame in TWO_DATES_RESULTS
        for frame, results in per_frame.items()
    ],
]


@pytest.mark.parametrize("test", pytest_params(ACCEPTED_VALUE_TESTS))
def test_range_sortby_accepted_values(collection, test):
    """Test a range window accepts a sortBy value of its type."""
    window = {"range": test.bounds}
    if test.unit is not None:
        window["unit"] = test.unit
    result = run_window_operator(
        collection,
        test.operator,
        test.docs,
        window=window,
        sort_by={"key": 1},
        partition_by=None,
        extra_stages=[{"$sort": {"_id": 1}}, {"$project": {"result": 1}}],
        expression=test.expression,
    )
    assertSuccess(result, test.expected, msg=test.msg)
