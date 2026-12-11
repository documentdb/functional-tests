"""
Tests for $minMaxScaler over a frame of equal inputs.

When min(X) equals max(X) in the BSON order, the formula has no value, and the
result is the argument 'min' as written, with its value and its type. Without
'min', that is the int32 0. A frame of one document, a constant input, inputs of
equal value in different types, and a frame of NaN only are all such frames.
"""

from dataclasses import dataclass, field
from typing import Any

import pytest
from bson import Decimal128, Int64

from documentdb_tests.compatibility.tests.core.operator.window.minMaxScaler.utils.scaler import (
    RESULT_ONLY,
    docs_of,
    results,
)
from documentdb_tests.compatibility.tests.core.operator.window.utils.window_test_case import (
    run_window_operator,
)
from documentdb_tests.framework.assertions import assertSuccess, mark_nan_types
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_case import BaseTestCase
from documentdb_tests.framework.test_constants import (
    DECIMAL128_NAN,
    DOUBLE_NEGATIVE_ZERO,
    FLOAT_NAN,
    FLOAT_NEGATIVE_INFINITY,
)

CURRENT_ONLY = {"documents": [0, 0]}


@dataclass(frozen=True)
class EqualInputsTest(BaseTestCase):
    """Inputs in sort order, the operator's argument, a frame, and the results."""

    values: list = field(default_factory=list)
    spec: Any = None
    window: Any = None


def _bounds(lo: Any, hi: Any) -> dict:
    return {"input": "$value", "min": lo, "max": hi}


EQUAL_INPUTS_TESTS: list[EqualInputsTest] = [
    # Property [Default Min]: without 'min' the result is the int32 0.
    EqualInputsTest(
        "single_document",
        values=[4],
        expected=results(0),
        msg="a partition of one document gives the int32 0",
    ),
    EqualInputsTest(
        "all_equal",
        values=[7, 7, 7],
        expected=results(0, 0, 0),
        msg="equal inputs give the int32 0",
    ),
    EqualInputsTest(
        "constant_input",
        values=[1, 2, 3],
        spec={"input": 5},
        expected=results(0, 0, 0),
        msg="a constant input gives the int32 0",
    ),
    # int32 1, int64 1, double 1.0 and decimal128 1.0 are equal in the BSON order.
    EqualInputsTest(
        "equal_across_types",
        values=[1, Int64(1), 1.0, Decimal128("1.0")],
        expected=results(0, 0, 0, 0),
        msg="equal values of different types are a frame of equal inputs",
    ),
    EqualInputsTest(
        "nan_only",
        values=[FLOAT_NAN, FLOAT_NAN],
        expected=results(0, 0),
        msg="NaN equals NaN, so a frame of NaN only gives 'min'",
    ),
    EqualInputsTest(
        "double_and_decimal128_nan",
        values=[FLOAT_NAN, DECIMAL128_NAN],
        expected=results(0, 0),
        msg="double NaN equals decimal128 NaN",
    ),
    # Property [Min As Written]: the result keeps the value and the type of 'min'.
    EqualInputsTest(
        "min_int64",
        values=[1, 5],
        spec=_bounds(Int64(3), Int64(4)),
        window=CURRENT_ONLY,
        expected=results(Int64(3), Int64(3)),
        msg="an int64 'min' gives the int64",
    ),
    EqualInputsTest(
        "min_double",
        values=[1, 1.0],
        spec=_bounds(0.5, 1),
        expected=results(0.5, 0.5),
        msg="a double 'min' gives the double",
    ),
    EqualInputsTest(
        "min_decimal128_trailing_zero",
        values=[1, 5],
        spec=_bounds(Decimal128("2.50"), Decimal128("3")),
        window=CURRENT_ONLY,
        expected=results(Decimal128("2.50"), Decimal128("2.50")),
        msg="a decimal128 'min' keeps its trailing zero",
    ),
    EqualInputsTest(
        "min_negative_zero",
        values=[1, 5],
        spec=_bounds(DOUBLE_NEGATIVE_ZERO, 1.0),
        window=CURRENT_ONLY,
        expected=results(DOUBLE_NEGATIVE_ZERO, DOUBLE_NEGATIVE_ZERO),
        msg="a -0.0 'min' keeps its sign",
    ),
    EqualInputsTest(
        "min_nan",
        values=[5],
        spec=_bounds(FLOAT_NAN, 1),
        expected=results(FLOAT_NAN),
        msg="a NaN 'min' is the result as written",
    ),
    EqualInputsTest(
        "min_negative_infinity",
        values=[5],
        spec=_bounds(FLOAT_NEGATIVE_INFINITY, 1),
        expected=results(FLOAT_NEGATIVE_INFINITY),
        msg="a -Infinity 'min' is the result as written",
    ),
    # Property [Equal Frames Within A Partition]: sliding [-1, 0] over 3, 3, 5 gives
    # {3}, {3, 3} and then {3, 5}.
    EqualInputsTest(
        "equal_sliding_frame",
        values=[3, 3, 5],
        window={"documents": [-1, 0]},
        expected=results(0, 0, 1.0),
        msg="only the frames of equal inputs give 'min'",
    ),
]


@pytest.mark.parametrize("test", pytest_params(EQUAL_INPUTS_TESTS))
def test_minMaxScaler_equal_inputs(collection, test):
    """Test $minMaxScaler gives 'min' as written over a frame of equal inputs."""
    result = run_window_operator(
        collection,
        "$minMaxScaler",
        docs_of(test.values),
        window=test.window,
        partition_by=None,
        extra_stages=RESULT_ONLY,
        expression={"input": "$value"} if test.spec is None else test.spec,
    )
    assertSuccess(result, mark_nan_types(test.expected), msg=test.msg, transform=mark_nan_types)
