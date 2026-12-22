"""Tests the count command over single-field index bounds: many $in values, type-bracketed ranges
and a descending index."""

from datetime import datetime, timezone

import pytest

from documentdb_tests.compatibility.tests.core.indexes.commands.utils.index_test_case import (
    IndexQueryTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

pytestmark = pytest.mark.index


_INDEXES_1 = ({"key": {"a": 1}, "name": "a_1"},)

_DOCS_1 = (
    {"_id": 1, "a": 4},
    {"_id": 2, "a": 5},
    {"_id": 3, "a": 6},
)

_INDEXES_2 = ({"key": {"a": -1}, "name": "a_d"},)


# Property [Count Over Index Bounds]: count returns the number of matching documents whatever
# bounds the index scan uses.
COUNT_OVER_INDEX_BOUNDS_TESTS: list[IndexQueryTestCase] = [
    IndexQueryTestCase(
        id="count_in_many_values",
        indexes=_INDEXES_1,
        doc=(
            {"_id": 1, "a": 0},
            {"_id": 2, "a": 50},
            {"_id": 10, "a": 0.25},
            {"_id": 11, "a": 1.25},
            {"_id": 12, "a": 2.25},
            {"_id": 13, "a": 3.25},
            {"_id": 14, "a": 4.25},
            {"_id": 15, "a": 5.25},
            {"_id": 16, "a": 6.25},
            {"_id": 17, "a": 7.25},
            {"_id": 18, "a": 8.25},
            {"_id": 19, "a": 9.25},
            {"_id": 20, "a": 10.25},
            {"_id": 21, "a": 11.25},
            {"_id": 22, "a": 12.25},
            {"_id": 23, "a": 13.25},
            {"_id": 24, "a": 14.25},
            {"_id": 25, "a": 15.25},
            {"_id": 26, "a": 16.25},
            {"_id": 27, "a": 17.25},
            {"_id": 28, "a": 18.25},
            {"_id": 29, "a": 19.25},
            {"_id": 30, "a": 20.25},
            {"_id": 31, "a": 21.25},
            {"_id": 32, "a": 22.25},
            {"_id": 33, "a": 23.25},
            {"_id": 34, "a": 24.25},
            {"_id": 35, "a": 25.25},
            {"_id": 36, "a": 26.25},
            {"_id": 37, "a": 27.25},
            {"_id": 38, "a": 28.25},
            {"_id": 39, "a": 29.25},
            {"_id": 40, "a": 30.25},
            {"_id": 41, "a": 31.25},
            {"_id": 42, "a": 32.25},
            {"_id": 43, "a": 33.25},
            {"_id": 44, "a": 34.25},
            {"_id": 45, "a": 35.25},
            {"_id": 46, "a": 36.25},
            {"_id": 47, "a": 37.25},
            {"_id": 48, "a": 38.25},
            {"_id": 49, "a": 39.25},
            {"_id": 50, "a": 40.25},
            {"_id": 51, "a": 41.25},
            {"_id": 52, "a": 42.25},
            {"_id": 53, "a": 43.25},
            {"_id": 54, "a": 44.25},
            {"_id": 55, "a": 45.25},
            {"_id": 56, "a": 46.25},
            {"_id": 57, "a": 47.25},
            {"_id": 58, "a": 48.25},
            {"_id": 59, "a": 49.25},
        ),
        command_options={"count": True},
        filter={
            "a": {
                "$in": [
                    0,
                    1,
                    2,
                    3,
                    4,
                    5,
                    6,
                    7,
                    8,
                    9,
                    10,
                    11,
                    12,
                    13,
                    14,
                    15,
                    16,
                    17,
                    18,
                    19,
                    20,
                    21,
                    22,
                    23,
                    24,
                    25,
                    26,
                    27,
                    28,
                    29,
                    30,
                    31,
                    32,
                    33,
                    34,
                    35,
                    36,
                    37,
                    38,
                    39,
                    40,
                    41,
                    42,
                    43,
                    44,
                    45,
                    46,
                    47,
                    48,
                    49,
                    50,
                ]
            }
        },
        expected={"n": 2, "ok": 1.0},
        msg="Should count only the two whole-number values among fractional ones",
    ),
    IndexQueryTestCase(
        id="count_type_bracket_string",
        indexes=_INDEXES_1,
        doc=(
            {"_id": 1, "a": "q"},
            {"_id": 2, "a": {}},
        ),
        command_options={"count": True},
        filter={"a": {"$gte": ""}},
        expected={"n": 1, "ok": 1.0},
        msg="Should count the string and not the object",
    ),
    IndexQueryTestCase(
        id="count_type_bracket_date",
        indexes=_INDEXES_1,
        doc=(
            {"_id": 1, "a": datetime(1970, 1, 1, tzinfo=timezone.utc)},
            {"_id": 2, "a": True},
        ),
        command_options={"count": True},
        filter={"a": {"$lte": datetime(1970, 1, 1, tzinfo=timezone.utc)}},
        expected={"n": 1, "ok": 1.0},
        msg="Should count the date and not the boolean",
    ),
    IndexQueryTestCase(
        id="count_descending_index_gt",
        indexes=_INDEXES_2,
        doc=_DOCS_1,
        command_options={"count": True},
        filter={"a": {"$gt": 5}},
        expected={"n": 1, "ok": 1.0},
        msg="Should count the value above the bound on a descending index",
    ),
    IndexQueryTestCase(
        id="count_descending_index_lt",
        indexes=_INDEXES_2,
        doc=_DOCS_1,
        command_options={"count": True},
        filter={"a": {"$lt": 5}},
        expected={"n": 1, "ok": 1.0},
        msg="Should count the value below the bound on a descending index",
    ),
    IndexQueryTestCase(
        id="count_descending_index_lte",
        indexes=_INDEXES_2,
        doc=_DOCS_1,
        command_options={"count": True},
        filter={"a": {"$lte": 5}},
        expected={"n": 2, "ok": 1.0},
        msg="Should count the values at or below the bound on a descending index",
    ),
    IndexQueryTestCase(
        id="count_descending_index_lt_upper",
        indexes=_INDEXES_2,
        doc=_DOCS_1,
        command_options={"count": True},
        filter={"a": {"$lt": 6}},
        expected={"n": 2, "ok": 1.0},
        msg="Should count the values below the top value on a descending index",
    ),
]

ALL_TESTS = COUNT_OVER_INDEX_BOUNDS_TESTS


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_single_count_bounds(collection, test):
    """Test count results over single-field index bounds."""
    collection.insert_many(list(test.doc))
    collection.database.command({"createIndexes": collection.name, "indexes": list(test.indexes)})
    cmd = {"count": collection.name, "query": test.filter}
    if test.hint is not None:
        cmd["hint"] = test.hint
    result = execute_command(collection, cmd)
    assertResult(
        result,
        expected=test.expected,
        error_code=test.error_code,
        msg=test.msg,
        raw_res=True,
    )
