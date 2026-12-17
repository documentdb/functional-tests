"""Tests for $or queries whose branches use two single-field indexes.

Covers branches with not-equal, exclusion-list, $type and regex conditions,
two negation branches, a descending index, a compound-index branch, an outer
condition and a sorted union.
"""

import pytest

from documentdb_tests.compatibility.tests.core.indexes.commands.utils.index_test_case import (
    IndexQueryTestCase,
)
from documentdb_tests.compatibility.tests.core.indexes.utils.range_scan_data import (
    UNION_DOCS,
    find_command,
    sort_groups,
)
from documentdb_tests.framework.assertions import assertSuccess
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

pytestmark = pytest.mark.index


# Property [Index Union Branches]
INDEX_UNION_BRANCHES_TESTS: list[IndexQueryTestCase] = [
    IndexQueryTestCase(
        id="union_eq_branch_ne_branch",
        indexes=(
            {"key": {"a": 1}, "name": "a_1"},
            {"key": {"b": 1}, "name": "b_1"},
        ),
        doc=UNION_DOCS,
        filter={"$or": [{"a": {"$lt": 3}}, {"b": {"$ne": 4, "$gte": 35}}]},
        expected=[
            {"_id": 0},
            {"_id": 1},
            {"_id": 2},
            {"_id": 35},
            {"_id": 36},
            {"_id": 72},
            {"_id": 73},
            {"_id": 109},
            {"_id": 110},
            {"_id": 146},
            {"_id": 147},
            {"_id": 183},
            {"_id": 184},
            {"_id": 220},
            {"_id": 221},
            {"_id": 257},
            {"_id": 258},
            {"_id": 294},
            {"_id": 295},
            {"_id": 331},
            {"_id": 332},
            {"_id": 368},
            {"_id": 369},
            {"_id": 405},
            {"_id": 406},
            {"_id": 442},
            {"_id": 443},
            {"_id": 479},
            {"_id": 480},
            {"_id": 516},
            {"_id": 517},
            {"_id": 553},
            {"_id": 554},
            {"_id": 590},
            {"_id": 591},
        ],
        msg=(
            "Should return the union of a range branch and a not-equal branch on " "another index"
        ),
    ),
    IndexQueryTestCase(
        id="union_eq_branch_nin_branch",
        indexes=(
            {"key": {"a": 1}, "name": "a_1"},
            {"key": {"b": 1}, "name": "b_1"},
        ),
        doc=UNION_DOCS,
        filter={"$or": [{"a": 10}, {"b": {"$nin": [33, 34], "$gt": 32}}]},
        expected=[
            {"_id": 10},
            {"_id": 35},
            {"_id": 36},
            {"_id": 72},
            {"_id": 73},
            {"_id": 109},
            {"_id": 110},
            {"_id": 146},
            {"_id": 147},
            {"_id": 183},
            {"_id": 184},
            {"_id": 220},
            {"_id": 221},
            {"_id": 257},
            {"_id": 258},
            {"_id": 294},
            {"_id": 295},
            {"_id": 331},
            {"_id": 332},
            {"_id": 368},
            {"_id": 369},
            {"_id": 405},
            {"_id": 406},
            {"_id": 442},
            {"_id": 443},
            {"_id": 479},
            {"_id": 480},
            {"_id": 516},
            {"_id": 517},
            {"_id": 553},
            {"_id": 554},
            {"_id": 590},
            {"_id": 591},
        ],
        msg=("Should return the union of an equality branch and an exclusion-list " "branch"),
    ),
    IndexQueryTestCase(
        id="union_eq_branch_type_branch",
        indexes=(
            {"key": {"a": 1}, "name": "a_1"},
            {"key": {"b": 1}, "name": "b_1"},
        ),
        doc=UNION_DOCS,
        filter={"$or": [{"a": 10}, {"b": {"$type": "string"}}]},
        expected=[
            {"_id": 5},
            {"_id": 10},
            {"_id": 102},
            {"_id": 199},
            {"_id": 296},
            {"_id": 393},
            {"_id": 490},
            {"_id": 587},
        ],
        msg="Should return the union of an equality branch and a type branch",
    ),
    IndexQueryTestCase(
        id="union_eq_branch_regex_branch",
        indexes=(
            {"key": {"a": 1}, "name": "a_1"},
            {"key": {"b": 1}, "name": "b_1"},
        ),
        doc=UNION_DOCS,
        filter={"$or": [{"a": 10}, {"b": {"$regex": "^tag1"}}]},
        expected=[{"_id": 10}, {"_id": 102}, {"_id": 199}],
        msg="Should return the union of an equality branch and a prefix branch",
    ),
    IndexQueryTestCase(
        id="union_type_maxkey_branch",
        indexes=(
            {"key": {"a": 1}, "name": "a_1"},
            {"key": {"b": 1}, "name": "b_1"},
        ),
        doc=UNION_DOCS,
        filter={"$or": [{"a": 10}, {"b": {"$type": ["maxKey", "null"]}}]},
        expected=[{"_id": 10}, {"_id": 300}, {"_id": 301}],
        msg=("Should return the union of an equality branch and a MaxKey or null " "type branch"),
    ),
    IndexQueryTestCase(
        id="union_two_negation_branches",
        indexes=(
            {"key": {"a": 1}, "name": "a_1"},
            {"key": {"b": 1}, "name": "b_1"},
        ),
        doc=UNION_DOCS,
        filter={"$or": [{"a": {"$ne": 1, "$lt": 4}}, {"b": {"$ne": 35, "$gte": 36}}]},
        expected=[
            {"_id": 0},
            {"_id": 2},
            {"_id": 3},
            {"_id": 36},
            {"_id": 73},
            {"_id": 110},
            {"_id": 147},
            {"_id": 184},
            {"_id": 221},
            {"_id": 258},
            {"_id": 295},
            {"_id": 332},
            {"_id": 369},
            {"_id": 406},
            {"_id": 443},
            {"_id": 480},
            {"_id": 517},
            {"_id": 554},
            {"_id": 591},
        ],
        msg="Should return the union of two not-equal branches on two indexes",
    ),
    IndexQueryTestCase(
        id="union_desc_index_branch",
        indexes=(
            {"key": {"a": 1}, "name": "a_1"},
            {"key": {"b": -1}, "name": "b_-1"},
        ),
        doc=UNION_DOCS,
        filter={"$or": [{"a": 10}, {"b": {"$ne": 4, "$gte": 35}}]},
        expected=[
            {"_id": 10},
            {"_id": 35},
            {"_id": 36},
            {"_id": 72},
            {"_id": 73},
            {"_id": 109},
            {"_id": 110},
            {"_id": 146},
            {"_id": 147},
            {"_id": 183},
            {"_id": 184},
            {"_id": 220},
            {"_id": 221},
            {"_id": 257},
            {"_id": 258},
            {"_id": 294},
            {"_id": 295},
            {"_id": 331},
            {"_id": 332},
            {"_id": 368},
            {"_id": 369},
            {"_id": 405},
            {"_id": 406},
            {"_id": 442},
            {"_id": 443},
            {"_id": 479},
            {"_id": 480},
            {"_id": 516},
            {"_id": 517},
            {"_id": 553},
            {"_id": 554},
            {"_id": 590},
            {"_id": 591},
        ],
        msg=("Should return the union when the not-equal branch uses a descending " "index"),
    ),
    IndexQueryTestCase(
        id="union_compound_branch",
        indexes=(
            {"key": {"a": 1}, "name": "a_1"},
            {"key": {"b": 1, "a": 1}, "name": "b_1_a_1"},
        ),
        doc=UNION_DOCS,
        filter={
            "$or": [{"a": 10}, {"b": {"$nin": [33, 34], "$gt": 32}, "a": {"$ne": 35, "$lt": 100}}]
        },
        expected=[{"_id": 10}, {"_id": 36}, {"_id": 72}, {"_id": 73}],
        msg=("Should return the union when one branch has ranges on two index " "columns"),
    ),
    IndexQueryTestCase(
        id="union_inside_and",
        indexes=(
            {"key": {"a": 1}, "name": "a_1"},
            {"key": {"b": 1}, "name": "b_1"},
        ),
        doc=UNION_DOCS,
        filter={"a": {"$lt": 400}, "$or": [{"a": 10}, {"b": {"$type": "string"}}]},
        expected=[{"_id": 5}, {"_id": 10}, {"_id": 102}, {"_id": 199}, {"_id": 296}, {"_id": 393}],
        msg="Should apply the outer condition to the union of both branches",
    ),
]


