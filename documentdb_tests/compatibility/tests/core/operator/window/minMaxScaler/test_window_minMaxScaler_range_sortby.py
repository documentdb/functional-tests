"""
Tests for $minMaxScaler over a range window next to a wrong-typed sortBy value.

$minMaxScaler checks the sortBy type of a range window like every range window operator:
a null sortBy, which sorts before the numbers, fails with
RANGE_SORTBY_NOT_NUMERIC_ERROR on every frame shape. A string sortBy, which sorts
after the numbers, is in no frame: a frame ending at "unbounded" stops at the last number,
and the scaler's argument is not evaluated for the string while the stage computes the
documents before it. So a $limit that stops before the string returns the scaled values
of the numbers. The documents delivered before the string without $limit are in
test_window_minMaxScaler_range_sortby_streamed.py. A documents window output in the same
stage takes the string in. A frame of one input scales to the int32 0.
"""

from typing import Any

import pytest

from documentdb_tests.compatibility.tests.core.operator.window.minMaxScaler.utils.range_sortby import (  # noqa: E501
    PARTITION_SUMS,
    RUNNING_SUM,
    THREE_THEN_STRING,
    UNBOUNDED_END,
    WHOLE,
    ScalerSortByTest,
    in_order,
    scaler,
    two_then_string,
    unbounded_end_rows,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import RANGE_SORTBY_NOT_NUMERIC_ERROR
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

# Two numbers, then a null sortBy (inserted last; it sorts first).
NULL_LAST = [
    {"_id": 1, "key": 1, "value": 1},
    {"_id": 2, "key": 2, "value": 2},
    {"_id": 3, "key": None, "value": 4},
]
NULL_FRAMES: dict[str, list[Any]] = {
    "unbounded_to_0": ["unbounded", 0],
    "0_to_0": [0, 0],
    "0_to_1": [0, 1],
    "minus1_to_1": [-1, 1],
}
# Per frame: its bounds and the first document's scaled value of 1 / value.
DIVIDE_FRAMES: dict[str, tuple[list[Any], Any]] = {
    "0_to_unbounded": ([0, "unbounded"], 0.0),
    "unbounded_to_0": (["unbounded", 0], 0),
    "0_to_0": ([0, 0], 0),
    "minus1_to_0": ([-1, 0], 0),
}
SECOND_OUTPUTS: dict[str, tuple[dict[str, Any], int]] = {
    "sum_whole": ({"$sum": "$value", "window": WHOLE}, 6),
    "rank": ({"$rank": {}}, 1),
}


SCALER_SORTBY_TESTS: list[ScalerSortByTest] = [
    # Property [Null SortBy]: a null sortBy fails $minMaxScaler on every frame shape.
    *[
        ScalerSortByTest(
            f"null_sortby_{frame}",
            docs=NULL_LAST,
            outputs={"result": scaler(bounds)},
            error_code=RANGE_SORTBY_NOT_NUMERIC_ERROR,
            msg=f"$minMaxScaler over range {bounds} rejects a null sortBy",
        )
        for frame, bounds in NULL_FRAMES.items()
    ],
    # Property [Frame Ends At The Numbers]: $limit 3 returns the three scaled numbers.
    *[
        ScalerSortByTest(
            f"unbounded_end_{frame}_limit_3",
            docs=THREE_THEN_STRING,
            outputs={"result": scaler(bounds)},
            limit=3,
            expected=unbounded_end_rows(scaled, with_sum=False),
            msg=f"$minMaxScaler over range {bounds} stops at the numbers",
        )
        for frame, (bounds, scaled) in UNBOUNDED_END.items()
    ],
    *[
        ScalerSortByTest(
            f"unbounded_end_{frame}_{order}_limit_3",
            docs=THREE_THEN_STRING,
            outputs=in_order(
                [("result", scaler(bounds)), ("running_sum", RUNNING_SUM)],
                reverse=order == "running_sum_first",
            ),
            limit=3,
            expected=unbounded_end_rows(scaled, with_sum=True),
            msg=f"$minMaxScaler over range {bounds} next to a running $sum ({order})",
        )
        for frame, (bounds, scaled) in UNBOUNDED_END.items()
        for order in ["scaler_first", "running_sum_first"]
    ],
    # Property [Whole-Partition Output Beside]: a range sum leaves the string out, a
    # documents sum takes it in; neither makes the stage check the string under $limit 1.
    *[
        ScalerSortByTest(
            f"read_ahead_{window}_partition_sum_{order}_limit_1",
            docs=two_then_string(100),
            outputs=in_order(
                [("result", scaler([0, "unbounded"])), ("partition_sum", spec)],
                reverse=order == "partition_sum_first",
            ),
            limit=1,
            expected=[{"_id": 1, "result": 1.0, "partition_sum": total}],
            msg=f"$minMaxScaler next to a {window} whole-partition $sum ({order})",
        )
        for window, (spec, total) in PARTITION_SUMS.items()
        for order in ["scaler_first", "partition_sum_first"]
    ],
    # Property [Argument Not Evaluated For The String]: 1 / value would divide by 0 there.
    *[
        ScalerSortByTest(
            f"divide_{frame}_with_{second}_limit_1",
            docs=two_then_string(0),
            outputs={
                "result": scaler(bounds, {"$divide": [1, "$value"]}),
                "other": other_spec,
            },
            limit=1,
            expected=[{"_id": 1, "result": scaled, "other": other_value}],
            msg=f"$minMaxScaler of 1 / value over range {bounds} next to {second}",
        )
        for frame, (bounds, scaled) in DIVIDE_FRAMES.items()
        for second, (other_spec, other_value) in SECOND_OUTPUTS.items()
    ],
]


@pytest.mark.parametrize("test", pytest_params(SCALER_SORTBY_TESTS))
def test_minMaxScaler_range_sortby(collection, test):
    """Test $minMaxScaler over a range window next to a wrong-typed sortBy value."""
    collection.insert_many(test.docs)
    pipeline = [{"$setWindowFields": {"sortBy": {"key": 1}, "output": test.outputs}}]
    if test.limit is not None:
        pipeline.append({"$limit": test.limit})
    pipeline.append({"$project": {name: 1 for name in test.outputs}})
    result = execute_command(
        collection, {"aggregate": collection.name, "pipeline": pipeline, "cursor": {}}
    )
    assertResult(result, expected=test.expected, error_code=test.error_code, msg=test.msg)
