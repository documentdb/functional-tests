"""
Tests for $integral points with the same x.

Equal x is not an error: the width between such points is 0. The points of equal x
keep the order of the stage's sort, and where the sort leaves them in no order, any
order can give the result. So each case reads the order the stage used (a $push of
y over the same frame) and checks the result against that order: the y of the last
tie meets the next point.
"""

import pytest

from documentdb_tests.compatibility.tests.core.operator.window.integral.utils.exact import (
    double_area,
    rounded_exact_sum,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command


def _integral_of_order(xs_of, ys):
    """The expected result for the y values `ys` in the stage's order, each x from `xs_of`."""
    points = [(xs_of[y], y) for y in ys]
    if len(points) == 1:
        return 0
    return rounded_exact_sum(
        [double_area(*points[i - 1], *points[i]) for i in range(1, len(points))]
    )


def _consistent_with_order(xs_of):
    """A transform: each row becomes True when its result is the expected result for its order."""

    def transform(rows):
        return [
            {"consistent": row["result"] == _integral_of_order(xs_of, row["order"])} for row in rows
        ]

    return transform


# (x, y): two ties at x 1 and two at x 3; y values are unique, so the $push names the order.
TIE_POINTS = [(1, 10), (1, 20), (2, 30), (3, 40), (3, 50), (4, 60)]


@pytest.mark.parametrize(
    "window",
    [
        pytest.param({"documents": ["unbounded", "unbounded"]}, id="whole_partition"),
        pytest.param({"documents": ["unbounded", "current"]}, id="growing"),
        pytest.param({"documents": [-2, 0]}, id="sliding"),
    ],
)
def test_integral_ties_follow_stage_order(collection, window):
    """Test equal x gives no error, and the result matches the order of the ties the stage used."""
    collection.insert_many([{"_id": i + 1, "x": x, "y": y} for i, (x, y) in enumerate(TIE_POINTS)])
    xs_of = {y: x for x, y in TIE_POINTS}
    result = execute_command(
        collection,
        {
            "aggregate": collection.name,
            "pipeline": [
                {
                    "$setWindowFields": {
                        "sortBy": {"x": 1},
                        "output": {
                            "result": {"$integral": {"input": "$y"}, "window": window},
                            "order": {"$push": "$y", "window": window},
                        },
                    }
                },
                {"$sort": {"_id": 1}},
                {"$project": {"_id": 0, "result": 1, "order": 1}},
            ],
            "cursor": {},
        },
    )
    assertResult(
        result,
        expected=[{"consistent": True}] * len(TIE_POINTS),
        msg="each result is the expected result for the order the stage gave its ties",
        transform=_consistent_with_order(xs_of),
    )
