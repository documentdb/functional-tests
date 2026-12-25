"""
Tests for the sortBy of $linearFill.

The sort has exactly one key, and every x is a number or a date, all of one class in a
partition. A document with another x gives error 14, for a Timestamp or an ObjectId too.
Two documents of a partition never share an x (BSON equality: 1, 1.0, Int64(1) and
Decimal128("1") are equal, -0.0 equals 0.0, NaN equals NaN), also when their inputs are null.
"""

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

import pytest
from bson import Decimal128, Int64, MaxKey, MinKey, ObjectId, Regex, Timestamp

from documentdb_tests.compatibility.tests.core.operator.window.linearFill.utils.linear_fill import (
    aggregate_command,
    linear_fill_pipeline,
    linear_fill_stage,
    numbered,
    results,
    rows,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import (
    FAILED_TO_PARSE_ERROR,
    LINEAR_FILL_DUPLICATE_SORT_VALUE_ERROR,
    LINEAR_FILL_SORTBY_ONE_ELEMENT_ERROR,
    TYPE_MISMATCH_ERROR,
)
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_case import BaseTestCase
from documentdb_tests.framework.test_constants import (
    DOUBLE_NEGATIVE_ZERO,
    FLOAT_NAN,
)

DATE = datetime(2024, 1, 1, tzinfo=timezone.utc)

_XFAIL_MONGODB_TIMESTAMP_OBJECTID = pytest.mark.engine_xfail(
    engine="mongodb",
    reason="MongoDB 8.2 accepts a Timestamp or an ObjectId x and fails only when a null input "
    "sits between two points; the documented result is error 14 in every case",
    raises=AssertionError,
)


def run_pipeline(collection, docs: list[dict[str, Any]], pipeline: list[dict[str, Any]]) -> Any:
    """Insert the documents (if any) and run the pipeline."""
    if docs:
        collection.insert_many(docs)
    return execute_command(collection, aggregate_command(collection, pipeline))


def run_linear_fill(collection, docs: list[dict[str, Any]], **kwargs: Any) -> Any:
    """Insert the documents and run $linearFill over them (kwargs: see linear_fill_pipeline)."""
    collection.insert_many(docs)
    pipeline = linear_fill_pipeline(**kwargs)
    return execute_command(collection, aggregate_command(collection, pipeline))


@dataclass(frozen=True)
class SortTest(BaseTestCase):
    """Documents in the order the test lists them, the sortBy, and the partitionBy."""

    docs: list = field(default_factory=list)
    sort_by: Any = None
    partition_by: Any = None


# Property [Valid Keys]: one key of a number or a date, dotted too.
SORT_KEY_SUCCESS_TESTS: list[SortTest] = [
    SortTest(
        "dotted_path",
        docs=[
            {"_id": 1, "a": {"k": 1}, "v": 10},
            {"_id": 2, "a": {"k": 2}},
            {"_id": 3, "a": {"k": 3}, "v": 20},
        ],
        sort_by={"a.k": 1},
        expected=results(10, 15.0, 20),
        msg="a dotted sortBy path is a valid key",
    ),
    SortTest(
        "descending_sort",
        docs=numbered(10, None, 20),
        sort_by={"t": -1},
        expected=results(10, 15.0, 20),
        msg="the sort direction does not change the result of a document",
    ),
    SortTest(
        "descending_uneven_sort_values",
        docs=rows((1, 10), (2, None), (4, 40)),
        sort_by={"t": -1},
        expected=results(10, 20.0, 40),
        msg="a descending sort fills along x as an ascending one does",
    ),
    SortTest(
        "numbers_and_dates_in_two_partitions",
        docs=[
            {"_id": 1, "p": "A", "t": 1, "v": 10},
            {"_id": 2, "p": "A", "t": 2},
            {"_id": 3, "p": "A", "t": 3, "v": 20},
            {"_id": 4, "p": "B", "t": DATE, "v": 1},
            {"_id": 5, "p": "B", "t": datetime(2024, 1, 1, 0, 0, 0, 1000, tzinfo=timezone.utc)},
            {
                "_id": 6,
                "p": "B",
                "t": datetime(2024, 1, 1, 0, 0, 0, 2000, tzinfo=timezone.utc),
                "v": 3,
            },
        ],
        partition_by="$p",
        expected=results(10, 15.0, 20, 1, 2.0, 3),
        msg="a partition of numbers and a partition of dates are each computed alone",
    ),
    SortTest(
        "same_sort_value_in_two_partitions",
        docs=[
            {"_id": 1, "p": "A", "t": 1, "v": 1},
            {"_id": 2, "p": "B", "t": 1, "v": 2},
            {"_id": 3, "p": "A", "t": 2},
            {"_id": 4, "p": "B", "t": 2},
            {"_id": 5, "p": "A", "t": 3, "v": 3},
            {"_id": 6, "p": "B", "t": 3, "v": 6},
        ],
        partition_by="$p",
        expected=results(1, 2, 2.0, 4.0, 3, 6),
        msg="equal x in two partitions are not a repeat",
    ),
]


@pytest.mark.parametrize("test", pytest_params(SORT_KEY_SUCCESS_TESTS))
def test_linearFill_sort_key_valid(collection, test):
    """Test the sortBy keys $linearFill accepts."""
    result = run_linear_fill(
        collection, test.docs, sort_by=test.sort_by, partition_by=test.partition_by
    )
    assertResult(result, expected=test.expected, msg=test.msg)


# Property [Sort Value Type]: any x that is not a number or a date gives error 14.
SORT_VALUE_ERROR_TESTS: list[SortTest] = [
    SortTest(
        "null",
        docs=rows((1, 1), (None, None), (3, 3)),
        error_code=TYPE_MISMATCH_ERROR,
        msg="a null x is not a number or a date",
    ),
    SortTest(
        "missing_field",
        docs=[{"_id": 1, "v": 1}, {"_id": 2, "v": 2}],
        error_code=TYPE_MISMATCH_ERROR,
        msg="a missing x is not a number or a date",
    ),
    SortTest(
        "one_document_null",
        docs=rows((None, 1)),
        error_code=TYPE_MISMATCH_ERROR,
        msg="a null x fails with one document too",
    ),
    SortTest(
        "string",
        docs=rows(("a", 1), ("b", 2)),
        error_code=TYPE_MISMATCH_ERROR,
        msg="a string x is not a number or a date",
    ),
    SortTest(
        "bool",
        docs=rows((True, 1), (False, 2)),
        error_code=TYPE_MISMATCH_ERROR,
        msg="a boolean x is not a number or a date",
    ),
    SortTest(
        "array",
        docs=rows(([1], 1), ([2], 2)),
        error_code=TYPE_MISMATCH_ERROR,
        msg="an array x is not a number or a date",
    ),
    SortTest(
        "object",
        docs=rows(({"a": 1}, 1), ({"a": 2}, 2)),
        error_code=TYPE_MISMATCH_ERROR,
        msg="an object x is not a number or a date",
    ),
    SortTest(
        "regex",
        docs=rows((Regex("a"), 1), (Regex("b"), 2)),
        error_code=TYPE_MISMATCH_ERROR,
        msg="a regex x is not a number or a date",
    ),
    SortTest(
        "min_key",
        docs=rows((MinKey(), 1), (1, 2)),
        error_code=TYPE_MISMATCH_ERROR,
        msg="a MinKey x is not a number or a date",
    ),
    SortTest(
        "max_key",
        docs=rows((1, 1), (MaxKey(), 2)),
        error_code=TYPE_MISMATCH_ERROR,
        msg="a MaxKey x is not a number or a date",
    ),
    SortTest(
        "timestamp_with_null_between",
        docs=rows((Timestamp(1, 1), 1), (Timestamp(2, 1), None), (Timestamp(3, 1), 7)),
        error_code=TYPE_MISMATCH_ERROR,
        msg="a Timestamp x is not a number or a date",
    ),
    SortTest(
        "objectid_with_null_between",
        docs=rows(
            (ObjectId("000000000000000000000001"), 1),
            (ObjectId("000000000000000000000002"), None),
            (ObjectId("000000000000000000000003"), 7),
        ),
        error_code=TYPE_MISMATCH_ERROR,
        msg="an ObjectId x is not a number or a date",
    ),
    SortTest(
        "timestamp_without_null",
        docs=rows((Timestamp(1, 1), 1), (Timestamp(2, 1), 2)),
        error_code=TYPE_MISMATCH_ERROR,
        msg="a Timestamp x gives error 14 although no input is null",
        marks=(_XFAIL_MONGODB_TIMESTAMP_OBJECTID,),
    ),
    SortTest(
        "objectid_without_null",
        docs=rows(
            (ObjectId("000000000000000000000001"), 1), (ObjectId("000000000000000000000002"), 2)
        ),
        error_code=TYPE_MISMATCH_ERROR,
        msg="an ObjectId x gives error 14 although no input is null",
        marks=(_XFAIL_MONGODB_TIMESTAMP_OBJECTID,),
    ),
    SortTest(
        "timestamp_all_null",
        docs=rows((Timestamp(1, 1), None), (Timestamp(2, 1), None)),
        error_code=TYPE_MISMATCH_ERROR,
        msg="a Timestamp x gives error 14 when no input is a point",
        marks=(_XFAIL_MONGODB_TIMESTAMP_OBJECTID,),
    ),
    SortTest(
        "number_and_date_in_one_partition",
        docs=rows((1, 1), (DATE, 2)),
        error_code=TYPE_MISMATCH_ERROR,
        msg="numbers and dates in one partition give error 14",
    ),
    SortTest(
        "date_and_decimal_in_one_partition",
        docs=rows((DATE, 1), (Decimal128("5"), 2)),
        error_code=TYPE_MISMATCH_ERROR,
        msg="dates and decimal128 numbers in one partition give error 14",
    ),
    SortTest(
        "bad_x_in_one_partition_only",
        docs=[
            {"_id": 1, "p": "A", "t": 1, "v": 1},
            {"_id": 2, "p": "B", "t": "x", "v": 1},
        ],
        partition_by="$p",
        error_code=TYPE_MISMATCH_ERROR,
        msg="the query fails when one partition has a bad x",
    ),
]

# Property [Repeated Sort Value]: equal x in one partition gives error 6050106.
SORT_VALUE_REPEAT_TESTS: list[SortTest] = [
    SortTest(
        "equal_ints",
        docs=rows((1, 1), (1, 2)),
        error_code=LINEAR_FILL_DUPLICATE_SORT_VALUE_ERROR,
        msg="two equal x in one partition give error 6050106",
    ),
    SortTest(
        "equal_with_null_inputs",
        docs=rows((1, None), (1, None)),
        error_code=LINEAR_FILL_DUPLICATE_SORT_VALUE_ERROR,
        msg="two equal x with null inputs give error 6050106",
    ),
    SortTest(
        "equal_outside_the_gap",
        docs=rows((1, 1), (2, None), (3, 3), (3, 4)),
        error_code=LINEAR_FILL_DUPLICATE_SORT_VALUE_ERROR,
        msg="an equal pair after the last gap gives error 6050106",
    ),
    SortTest(
        "equal_in_leading_nulls",
        docs=rows((1, None), (1, None), (2, 2)),
        error_code=LINEAR_FILL_DUPLICATE_SORT_VALUE_ERROR,
        msg="an equal pair before the first point gives error 6050106",
    ),
    SortTest(
        "int_and_double",
        docs=rows((1, 1), (1.0, 2)),
        error_code=LINEAR_FILL_DUPLICATE_SORT_VALUE_ERROR,
        msg="int32 1 and double 1.0 are equal x",
    ),
    SortTest(
        "int_long_decimal",
        docs=rows((1, 1), (Int64(1), 2), (Decimal128("1"), 3)),
        error_code=LINEAR_FILL_DUPLICATE_SORT_VALUE_ERROR,
        msg="int32 1, int64 1 and decimal128 1 are equal x",
    ),
    SortTest(
        "negative_zero_and_zero",
        docs=rows((DOUBLE_NEGATIVE_ZERO, 1), (0.0, 2)),
        error_code=LINEAR_FILL_DUPLICATE_SORT_VALUE_ERROR,
        msg="-0.0 equals 0.0",
    ),
    SortTest(
        "nan_and_nan",
        docs=rows((FLOAT_NAN, 1), (FLOAT_NAN, 2)),
        error_code=LINEAR_FILL_DUPLICATE_SORT_VALUE_ERROR,
        msg="NaN equals NaN",
    ),
    SortTest(
        "equal_dates",
        docs=rows((DATE, 1), (DATE, 2)),
        error_code=LINEAR_FILL_DUPLICATE_SORT_VALUE_ERROR,
        msg="two equal dates give error 6050106",
    ),
    SortTest(
        "equal_in_second_partition",
        docs=[
            {"_id": 1, "p": "A", "t": 1, "v": 1},
            {"_id": 2, "p": "B", "t": 1, "v": 1},
            {"_id": 3, "p": "B", "t": 1, "v": 2},
        ],
        partition_by="$p",
        error_code=LINEAR_FILL_DUPLICATE_SORT_VALUE_ERROR,
        msg="the query fails when one partition repeats an x",
    ),
]


@pytest.mark.parametrize("test", pytest_params(SORT_VALUE_ERROR_TESTS + SORT_VALUE_REPEAT_TESTS))
def test_linearFill_sort_value_errors(collection, test):
    """Test the x values $linearFill rejects."""
    result = run_linear_fill(
        collection, test.docs, sort_by=test.sort_by, partition_by=test.partition_by
    )
    assertResult(result, error_code=test.error_code, msg=test.msg)


# Property [One Key]: no key, or two or more keys, give error 605001 at parse time.
SORT_ARITY_TESTS: list[SortTest] = [
    SortTest(
        "empty_sort_by",
        sort_by={},
        error_code=LINEAR_FILL_SORTBY_ONE_ELEMENT_ERROR,
        msg="an empty sortBy has no key",
    ),
    SortTest(
        "two_keys",
        sort_by={"t": 1, "_id": 1},
        error_code=LINEAR_FILL_SORTBY_ONE_ELEMENT_ERROR,
        msg="two sortBy keys are not allowed",
    ),
    SortTest(
        "three_keys",
        sort_by={"t": 1, "v": 1, "_id": -1},
        error_code=LINEAR_FILL_SORTBY_ONE_ELEMENT_ERROR,
        msg="three sortBy keys are not allowed",
    ),
]


@pytest.mark.parametrize("test", pytest_params(SORT_ARITY_TESTS))
def test_linearFill_sort_by_arity(collection, test):
    """Test $linearFill requires a sortBy with exactly one key."""
    result = run_linear_fill(collection, numbered(1, None, 3), sort_by=test.sort_by)
    assertResult(result, error_code=test.error_code, msg=test.msg)


def test_linearFill_sort_by_omitted(collection):
    """Test $linearFill without a sortBy gives the same error as an empty one."""
    collection.insert_many(numbered(1, None, 3))
    result = execute_command(
        collection,
        {
            "aggregate": collection.name,
            "pipeline": [{"$setWindowFields": {"output": {"result": {"$linearFill": "$v"}}}}],
            "cursor": {},
        },
    )
    assertResult(
        result,
        error_code=LINEAR_FILL_SORTBY_ONE_ELEMENT_ERROR,
        msg="a stage with no sortBy has no key",
    )


_XCRASH_MONGODB_META_SORT = pytest.mark.engine_xcrash(
    engine="mongodb",
    reason="MongoDB 8.2 accepts a $meta sortBy key, gives answers that change with the data, and "
    "can crash (segmentation fault) on it; later releases reject it; the documented "
    "result is error 9",
)


@_XCRASH_MONGODB_META_SORT
def test_linearFill_sort_by_meta(collection):
    """Test a $meta sortBy key is rejected: it has no field value to read."""
    collection.create_index([("s", "text")])
    docs = [{"_id": i, "t": i, "v": i, "s": "cat dog"} for i in (1, 2, 3)]
    stage = linear_fill_stage(sort_by={"score": {"$meta": "textScore"}})
    result = run_pipeline(collection, docs, [{"$match": {"$text": {"$search": "cat"}}}, stage])
    assertResult(
        result,
        error_code=FAILED_TO_PARSE_ERROR,
        msg="a $meta sortBy key gives error 9 at parse time",
    )
