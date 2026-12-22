"""Tests the count command over compound index bounds: a prefix equality or range, and a prefix
equality with a range on the second column, on ascending and mixed-direction indexes."""

import pytest

from documentdb_tests.compatibility.tests.core.indexes.commands.utils.index_test_case import (
    IndexQueryTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

pytestmark = pytest.mark.index


_DOCS_1 = (
    {"_id": 1, "a": 1, "b": 5},
    {"_id": 2, "a": 2, "b": 4},
    {"_id": 3, "a": 2, "b": 6},
    {"_id": 4, "a": 3, "b": 7},
)

_INDEXES_1 = ({"key": {"a": 1, "b": 1}, "name": "ab"},)

_INDEXES_2 = ({"key": {"a": 1, "b": -1}, "name": "ab_d"},)


# Property [Count Over Compound Index Bounds]: count returns the number of matching documents for
# each bound shape of a compound index.
COUNT_OVER_COMPOUND_INDEX_BOUNDS_TESTS: list[IndexQueryTestCase] = [
    IndexQueryTestCase(
        id="count_compound_ascending_eq_low",
        indexes=_INDEXES_1,
        doc=_DOCS_1,
        command_options={"count": True},
        filter={"a": 1},
        expected={"n": 1, "ok": 1.0},
        msg="Should count the documents matching the prefix equality and the range",
    ),
    IndexQueryTestCase(
        id="count_compound_ascending_eq_mid",
        indexes=_INDEXES_1,
        doc=_DOCS_1,
        command_options={"count": True},
        filter={"a": 2},
        expected={"n": 2, "ok": 1.0},
        msg="Should count the documents matching the prefix equality and the range",
    ),
    IndexQueryTestCase(
        id="count_compound_ascending_gt",
        indexes=_INDEXES_1,
        doc=_DOCS_1,
        command_options={"count": True},
        filter={"a": {"$gt": 2}},
        expected={"n": 1, "ok": 1.0},
        msg="Should count the documents matching the prefix equality and the range",
    ),
    IndexQueryTestCase(
        id="count_compound_ascending_lt",
        indexes=_INDEXES_1,
        doc=_DOCS_1,
        command_options={"count": True},
        filter={"a": {"$lt": 2}},
        expected={"n": 1, "ok": 1.0},
        msg="Should count the documents matching the prefix equality and the range",
    ),
    IndexQueryTestCase(
        id="count_compound_ascending_eq_and_gt",
        indexes=_INDEXES_1,
        doc=_DOCS_1,
        command_options={"count": True},
        filter={"a": 2, "b": {"$gt": 0}},
        expected={"n": 2, "ok": 1.0},
        msg="Should count the documents matching the prefix equality and the range",
    ),
    IndexQueryTestCase(
        id="count_compound_ascending_eq_and_lt",
        indexes=_INDEXES_1,
        doc=_DOCS_1,
        command_options={"count": True},
        filter={"a": 2, "b": {"$lt": 6}},
        expected={"n": 1, "ok": 1.0},
        msg="Should count the documents matching the prefix equality and the range",
    ),
    IndexQueryTestCase(
        id="count_compound_ascending_low_eq_and_lt",
        indexes=_INDEXES_1,
        doc=_DOCS_1,
        command_options={"count": True},
        filter={"a": 1, "b": {"$lt": 6}},
        expected={"n": 1, "ok": 1.0},
        msg="Should count the documents matching the prefix equality and the range",
    ),
    IndexQueryTestCase(
        id="count_compound_mixed_direction_gt",
        indexes=_INDEXES_2,
        doc=_DOCS_1,
        command_options={"count": True},
        filter={"a": {"$gt": 2}},
        expected={"n": 1, "ok": 1.0},
        msg="Should count the documents matching the prefix equality and the range",
    ),
    IndexQueryTestCase(
        id="count_compound_mixed_direction_lt",
        indexes=_INDEXES_2,
        doc=_DOCS_1,
        command_options={"count": True},
        filter={"a": {"$lt": 2}},
        expected={"n": 1, "ok": 1.0},
        msg="Should count the documents matching the prefix equality and the range",
    ),
    IndexQueryTestCase(
        id="count_compound_mixed_direction_eq_and_gt",
        indexes=_INDEXES_2,
        doc=_DOCS_1,
        command_options={"count": True},
        filter={"a": 2, "b": {"$gt": 0}},
        expected={"n": 2, "ok": 1.0},
        msg="Should count the documents matching the prefix equality and the range",
    ),
    IndexQueryTestCase(
        id="count_compound_mixed_direction_eq_and_lt",
        indexes=_INDEXES_2,
        doc=_DOCS_1,
        command_options={"count": True},
        filter={"a": 2, "b": {"$lt": 6}},
        expected={"n": 1, "ok": 1.0},
        msg="Should count the documents matching the prefix equality and the range",
    ),
    IndexQueryTestCase(
        id="count_compound_mixed_direction_low_eq_and_lt",
        indexes=_INDEXES_2,
        doc=_DOCS_1,
        command_options={"count": True},
        filter={"a": 1, "b": {"$lt": 6}},
        expected={"n": 1, "ok": 1.0},
        msg="Should count the documents matching the prefix equality and the range",
    ),
]

ALL_TESTS = COUNT_OVER_COMPOUND_INDEX_BOUNDS_TESTS


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_compound_count_bounds(collection, test):
    """Test count results over compound index bounds."""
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
