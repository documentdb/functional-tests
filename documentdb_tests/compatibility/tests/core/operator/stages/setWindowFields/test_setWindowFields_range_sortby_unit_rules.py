"""
Tests for a numeric range output and a time range output in one $setWindowFields stage.

Each range window output checks the sortBy type by its own rule: an output with no unit
needs numbers, and an output with a unit needs dates, whatever the unit and the bounds.
So when both kinds of output are in one stage, numbers fail the time output's rule with
TIME_RANGE_SORTBY_NOT_DATE_ERROR and dates fail the numeric output's rule with
RANGE_DATE_SORTBY_NEEDS_UNIT_ERROR, in either output order and also when the
two outputs have frames of the same shape. Every document here fails exactly one rule.
"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Any, Optional

import pytest

from documentdb_tests.framework.assertions import assertFailureCode
from documentdb_tests.framework.error_codes import (
    RANGE_DATE_SORTBY_NEEDS_UNIT_ERROR,
    TIME_RANGE_SORTBY_NOT_DATE_ERROR,
)
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_case import BaseTestCase

DATE = datetime(2021, 1, 1, tzinfo=timezone.utc)
# Per sortBy value class: the documents' sortBy values and the error code they raise.
VALUES: dict[str, tuple[list[Any], int]] = {
    "date": ([DATE], RANGE_DATE_SORTBY_NEEDS_UNIT_ERROR),
    "number": ([5], TIME_RANGE_SORTBY_NOT_DATE_ERROR),
}


def _output(bounds: list[Any], unit: Optional[str] = None) -> dict[str, Any]:
    window: dict[str, Any] = {"range": bounds}
    if unit is not None:
        window["unit"] = unit
    return {"$sum": "$value", "window": window}


# Two outputs, each (name, spec), in their first declaration order.
TIME_AND_NUMERIC = [
    ("minute_sum", _output(["unbounded", 0], "minute")),
    ("numeric_sum", _output(["unbounded", 0])),
]
NUMERIC_AND_YEAR = [("numeric_sum", _output([-1, 1])), ("year_sum", _output([-1, 1], "year"))]


def _in_order(outputs: list[tuple[str, dict[str, Any]]], reverse: bool) -> dict[str, Any]:
    return dict(reversed(outputs)) if reverse else dict(outputs)


@dataclass(frozen=True)
class UnitRuleTest(BaseTestCase):
    """The sortBy values and the outputs in declaration order."""

    keys: list = field(default_factory=list)
    outputs: dict = field(default_factory=dict)


UNIT_RULE_TESTS: list[UnitRuleTest] = [
    # Property [Each Output Its Own Rule]: numbers fail only the time rule, dates the numeric one.
    UnitRuleTest(
        "numeric_then_year_over_numbers",
        keys=[1, 2],
        outputs={
            "numeric_sum": _output(["unbounded", 0]),
            "year_sum": _output(["unbounded", 0], "year"),
        },
        error_code=TIME_RANGE_SORTBY_NOT_DATE_ERROR,
        msg="numbers fail the year output's rule",
    ),
    UnitRuleTest(
        "year_then_numeric_over_dates",
        keys=[DATE, DATE + timedelta(minutes=1)],
        outputs={
            "year_sum": _output(["unbounded", 0], "year"),
            "numeric_sum": _output(["unbounded", 0]),
        },
        error_code=RANGE_DATE_SORTBY_NEEDS_UNIT_ERROR,
        msg="dates fail the numeric output's rule",
    ),
    # Property [Either Output Order]: a date fails the numeric rule whichever output is first.
    *[
        UnitRuleTest(
            f"{order}_over_one_date",
            keys=[DATE],
            outputs=_in_order(TIME_AND_NUMERIC, reverse=order == "numeric_first"),
            error_code=RANGE_DATE_SORTBY_NEEDS_UNIT_ERROR,
            msg=f"a date fails the numeric rule ({order})",
        )
        for order in ["time_first", "numeric_first"]
    ],
    # Property [Same Frame Shape]: numeric and year outputs over [-1, 1] keep their own rules.
    *[
        UnitRuleTest(
            f"{order}_{name}_minus1_to_1",
            keys=keys,
            outputs=_in_order(NUMERIC_AND_YEAR, reverse=order == "year_first"),
            error_code=code,
            msg=f"a {name} sortBy fails one rule of two outputs over [-1, 1] ({order})",
        )
        for name, (keys, code) in VALUES.items()
        for order in ["numeric_first", "year_first"]
    ],
]


@pytest.mark.parametrize("test", pytest_params(UNIT_RULE_TESTS))
def test_range_sortby_unit_rules(collection, test):
    """Test numeric and time range outputs in one stage each check their own sortBy rule."""
    collection.insert_many(
        [{"_id": i, "key": key, "value": 1} for i, key in enumerate(test.keys, start=1)]
    )
    result = execute_command(
        collection,
        {
            "aggregate": collection.name,
            "pipeline": [{"$setWindowFields": {"sortBy": {"key": 1}, "output": test.outputs}}],
            "cursor": {},
        },
    )
    assertFailureCode(result, test.error_code, msg=test.msg)
