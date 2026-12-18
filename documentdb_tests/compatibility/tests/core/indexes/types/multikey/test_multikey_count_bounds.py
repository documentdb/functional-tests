"""Tests the count command over multikey index bounds: ranges that different elements satisfy,
repeated array elements counted once, and two subfields of one array."""

import pytest

from documentdb_tests.compatibility.tests.core.indexes.commands.utils.index_test_case import (
    IndexQueryTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

pytestmark = pytest.mark.index


_INDEXES_1 = ({"key": {"a": 1}, "name": "a_1"},)

_DOCS_1 = ({"_id": 1, "a": ["p", "q", "p"], "b": "s"},)

_DOCS_2 = (
    {"_id": 1, "a": ["p", "q", "p"], "b": "s"},
    {"_id": 2, "a": ["p", "q", "p"], "b": "s"},
)

_INDEXES_2 = ({"key": {"a": 1, "b": 1}, "name": "ab"},)

_INDEXES_3 = ({"key": {"a.b": 1, "a.c": 1}, "name": "abc"},)


# Property [Count Over Multikey Index Bounds]: count counts each matching document once, whatever
# its array elements.
COUNT_OVER_MULTIKEY_INDEX_BOUNDS_TESTS: list[IndexQueryTestCase] = [
    IndexQueryTestCase(
        id="count_multikey_range",
        indexes=_INDEXES_1,
        doc=(
            {"_id": 1, "a": [3, 4]},
            {"_id": 2, "a": 11},
        ),
        command_options={"count": True},
        filter={"a": {"$gt": 2, "$lt": 6}},
        expected={"n": 1, "ok": 1.0},
        msg="Should count the array whose elements fall in the range",
    ),
    IndexQueryTestCase(
        id="count_multikey_range_inclusive",
        indexes=_INDEXES_1,
        doc=({"_id": 1, "a": [3, 4]},),
        command_options={"count": True},
        filter={"a": {"$gt": 2, "$lte": 4}},
        expected={"n": 1, "ok": 1.0},
        msg="Should count the array once",
    ),
    IndexQueryTestCase(
        id="count_multikey_duplicate_elements_one",
        indexes=_INDEXES_1,
        doc=_DOCS_1,
        command_options={"count": True},
        filter={"a": "p"},
        expected={"n": 1, "ok": 1.0},
        msg="Should count a document with a repeated element once",
    ),
    IndexQueryTestCase(
        id="count_multikey_duplicate_elements_two",
        indexes=_INDEXES_1,
        doc=_DOCS_2,
        command_options={"count": True},
        filter={"a": "p"},
        expected={"n": 2, "ok": 1.0},
        msg="Should count each document with a repeated element once",
    ),
    IndexQueryTestCase(
        id="count_multikey_duplicate_elements_compound_one",
        indexes=_INDEXES_2,
        doc=_DOCS_1,
        command_options={"count": True},
        filter={"a": "p", "b": "s"},
        expected={"n": 1, "ok": 1.0},
        msg="Should count the document once through the compound index",
    ),
    IndexQueryTestCase(
        id="count_multikey_duplicate_elements_compound_two",
        indexes=_INDEXES_2,
        doc=_DOCS_2,
        command_options={"count": True},
        filter={"a": "p", "b": "s"},
        expected={"n": 2, "ok": 1.0},
        msg="Should count each document once through the compound index",
    ),
    IndexQueryTestCase(
        id="count_multikey_duplicate_elements_compound_prefix",
        indexes=_INDEXES_2,
        doc=_DOCS_2,
        command_options={"count": True},
        filter={"a": "p"},
        expected={"n": 2, "ok": 1.0},
        msg="Should count each document once on the index prefix",
    ),
    IndexQueryTestCase(
        id="count_dotted_duplicate_elements",
        indexes=_INDEXES_3,
        doc=({"_id": 1, "a": [{"b": "u", "c": "w"}, {"b": "u", "c": "w"}]},),
        command_options={"count": True},
        filter={"a.b": "u", "a.c": "w"},
        expected={"n": 1, "ok": 1.0},
        msg="Should count a document with two identical elements once",
    ),
    IndexQueryTestCase(
        id="count_compound_array_no_same_element",
        indexes=_INDEXES_3,
        doc=({"_id": 1, "a": [{"b": 4, "c": 5}, {}]},),
        command_options={"count": True},
        filter={"a.b": 4, "a.c": 4},
        expected={"n": 0, "ok": 1.0},
        msg="Should count nothing when no element holds the second value",
    ),
]

ALL_TESTS = COUNT_OVER_MULTIKEY_INDEX_BOUNDS_TESTS


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_multikey_count_bounds(collection, test):
    """Test count results over multikey index bounds."""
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
