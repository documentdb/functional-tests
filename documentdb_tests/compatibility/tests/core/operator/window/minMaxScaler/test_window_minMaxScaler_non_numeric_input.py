"""
Tests for $minMaxScaler inputs that are not numbers.

Every document is in its own frame, so every input takes part, and an input that
is not an int32, int64, double or decimal128 fails the query. These cases use
frames whose lower bound is "unbounded"; the input sits among numbers, so it is
neither the first nor the only one.
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Any

import bson
import pytest
from bson import Binary, MaxKey, MinKey, ObjectId, Regex, Timestamp
from bson.raw_bson import RawBSONDocument

from documentdb_tests.compatibility.tests.core.operator.window.utils.window_test_case import (
    run_window_operator,
)
from documentdb_tests.framework.assertions import assertFailureCode
from documentdb_tests.framework.error_codes import MIN_MAX_SCALER_NON_NUMERIC_INPUT_ERROR
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_case import BaseTestCase

MISSING = object()


@dataclass(frozen=True)
class NonNumericTest(BaseTestCase):
    """A value that is not a number, placed between the inputs 1 and 3."""

    value: Any = None
    window: Any = None


UNDEFINED = object()


def _undefined_doc(_id: int) -> RawBSONDocument:
    """{_id: <_id>, value: undefined}: bson.encode does not write the deprecated type 0x06."""
    elements = bson.encode({"_id": _id})[4:-1] + b"\x06value\x00"
    return RawBSONDocument((4 + len(elements) + 1).to_bytes(4, "little") + elements + b"\x00")


def _docs(value: Any) -> list:
    if value is MISSING:
        middle: Any = {"_id": 2}
    elif value is UNDEFINED:
        middle = _undefined_doc(2)
    else:
        middle = {"_id": 2, "value": value}
    return [{"_id": 1, "value": 1}, middle, {"_id": 3, "value": 3}]


NON_NUMERIC_TESTS: list[NonNumericTest] = [
    # Property [Every Input Is A Number]: in the default frame, each kind of non-number.
    NonNumericTest(
        "null_default_frame",
        value=None,
        error_code=MIN_MAX_SCALER_NON_NUMERIC_INPUT_ERROR,
        msg="a null input fails the query",
    ),
    NonNumericTest(
        "missing_default_frame",
        value=MISSING,
        error_code=MIN_MAX_SCALER_NON_NUMERIC_INPUT_ERROR,
        msg="a missing input fails the query",
    ),
    NonNumericTest(
        "string_default_frame",
        value="5",
        error_code=MIN_MAX_SCALER_NON_NUMERIC_INPUT_ERROR,
        msg="a string input fails the query",
    ),
    NonNumericTest(
        "bool_default_frame",
        value=True,
        error_code=MIN_MAX_SCALER_NON_NUMERIC_INPUT_ERROR,
        msg="a bool input fails the query",
    ),
    NonNumericTest(
        "min_key_default_frame",
        value=MinKey(),
        error_code=MIN_MAX_SCALER_NON_NUMERIC_INPUT_ERROR,
        msg="a MinKey input fails the query",
    ),
    NonNumericTest(
        "max_key_default_frame",
        value=MaxKey(),
        error_code=MIN_MAX_SCALER_NON_NUMERIC_INPUT_ERROR,
        msg="a MaxKey input fails the query",
    ),
    NonNumericTest(
        "undefined_default_frame",
        value=UNDEFINED,
        error_code=MIN_MAX_SCALER_NON_NUMERIC_INPUT_ERROR,
        msg="an undefined input fails the query",
    ),
    NonNumericTest(
        "date_default_frame",
        value=datetime(2024, 1, 1),
        error_code=MIN_MAX_SCALER_NON_NUMERIC_INPUT_ERROR,
        msg="a date input fails the query",
    ),
    NonNumericTest(
        "array_default_frame",
        value=[2],
        error_code=MIN_MAX_SCALER_NON_NUMERIC_INPUT_ERROR,
        msg="a array input fails the query",
    ),
    NonNumericTest(
        "empty_array_default_frame",
        value=[],
        error_code=MIN_MAX_SCALER_NON_NUMERIC_INPUT_ERROR,
        msg="a empty array input fails the query",
    ),
    NonNumericTest(
        "object_default_frame",
        value={"v": 2},
        error_code=MIN_MAX_SCALER_NON_NUMERIC_INPUT_ERROR,
        msg="a object input fails the query",
    ),
    NonNumericTest(
        "object_id_default_frame",
        value=ObjectId("000000000000000000000000"),
        error_code=MIN_MAX_SCALER_NON_NUMERIC_INPUT_ERROR,
        msg="a object id input fails the query",
    ),
    NonNumericTest(
        "binary_default_frame",
        value=Binary(b"\x02"),
        error_code=MIN_MAX_SCALER_NON_NUMERIC_INPUT_ERROR,
        msg="a binary input fails the query",
    ),
    NonNumericTest(
        "regex_default_frame",
        value=Regex("^2"),
        error_code=MIN_MAX_SCALER_NON_NUMERIC_INPUT_ERROR,
        msg="a regex input fails the query",
    ),
    NonNumericTest(
        "timestamp_default_frame",
        value=Timestamp(2, 0),
        error_code=MIN_MAX_SCALER_NON_NUMERIC_INPUT_ERROR,
        msg="a timestamp input fails the query",
    ),
    # Property [Every Frame Kind]: frames whose lower bound is "unbounded".
    NonNumericTest(
        "null_cumulative",
        value=None,
        window={"documents": ["unbounded", "current"]},
        error_code=MIN_MAX_SCALER_NON_NUMERIC_INPUT_ERROR,
        msg="a null input fails in documents ['unbounded', 'current']",
    ),
    NonNumericTest(
        "null_whole",
        value=None,
        window={"documents": ["unbounded", "unbounded"]},
        error_code=MIN_MAX_SCALER_NON_NUMERIC_INPUT_ERROR,
        msg="a null input fails in documents ['unbounded', 'unbounded']",
    ),
    NonNumericTest(
        "null_to_next",
        value=None,
        window={"documents": ["unbounded", 1]},
        error_code=MIN_MAX_SCALER_NON_NUMERIC_INPUT_ERROR,
        msg="a null input fails in documents ['unbounded', 1]",
    ),
    NonNumericTest(
        "string_cumulative",
        value="5",
        window={"documents": ["unbounded", "current"]},
        error_code=MIN_MAX_SCALER_NON_NUMERIC_INPUT_ERROR,
        msg="a string input fails in documents ['unbounded', 'current']",
    ),
    NonNumericTest(
        "string_whole",
        value="5",
        window={"documents": ["unbounded", "unbounded"]},
        error_code=MIN_MAX_SCALER_NON_NUMERIC_INPUT_ERROR,
        msg="a string input fails in documents ['unbounded', 'unbounded']",
    ),
    NonNumericTest(
        "string_to_next",
        value="5",
        window={"documents": ["unbounded", 1]},
        error_code=MIN_MAX_SCALER_NON_NUMERIC_INPUT_ERROR,
        msg="a string input fails in documents ['unbounded', 1]",
    ),
    NonNumericTest(
        "array_cumulative",
        value=[2],
        window={"documents": ["unbounded", "current"]},
        error_code=MIN_MAX_SCALER_NON_NUMERIC_INPUT_ERROR,
        msg="a array input fails in documents ['unbounded', 'current']",
    ),
    NonNumericTest(
        "array_whole",
        value=[2],
        window={"documents": ["unbounded", "unbounded"]},
        error_code=MIN_MAX_SCALER_NON_NUMERIC_INPUT_ERROR,
        msg="a array input fails in documents ['unbounded', 'unbounded']",
    ),
    NonNumericTest(
        "array_to_next",
        value=[2],
        window={"documents": ["unbounded", 1]},
        error_code=MIN_MAX_SCALER_NON_NUMERIC_INPUT_ERROR,
        msg="a array input fails in documents ['unbounded', 1]",
    ),
]


@pytest.mark.parametrize("test", pytest_params(NON_NUMERIC_TESTS))
def test_minMaxScaler_non_numeric_input(collection, test):
    """Test $minMaxScaler fails a query with an input that is not a number."""
    result = run_window_operator(
        collection,
        "$minMaxScaler",
        _docs(test.value),
        window=test.window,
        partition_by=None,
        expression={"input": "$value"},
    )
    assertFailureCode(result, test.error_code, msg=test.msg)