@pytest.mark.parametrize("test", pytest_params(INDEX_UNION_BRANCHES_TESTS))
def test_index_union_branches(collection, test):
    """Test index union branches."""
    collection.insert_many(list(test.doc))
    execute_command(collection, {"createIndexes": collection.name, "indexes": list(test.indexes)})
    result = execute_command(collection, find_command(collection, test))
    assertSuccess(result, test.expected, ignore_doc_order=True, msg=test.msg)


# Property [Index Union Sort]
INDEX_UNION_SORT_TESTS: list[IndexQueryTestCase] = [
    IndexQueryTestCase(
        id="union_sorted",
        indexes=(
            {"key": {"a": 1}, "name": "a_1"},
            {"key": {"b": 1}, "name": "b_1"},
        ),
        doc=UNION_DOCS,
        filter={"$or": [{"a": {"$lt": 3}}, {"b": {"$type": "string"}}]},
        sort={"a": -1},
        expected=[[587], [490], [393], [296], [199], [102], [5], [2], [1], [0]],
        msg="Should return the union in descending order of the sort field",
    ),
]


@pytest.mark.parametrize("test", pytest_params(INDEX_UNION_SORT_TESTS))
def test_index_union_sort(collection, test):
    """Test index union sort."""
    collection.insert_many(list(test.doc))
    execute_command(collection, {"createIndexes": collection.name, "indexes": list(test.indexes)})
    result = execute_command(collection, find_command(collection, test))
    assertSuccess(result, test.expected, transform=sort_groups(list(test.sort)), msg=test.msg)
