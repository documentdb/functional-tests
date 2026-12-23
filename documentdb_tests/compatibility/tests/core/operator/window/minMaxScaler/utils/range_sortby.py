"""Shared data for the $minMaxScaler tests next to a wrong-typed range window sortBy value.

Used by test_window_minMaxScaler_range_sortby.py ($limit cases) and
test_window_minMaxScaler_range_sortby_streamed.py (documents delivered before the error).
The helpers here only build the documents, the outputs and the expected rows.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Optional

from documentdb_tests.framework.test_case import BaseTestCase

WHOLE: dict[str, Any] = {"range": ["unbounded", "unbounded"]}
# Three numbers, then a string sortBy.
THREE_THEN_STRING = [
    {"_id": 1, "key": 1, "value": 4},
    {"_id": 2, "key": 2, "value": 2},
    {"_id": 3, "key": 3, "value": 1},
    {"_id": 4, "key": "x", "value": 100},
]


def two_then_string(string_value: int) -> list[dict[str, Any]]:
    """Two numbers, then a string sortBy whose value field is string_value."""
    return [
        {"_id": 1, "key": 1, "value": 4},
        {"_id": 2, "key": 2, "value": 2},
        {"_id": 3, "key": "x", "value": string_value},
    ]


def scaler(bounds: list[Any], expression: Any = "$value") -> dict[str, Any]:
    """A $minMaxScaler output over a range window with the given bounds."""
    return {"$minMaxScaler": {"input": expression}, "window": {"range": bounds}}


def in_order(outputs: list[tuple[str, dict[str, Any]]], reverse: bool) -> dict[str, Any]:
    """The outputs in declaration order, or reversed."""
    return dict(reversed(outputs)) if reverse else dict(outputs)


# Per frame ending at "unbounded": its bounds and the scaled values of the three numbers.
UNBOUNDED_END: dict[str, tuple[list[Any], list[Any]]] = {
    "0_to_unbounded": ([0, "unbounded"], [1.0, 1.0, 0]),
    "minus1_to_unbounded": ([-1, "unbounded"], [1.0, 1 / 3, 0.0]),
    "whole": (["unbounded", "unbounded"], [1.0, 1 / 3, 0.0]),
}
RUNNING_SUM = {"$sum": "$value", "window": {"range": ["unbounded", 0]}}
RUNNING_SUMS = [4, 6, 7]
# Per whole-partition sum: its window and its value (a documents window takes the string in).
PARTITION_SUMS: dict[str, tuple[dict[str, Any], int]] = {
    "range": ({"$sum": "$value", "window": WHOLE}, 6),
    "documents": ({"$sum": "$value", "window": {"documents": ["unbounded", "unbounded"]}}, 106),
}


def unbounded_end_rows(scaled: list[Any], with_sum: bool) -> list[dict[str, Any]]:
    """The rows of the three numbers: the scaled value and, with_sum, the running sum."""
    return [
        {"_id": i, "result": r, **({"running_sum": s} if with_sum else {})}
        for i, r, s in zip([1, 2, 3], scaled, RUNNING_SUMS)
    ]


@dataclass(frozen=True)
class ScalerSortByTest(BaseTestCase):
    """Documents, the outputs in declaration order and a $limit."""

    docs: list = field(default_factory=list)
    outputs: dict = field(default_factory=dict)
    limit: Optional[int] = None
