"""
Tests for the sortBy type check of a $setWindowFields time range window (with a unit).

A time range window needs every sortBy value to be a date. The check is made for each
document while the stage runs, on every frame shape, including the frames with no offset
and the "current" keyword forms, and it does not depend on the window operator. A value
of any other BSON type, a number of any numeric type (NaN and the infinities too), a
Timestamp or a missing field fails with TIME_RANGE_SORTBY_NOT_DATE_ERROR.

Unless stated, the documents are two dates one minute apart and a third document with
the wrong-typed (or missing) sortBy value, the unit is "minute" and the operator is $sum.
"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Any

import pytest
from bson import Decimal128, Int64, MaxKey, MinKey, Regex, Timestamp

from documentdb_tests.compatibility.tests.core.operator.window.utils.window_test_case import (
    run_window_operator,
)
from documentdb_tests.framework.assertions import assertFailureCode
from documentdb_tests.framework.error_codes import TIME_RANGE_SORTBY_NOT_DATE_ERROR
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_case import BaseTestCase
from documentdb_tests.framework.test_constants import (
    BSON_TYPE_SAMPLES,
    DECIMAL128_NAN,
    DECIMAL128_NEGATIVE_INFINITY,
    FLOAT_INFINITY,
    FLOAT_NAN,
    BsonType,
)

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
NOT_DATES: list[tuple[str, dict[str, Any]]] = [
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
    ("int", {"key": 5}),
    ("long", {"key": Int64(5)}),
    ("double", {"key": 5.5}),
    ("decimal128", {"key": Decimal128("5")}),
    ("double_nan", {"key": FLOAT_NAN}),
    ("decimal128_nan", {"key": DECIMAL128_NAN}),
    ("double_infinity", {"key": FLOAT_INFINITY}),
    ("decimal128_negative_infinity", {"key": DECIMAL128_NEGATIVE_INFINITY}),
]


def _two_dates_and(third: dict[str, Any], apart: timedelta = timedelta(minutes=1)) -> list[dict]:
    return [
        {"_id": 1, "key": DATE, "value": 1},
        {"_id": 2, "key": DATE + apart, "value": 2},
        {"_id": 3, "value": 4, **third},
    ]


@dataclass(frozen=True)
class TimeTypeErrorTest(BaseTestCase):
    """Documents, a time range window and the window operator."""

    docs: list = field(default_factory=list)
    bounds: list = field(default_factory=list)
    unit: str = "minute"
    operator: str = "$sum"
    expression: Any = "$value"


TIME_TYPE_ERROR_TESTS: list[TimeTypeErrorTest] = [
    # Property [Every Type, Every Frame]: each non-date is rejected on each frame shape.
    *[
        TimeTypeErrorTest(
            f"{name}_{frame}",
            docs=_two_dates_and(third),
            bounds=bounds,
            error_code=TIME_RANGE_SORTBY_NOT_DATE_ERROR,
            msg=f"a {name} sortBy is rejected by a time range window",
        )
        for name, third in NOT_DATES
        for frame, bounds in FRAMES.items()
    ],
    # Property [Current Keyword]: the "current" forms check the sortBy type too.
    *[
        TimeTypeErrorTest(
            f"missing_{frame}",
            docs=_two_dates_and({}),
            bounds=bounds,
            error_code=TIME_RANGE_SORTBY_NOT_DATE_ERROR,
            msg="a missing sortBy is rejected on a frame with the current keyword",
        )
        for frame, bounds in CURRENT_FRAMES.items()
    ],
    # Property [Timestamp Is Not A Date]: even at the same instant as a date.
    *[
        TimeTypeErrorTest(
            f"timestamp_at_date_instant_{frame}",
            docs=[
                {"_id": 1, "key": DATE, "value": 1},
                {"_id": 2, "key": Timestamp(int(DATE.timestamp()), 1), "value": 2},
            ],
            bounds=FRAMES[frame],
            error_code=TIME_RANGE_SORTBY_NOT_DATE_ERROR,
            msg="a Timestamp at the same instant as a date is not a date",
        )
        for frame in ["minus1_to_1", "unbounded_to_0", "0_to_0"]
    ],
    # Property [Single Document]: the one document of the collection is checked.
    TimeTypeErrorTest(
        "single_int_whole_day_unit",
        docs=[{"_id": 1, "key": 10, "value": 1}],
        bounds=["unbounded", "unbounded"],
        unit="day",
        error_code=TIME_RANGE_SORTBY_NOT_DATE_ERROR,
        msg="a single number sortBy is rejected by a whole-partition time range window",
    ),
    TimeTypeErrorTest(
        "single_missing_minus1_to_0_day_unit",
        docs=[{"_id": 1, "value": 1}],
        bounds=[-1, 0],
        unit="day",
        error_code=TIME_RANGE_SORTBY_NOT_DATE_ERROR,
        msg="a single document with no sortBy field is rejected by a time range window",
    ),
    # Property [Operator Kinds]: the check does not depend on the window operator.
    *[
        TimeTypeErrorTest(
            f"{op_name}_{name}_{frame}",
            docs=_two_dates_and(third, apart=timedelta(seconds=30)),
            bounds=FRAMES[frame],
            operator=operator,
            expression=expression,
            error_code=TIME_RANGE_SORTBY_NOT_DATE_ERROR,
            msg=f"{operator} over a time range window rejects a {name} sortBy",
        )
        for op_name, operator, expression in [
            ("push", "$push", "$value"),
            ("median", "$median", {"input": "$value", "method": "approximate"}),
        ]
        for name, third in NOT_DATES
        if name in ("missing", "null", "string")
        for frame in ["unbounded_to_0", "0_to_unbounded"]
    ],
]


@pytest.mark.parametrize("test", pytest_params(TIME_TYPE_ERROR_TESTS))
def test_range_sortby_time_type_errors(collection, test):
    """Test a time range window rejects a sortBy value that is not a date."""
    result = run_window_operator(
        collection,
        test.operator,
        test.docs,
        window={"range": test.bounds, "unit": test.unit},
        sort_by={"key": 1},
        partition_by=None,
        expression=test.expression,
    )
    assertFailureCode(result, test.error_code, msg=test.msg)
