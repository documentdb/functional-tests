"""
Tests for the documents $minMaxScaler delivers before a wrong-typed range window sortBy value.

A string sortBy, which sorts after the numbers, is in no frame of a range window, and the
stage fails with RANGE_SORTBY_NOT_NUMERIC_ERROR when processing reaches it. Each case
reads the cursor with batchSize 1 and getMore until the error
(stages/setWindowFields/utils/cursor_batches.py), and checks the delivered documents and
the error code together: the documents before the string are delivered, one per batch,
with the values a $limit that stops before the string returns. A documents window output
in the same stage takes the string in. A frame of one input scales to the int32 0.
"""

import pytest

from documentdb_tests.compatibility.tests.core.operator.stages.setWindowFields.utils.cursor_batches import (  # noqa: E501
    read_batches,
)
from documentdb_tests.compatibility.tests.core.operator.window.minMaxScaler.utils.range_sortby import (  # noqa: E501
    PARTITION_SUMS,
    RUNNING_SUM,
    THREE_THEN_STRING,
    UNBOUNDED_END,
    ScalerSortByTest,
    in_order,
    scaler,
    two_then_string,
    unbounded_end_rows,
)
from documentdb_tests.framework.assertions import assertSuccess
from documentdb_tests.framework.error_codes import RANGE_SORTBY_NOT_NUMERIC_ERROR
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

ROWS_BEFORE_ERROR_TESTS: list[ScalerSortByTest] = [
    # Property [Rows Before The Error]: the numbers are delivered, then the stage fails.
    *[
        ScalerSortByTest(
            f"unbounded_end_{frame}_batch1",
            docs=THREE_THEN_STRING,
            outputs={"result": scaler(bounds)},
            expected={
                "rows": unbounded_end_rows(scaled, with_sum=False),
                "error_code": RANGE_SORTBY_NOT_NUMERIC_ERROR,
            },
            msg=f"$minMaxScaler over range {bounds} delivers the numbers, then fails",
        )
        for frame, (bounds, scaled) in UNBOUNDED_END.items()
    ],
    *[
        ScalerSortByTest(
            f"unbounded_end_{frame}_{order}_batch1",
            docs=THREE_THEN_STRING,
            outputs=in_order(
                [("result", scaler(bounds)), ("running_sum", RUNNING_SUM)],
                reverse=order == "running_sum_first",
            ),
            expected={
                "rows": unbounded_end_rows(scaled, with_sum=True),
                "error_code": RANGE_SORTBY_NOT_NUMERIC_ERROR,
            },
            msg=f"$minMaxScaler over range {bounds} and a running $sum ({order}), then fails",
        )
        for frame, (bounds, scaled) in UNBOUNDED_END.items()
        for order in ["scaler_first", "running_sum_first"]
    ],
    *[
        ScalerSortByTest(
            f"read_ahead_{window}_partition_sum_{order}_batch1",
            docs=two_then_string(100),
            outputs=in_order(
                [("result", scaler([0, "unbounded"])), ("partition_sum", spec)],
                reverse=order == "partition_sum_first",
            ),
            expected={
                "rows": [
                    {"_id": 1, "result": 1.0, "partition_sum": total},
                    {"_id": 2, "result": 0, "partition_sum": total},
                ],
                "error_code": RANGE_SORTBY_NOT_NUMERIC_ERROR,
            },
            msg=f"$minMaxScaler next to a {window} whole-partition $sum ({order}), then fails",
        )
        for window, (spec, total) in PARTITION_SUMS.items()
        for order in ["scaler_first", "partition_sum_first"]
    ],
]


@pytest.mark.parametrize("test", pytest_params(ROWS_BEFORE_ERROR_TESTS))
def test_minMaxScaler_range_sortby_rows_before_error(collection, test):
    """Test $minMaxScaler delivers the documents before a string sortBy, then fails."""
    collection.insert_many(test.docs)
    pipeline = [
        {"$setWindowFields": {"sortBy": {"key": 1}, "output": test.outputs}},
        {"$project": {name: 1 for name in test.outputs}},
    ]
    reply = execute_command(
        collection,
        {"aggregate": collection.name, "pipeline": pipeline, "cursor": {"batchSize": 1}},
    )
    assertSuccess(read_batches(collection, reply, 1), test.expected, raw_res=True, msg=test.msg)
