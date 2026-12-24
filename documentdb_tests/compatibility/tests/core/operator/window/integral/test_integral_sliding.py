"""
Tests for $integral in frames whose head moves.

Once an area leaves the frame, its type, a NaN or an Infinity no longer sets the
result, and a frame left with one point gives int32 0 again.
"""

import pytest
from bson import Decimal128

from documentdb_tests.compatibility.tests.core.operator.window.integral.utils.integral import (
    IntegralCase,
    integral_command,
    results,
)
from documentdb_tests.framework.assertions import assertResult, mark_nan_types
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_constants import FLOAT_INFINITY, FLOAT_NAN

PREVIOUS = {"documents": [-1, 0]}


def _ys(*values):
    return [(i, v) for i, v in enumerate(values)]


SLIDING_TESTS: list[IntegralCase] = [
    IntegralCase(
        "decimal_type_leaves",
        points=[(0, Decimal128("1")), (1, 2), (2, 2)],
        window=PREVIOUS,
        expected=results(0, Decimal128("1.5"), 2.0),
        msg="once the decimal128 area leaves, the result is a double",
    ),
    IntegralCase(
        "nan_leaves",
        points=_ys(FLOAT_NAN, 1, 1, 1),
        window=PREVIOUS,
        expected=results(FLOAT_NAN, FLOAT_NAN, 1.0, 1.0),
        msg="once the NaN area leaves, the result is finite; a frame of the NaN point alone is NaN",
    ),
    IntegralCase(
        "infinity_leaves",
        points=_ys(1, FLOAT_INFINITY, 1, 1),
        window=PREVIOUS,
        expected=results(0, FLOAT_INFINITY, FLOAT_INFINITY, 1.0),
        msg="once the infinite area leaves, the result is finite",
    ),
    # The frame shrinks to one point at the end of the partition: int32 0 again.
    IntegralCase(
        "shrinks_to_one_point",
        points=_ys(1, 3, 5),
        window={"documents": [0, 1]},
        expected=results(2.0, 4.0, 0),
        msg="a frame of one point after its areas left",
    ),
    IntegralCase(
        "following_frame",
        points=_ys(1, 3, 5, 7),
        window={"documents": [1, 2]},
        expected=results(4.0, 6.0, 0, None),
        msg="a frame after the current document slides too",
    ),
]


@pytest.mark.parametrize("test", pytest_params(SLIDING_TESTS))
def test_integral_sliding(collection, test):
    """Test $integral in frames whose head moves."""
    result = execute_command(collection, integral_command(collection, test))
    assertResult(
        result, expected=mark_nan_types(test.expected), msg=test.msg, transform=mark_nan_types
    )
