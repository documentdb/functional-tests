"""
Tests for equal inputs of two types at max(X) of a $minMaxScaler frame.

Of equal inputs, the last in sortBy order takes part as max(X), and its type sets
the type of the result. These cases use frames whose lower bound is not
"unbounded". With max(X) the decimal128 5, x - min(X) divided by max(X) - min(X)
is a decimal128; with the int32 5 it is a double.
"""

from dataclasses import dataclass, field
from typing import Any

import pytest
from bson import Decimal128

from documentdb_tests.compatibility.tests.core.operator.window.minMaxScaler.utils.scaler import (
    RESULT_ONLY,
    docs_of,
    results,
)
from documentdb_tests.compatibility.tests.core.operator.window.utils.window_test_case import (
    run_window_operator,
)
from documentdb_tests.framework.assertions import assertSuccess
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_case import BaseTestCase

DEC5 = Decimal128("5")


@dataclass(frozen=True)
class TieTest(BaseTestCase):
    """Inputs in sort order, a frame, and the scaled input of each."""

    values: list = field(default_factory=list)
    window: Any = None


TIE_TESTS: list[TieTest] = [
    # Property [Last Equal Input Is Max]: [-3, 0] over 5, dec 5, 1, 3. Row 3: x = 1,
    # 0 / (dec 5 - 1) = dec 0. Row 4: (3 - 1) / (dec 5 - 1) = dec 0.5.
    TieTest(
        "decimal128_last",
        values=[5, DEC5, 1, 3],
        window={"documents": [-3, 0]},
        expected=results(0, 0, Decimal128("0"), Decimal128("0.5")),
        msg="the later decimal128 5 is max(X)",
    ),
    # [-3, 0] over dec 5, 5, 1, 3: the int32 5 is last, so (3 - 1) / (5 - 1) = 0.5.
    TieTest(
        "int32_last",
        values=[DEC5, 5, 1, 3],
        window={"documents": [-3, 0]},
        expected=results(0, 0, 0.0, 0.5),
        msg="the later int32 5 is max(X)",
    ),
    # The same frames as a range on _id 1 to 4.
    TieTest(
        "decimal128_last_range",
        values=[5, DEC5, 1, 3],
        window={"range": [-3, 0]},
        expected=results(0, 0, Decimal128("0"), Decimal128("0.5")),
        msg="the later decimal128 5 is max(X) in a range frame",
    ),
    # ["current", "unbounded"] over 1, 5, dec 5: row 1 holds both 5s; the decimal128 is
    # last, so 0 / (dec 5 - 1) = dec 0. Rows 2 and 3 are frames of equal inputs.
    TieTest(
        "decimal128_last_reverse_cumulative",
        values=[1, 5, DEC5],
        window={"documents": ["current", "unbounded"]},
        expected=results(Decimal128("0"), 0, 0),
        msg="the later decimal128 5 is max(X) in a frame from the current document",
    ),
]


@pytest.mark.parametrize("test", pytest_params(TIE_TESTS))
def test_minMaxScaler_max_ties(collection, test):
    """Test the last of equal inputs is max(X) in a frame whose head moves."""
    result = run_window_operator(
        collection,
        "$minMaxScaler",
        docs_of(test.values),
        window=test.window,
        sort_by={"_id": 1},
        partition_by=None,
        extra_stages=RESULT_ONLY,
        expression={"input": "$value"},
    )
    assertSuccess(result, test.expected, msg=test.msg)
