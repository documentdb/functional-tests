"""
Tests for NaN and the infinities as sortBy values of a $setWindowFields numeric range window.

NaN, -Infinity and Infinity are numbers, so a numeric range window accepts them. NaN sorts
below every other number and equals NaN; an offset added to an infinity stays that
infinity, and an offset added to NaN stays NaN. So a bounded frame of a NaN document holds
only the NaN documents, and a bounded frame of an infinity holds only that infinity.

Each value set has six documents in sort order: two NaNs, -Infinity, one, two and a half
and Infinity. Document i has _id i and value 2^i, so the sum names the frame's documents;
members lists the frame's _ids and is compared as a set, since the two NaN documents tie.
"""

from dataclasses import dataclass, field
from typing import Any

import pytest
from bson import Decimal128, Int64

from documentdb_tests.framework.assertions import assertSuccess
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_case import BaseTestCase
from documentdb_tests.framework.test_constants import (
    DECIMAL128_INFINITY,
    DECIMAL128_NAN,
    DECIMAL128_NEGATIVE_INFINITY,
    DECIMAL128_TWO_AND_HALF,
    DOUBLE_TWO_AND_HALF,
    FLOAT_INFINITY,
    FLOAT_NAN,
    FLOAT_NEGATIVE_INFINITY,
)

# The sortBy values of documents 0 to 5, per value set.
VALUE_SETS: dict[str, list[Any]] = {
    "double": [
        FLOAT_NAN,
        FLOAT_NAN,
        FLOAT_NEGATIVE_INFINITY,
        1,
        DOUBLE_TWO_AND_HALF,
        FLOAT_INFINITY,
    ],
    "decimal": [
        DECIMAL128_NAN,
        DECIMAL128_NAN,
        DECIMAL128_NEGATIVE_INFINITY,
        Decimal128("1"),
        DECIMAL128_TWO_AND_HALF,
        DECIMAL128_INFINITY,
    ],
    "mixed": [
        DECIMAL128_NAN,
        FLOAT_NAN,
        FLOAT_NEGATIVE_INFINITY,
        Int64(1),
        DOUBLE_TWO_AND_HALF,
        DECIMAL128_INFINITY,
    ],
}
ALL = [0, 1, 2, 3, 4, 5]
# Per frame: its bounds and the _ids in the frame of documents 0 to 5 (the same for every set).
FRAMES: dict[str, tuple[list[Any], list[list[int]]]] = {
    "unbounded_to_0": (
        ["unbounded", 0],
        [[0, 1], [0, 1], [0, 1, 2], [0, 1, 2, 3], [0, 1, 2, 3, 4], ALL],
    ),
    "0_to_unbounded": (
        [0, "unbounded"],
        [ALL, ALL, [2, 3, 4, 5], [3, 4, 5], [4, 5], [5]],
    ),
    "whole": (["unbounded", "unbounded"], [ALL] * 6),
    "minus1_to_unbounded": (
        [-1, "unbounded"],
        [ALL, ALL, [2, 3, 4, 5], [3, 4, 5], [4, 5], [5]],
    ),
    "unbounded_to_1": (
        ["unbounded", 1],
        [[0, 1], [0, 1], [0, 1, 2], [0, 1, 2, 3], [0, 1, 2, 3, 4], ALL],
    ),
    "minus1_to_1": ([-1, 1], [[0, 1], [0, 1], [2], [3], [4], [5]]),
    "0_to_0": ([0, 0], [[0, 1], [0, 1], [2], [3], [4], [5]]),
    "minus2_5_to_minus1": ([-2.5, -1], [[0, 1], [0, 1], [2], [], [3], [5]]),
    "1_to_2": ([1, 2], [[0, 1], [0, 1], [2], [4], [], [5]]),
}


def _rows(members: list[list[int]]) -> list[dict[str, Any]]:
    return [
        {"_id": i, "sum": sum(2**j for j in frame), "members": frame}
        for i, frame in enumerate(members)
    ]


@dataclass(frozen=True)
class NonFiniteTest(BaseTestCase):
    """Sort keys of documents 0 to 5 and the range bounds."""

    keys: list = field(default_factory=list)
    bounds: list = field(default_factory=list)


NON_FINITE_TESTS: list[NonFiniteTest] = [
    # Property [Non-Finite Numbers]: NaN and the infinities are numbers in a range window.
    NonFiniteTest(
        f"{name}_{frame}",
        keys=keys,
        bounds=bounds,
        expected=_rows(members),
        msg=f"{name} NaN and infinities are numbers in range {bounds}",
    )
    for name, keys in VALUE_SETS.items()
    for frame, (bounds, members) in FRAMES.items()
]


@pytest.mark.parametrize("test", pytest_params(NON_FINITE_TESTS))
def test_range_sortby_non_finite_values(collection, test):
    """Test a numeric range window over NaN and infinite sortBy values."""
    collection.insert_many(
        [{"_id": i, "key": key, "value": 2**i} for i, key in enumerate(test.keys)]
    )
    window = {"range": test.bounds}
    result = execute_command(
        collection,
        {
            "aggregate": collection.name,
            "pipeline": [
                {
                    "$setWindowFields": {
                        "sortBy": {"key": 1},
                        "output": {
                            "sum": {"$sum": "$value", "window": window},
                            "members": {"$push": "$_id", "window": window},
                        },
                    }
                },
                {"$sort": {"_id": 1}},
                {"$project": {"sum": 1, "members": 1}},
            ],
            "cursor": {},
        },
    )
    assertSuccess(result, test.expected, msg=test.msg, ignore_order_in=["members"])
