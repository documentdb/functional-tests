"""
Tests for the sortBy type check of a $setWindowFields numeric range window (no unit).

A numeric range window needs every sortBy value to be a number. The check is made for
each document while the stage runs, on every frame shape, including the frames with no
offset and the "current" keyword forms, and it does not depend on the window operator.
A value of any other BSON type, or a missing field, fails with
RANGE_SORTBY_NOT_NUMERIC_ERROR; a date fails with
RANGE_DATE_SORTBY_NEEDS_UNIT_ERROR, since a date needs a time unit.

Unless stated, the documents are two numbers and a third document with the wrong-typed
(or missing) sortBy value, and the operator is $sum.
"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Any

import pytest
from bson import MaxKey, MinKey, Regex, Timestamp

from documentdb_tests.compatibility.tests.core.operator.window.utils.window_test_case import (
    run_window_operator,
)
from documentdb_tests.framework.assertions import assertFailureCode
from documentdb_tests.framework.error_codes import (
    RANGE_DATE_SORTBY_NEEDS_UNIT_ERROR,
    RANGE_SORTBY_NOT_NUMERIC_ERROR,
)
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_case import BaseTestCase
from documentdb_tests.framework.test_constants import BSON_TYPE_SAMPLES, BsonType

DATE = datetime(2021, 1, 1, tzinfo=timezone.utc)
FRAMES: dict[str, list[Any]] = {
    "minus1_to_1": [-1, 1],
    "unbounded_to_0": ["unbounded", 0],
    "0_to_unbounded": [0, "unbounded"],
    "0_to_0": [0, 0],
    "whole": ["unbounded", "unbounded"],
}
CURRENT_FRAMES: dict[str, list[Any]] = {
    "unbounded_to_current": ["unbounded", "current"],
    "current_to_unbounded": ["current", "unbounded"],
    "current_to_current": ["current", "current"],
}
# The sortBy field of the third document, or {} where the field is missing.
NOT_NUMBERS: list[tuple[str, dict[str, Any]]] = [
    ("string", {"key": "x"}),
    ("object", {"key": {"a": 1}}),
    ("array", {"key": [1]}),
    ("empty_array", {"key": []}),
    ("bin_data", {"key": BSON_TYPE_SAMPLES[BsonType.BIN_DATA]}),
    ("object_id", {"key": BSON_TYPE_SAMPLES[BsonType.OBJECT_ID]}),
    ("bool", {"key": True}),
    ("timestamp", {"key": Timestamp(1, 1)}),
    ("regex", {"key": Regex("a")}),
    ("min_key", {"key": MinKey()}),
    ("max_key", {"key": MaxKey()}),
    ("javascript", {"key": BSON_TYPE_SAMPLES[BsonType.JAVASCRIPT]}),
    ("null", {"key": None}),
    ("missing", {}),
]


def _two_numbers_and(third: dict[str, Any]) -> list[dict[str, Any]]:
    return [
        {"_id": 1, "key": 1, "value": 1},
        {"_id": 2, "key": 2, "value": 2},
        {"_id": 3, "value": 4, **third},
    ]


@dataclass(frozen=True)
class NumericTypeErrorTest(BaseTestCase):
    """Documents, a numeric range window and the window operator."""

    docs: list = field(default_factory=list)
    bounds: list = field(default_factory=list)
    operator: str = "$sum"
    expression: Any = "$value"


NUMERIC_TYPE_ERROR_TESTS: list[NumericTypeErrorTest] = [
    # Property [Every Type, Every Frame]: each non-number is rejected on each frame shape.
    *[
        NumericTypeErrorTest(
            f"{name}_{frame}",
            docs=_two_numbers_and(third),
            bounds=bounds,
            error_code=RANGE_SORTBY_NOT_NUMERIC_ERROR,
            msg=f"a {name} sortBy is rejected by a numeric range window",
        )
        for name, third in NOT_NUMBERS
        for frame, bounds in FRAMES.items()
    ],
    *[
        NumericTypeErrorTest(
            f"date_{frame}",
            docs=_two_numbers_and({"key": DATE}),
            bounds=bounds,
            error_code=RANGE_DATE_SORTBY_NEEDS_UNIT_ERROR,
            msg="a date sortBy needs a unit in a range window",
        )
        for frame, bounds in FRAMES.items()
    ],
    # Property [Current Keyword]: the "current" forms check the sortBy type too.
    *[
        NumericTypeErrorTest(
            f"missing_{frame}",
            docs=_two_numbers_and({}),
            bounds=bounds,
            error_code=RANGE_SORTBY_NOT_NUMERIC_ERROR,
            msg="a missing sortBy is rejected on a frame with the current keyword",
        )
        for frame, bounds in CURRENT_FRAMES.items()
    ],
    # Property [Dates Only]: dates with no other type still need a unit.
    NumericTypeErrorTest(
        "dates_only_unbounded_to_0",
        docs=[
            {"_id": 1, "key": DATE, "value": 1},
            {"_id": 2, "key": DATE + timedelta(minutes=1), "value": 2},
        ],
        bounds=["unbounded", 0],
        error_code=RANGE_DATE_SORTBY_NEEDS_UNIT_ERROR,
        msg="clean dates are rejected by a range window with no unit",
    ),
    # Property [Single Document]: the one document of the collection is checked.
    NumericTypeErrorTest(
        "single_date_whole",
        docs=[{"_id": 1, "key": DATE, "value": 1}],
        bounds=["unbounded", "unbounded"],
        error_code=RANGE_DATE_SORTBY_NEEDS_UNIT_ERROR,
        msg="a single date sortBy is rejected by a whole-partition range window",
    ),
    NumericTypeErrorTest(
        "single_null_whole",
        docs=[{"_id": 1, "key": None, "value": 1}],
        bounds=["unbounded", "unbounded"],
        error_code=RANGE_SORTBY_NOT_NUMERIC_ERROR,
        msg="a single null sortBy is rejected by a whole-partition range window",
    ),
    # Property [Operator Kinds]: the check does not depend on the window operator.
    *[
        NumericTypeErrorTest(
            f"min_null_{frame}",
            docs=_two_numbers_and({"key": None}),
            bounds=FRAMES[frame],
            operator="$min",
            error_code=RANGE_SORTBY_NOT_NUMERIC_ERROR,
            msg="$min over a range window rejects a null sortBy",
        )
        for frame in ["unbounded_to_0", "0_to_0"]
    ],
    NumericTypeErrorTest(
        "min_of_missing_field_null_unbounded_to_0",
        docs=_two_numbers_and({"key": None}),
        bounds=["unbounded", 0],
        operator="$min",
        expression="$no_such_field",
        error_code=RANGE_SORTBY_NOT_NUMERIC_ERROR,
        msg="an output that is null for every document still checks the sortBy type",
    ),
    NumericTypeErrorTest(
        "push_missing_unbounded_to_0",
        docs=_two_numbers_and({}),
        bounds=["unbounded", 0],
        operator="$push",
        error_code=RANGE_SORTBY_NOT_NUMERIC_ERROR,
        msg="$push over a range window rejects a missing sortBy",
    ),
    NumericTypeErrorTest(
        "count_missing_unbounded_to_0",
        docs=_two_numbers_and({}),
        bounds=["unbounded", 0],
        operator="$count",
        expression={},
        error_code=RANGE_SORTBY_NOT_NUMERIC_ERROR,
        msg="$count over a range window rejects a missing sortBy",
    ),
]


@pytest.mark.parametrize("test", pytest_params(NUMERIC_TYPE_ERROR_TESTS))
def test_range_sortby_numeric_type_errors(collection, test):
    """Test a numeric range window rejects a sortBy value that is not a number."""
    result = run_window_operator(
        collection,
        test.operator,
        test.docs,
        window={"range": test.bounds},
        sort_by={"key": 1},
        partition_by=None,
        expression=test.expression,
    )
    assertFailureCode(result, test.error_code, msg=test.msg)
