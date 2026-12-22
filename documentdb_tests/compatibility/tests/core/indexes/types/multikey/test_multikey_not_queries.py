"""Tests for $not queries served by a multikey index.

Covers $not over $size, $gt, $all and $elemMatch operands through a hinted
index on an array field.
"""

import pytest

from documentdb_tests.compatibility.tests.core.indexes.commands.utils.index_test_case import (
    IndexQueryTestCase,
)
from documentdb_tests.framework.assertions import assertSuccess
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

pytestmark = pytest.mark.index

# Property [Not Over A Multikey Index On An Array Field]
NOT_OVER_A_MULTIKEY_INDEX_ON_AN_ARRAY_FIELD_TESTS: list[IndexQueryTestCase] = [
    IndexQueryTestCase(
        id="not_size_equal",
        indexes=({"key": {"fruit": 1}, "name": "not_index"},),
        doc=({"_id": 1, "fruit": ["fig", "lime"]},),
        filter={"fruit": {"$not": {"$size": 2}}},
        hint="not_index",
        expected=[],
        msg="Should match no document when the size matches",
    ),
    IndexQueryTestCase(
        id="not_size_other",
        indexes=({"key": {"fruit": 1}, "name": "not_index"},),
        doc=({"_id": 1, "fruit": ["fig", "lime"]},),
        filter={"fruit": {"$not": {"$size": 3}}},
        hint="not_index",
        expected=[{"_id": 1, "fruit": ["fig", "lime"]}],
        msg="Should match the document when the size differs",
    ),
    IndexQueryTestCase(
        id="not_gt_array_element",
        indexes=({"key": {"fruit": 1}, "name": "not_index"},),
        doc=({"_id": 1, "fruit": ["fig", "lime"]},),
        filter={"fruit": {"$not": {"$gt": "fig"}}},
        hint="not_index",
        expected=[],
        msg="Should match no document when an element is above the bound",
    ),
    IndexQueryTestCase(
        id="not_gt_no_array_element",
        indexes=({"key": {"fruit": 1}, "name": "not_index"},),
        doc=({"_id": 1, "fruit": ["fig", "lime"]},),
        filter={"fruit": {"$not": {"$gt": "pear"}}},
        hint="not_index",
        expected=[{"_id": 1, "fruit": ["fig", "lime"]}],
        msg="Should match the document when no element is above the bound",
    ),
    IndexQueryTestCase(
        id="not_all_present",
        indexes=({"key": {"fruit": 1}, "name": "not_index"},),
        doc=({"_id": 1, "fruit": ["fig", "lime"]},),
        filter={"fruit": {"$not": {"$all": ["fig", "lime"]}}},
        hint="not_index",
        expected=[],
        msg="Should match no document when all values are present",
    ),
    IndexQueryTestCase(
        id="not_all_absent",
        indexes=({"key": {"fruit": 1}, "name": "not_index"},),
        doc=({"_id": 1, "fruit": ["fig", "lime"]},),
        filter={"fruit": {"$not": {"$all": ["pear"]}}},
        hint="not_index",
        expected=[{"_id": 1, "fruit": ["fig", "lime"]}],
        msg="Should match the document when a value is absent",
    ),
    IndexQueryTestCase(
        id="not_elemmatch_one",
        indexes=({"key": {"fruit.kind": 1}, "name": "not_index"},),
        doc=(
            {"_id": 1, "fruit": [{"kind": "fig"}]},
            {"_id": 2, "fruit": [{"kind": "lime"}]},
        ),
        filter={"fruit": {"$not": {"$elemMatch": {"kind": "fig"}}}},
        hint="not_index",
        expected=[{"_id": 2, "fruit": [{"kind": "lime"}]}],
        msg="Should match arrays with no element of that kind",
    ),
    IndexQueryTestCase(
        id="not_elemmatch_none",
        indexes=({"key": {"fruit.kind": 1}, "name": "not_index"},),
        doc=(
            {"_id": 1, "fruit": [{"kind": "fig"}]},
            {"_id": 2, "fruit": [{"kind": "lime"}]},
        ),
        filter={"fruit": {"$not": {"$elemMatch": {"kind": "pear"}}}},
        hint="not_index",
        expected=[{"_id": 1, "fruit": [{"kind": "fig"}]}, {"_id": 2, "fruit": [{"kind": "lime"}]}],
        msg="Should match every document when no element has that kind",
    ),
]

ALL_TESTS = NOT_OVER_A_MULTIKEY_INDEX_ON_AN_ARRAY_FIELD_TESTS


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_multikey_not_queries(collection, test):
    """Verify $not results through the hinted index."""
    execute_command(collection, {"createIndexes": collection.name, "indexes": list(test.indexes)})
    collection.insert_many(list(test.doc))
    result = execute_command(
        collection,
        {"find": collection.name, "filter": test.filter, "hint": test.hint, "sort": {"_id": 1}},
    )
    assertSuccess(result, test.expected, msg=test.msg)
