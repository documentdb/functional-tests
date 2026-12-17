"""Tests for split-range queries on compound indexes.

Covers negation, $type, regex and in-list conditions on the first and second
columns of a two-column index, and a three-column index with an equality and
two negations.
"""

import pytest

from documentdb_tests.compatibility.tests.core.indexes.commands.utils.index_test_case import (
    IndexQueryTestCase,
)
from documentdb_tests.compatibility.tests.core.indexes.utils.range_scan_data import (
    PAIR_DOCS,
    TRIPLE_DOCS,
    find_command,
)
from documentdb_tests.framework.assertions import assertSuccess
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

pytestmark = pytest.mark.index


# Property [Range Combinations]
RANGE_COMBINATIONS_TESTS: list[IndexQueryTestCase] = [
    IndexQueryTestCase(
        id="compound_type_lead_ne_trail",
        indexes=({"key": {"p": 1, "q": 1}, "name": "p_1_q_1"},),
        doc=PAIR_DOCS,
        filter={"p": {"$type": "number", "$gte": 1}, "q": {"$ne": 2}},
        hint="p_1_q_1",
        expected=[
            {"_id": 7},
            {"_id": 8},
            {"_id": 10},
            {"_id": 11},
            {"_id": 12},
            {"_id": 13},
            {"_id": 14},
            {"_id": 16},
            {"_id": 17},
            {"_id": 18},
            {"_id": 19},
            {"_id": 20},
            {"_id": 22},
            {"_id": 23},
            {"_id": 24},
        ],
        msg=("Should apply the type range on the first column and the not-equal on " "the second"),
    ),
    IndexQueryTestCase(
        id="compound_ne_lead_ne_trail",
        indexes=({"key": {"p": 1, "q": 1}, "name": "p_1_q_1"},),
        doc=PAIR_DOCS,
        filter={"p": {"$ne": 2}, "q": {"$ne": 3}},
        hint="p_1_q_1",
        expected=[
            {"_id": 1},
            {"_id": 2},
            {"_id": 3},
            {"_id": 5},
            {"_id": 6},
            {"_id": 7},
            {"_id": 8},
            {"_id": 9},
            {"_id": 11},
            {"_id": 12},
            {"_id": 19},
            {"_id": 20},
            {"_id": 21},
            {"_id": 23},
            {"_id": 24},
            {"_id": 25},
            {"_id": 26},
        ],
        msg="Should apply a not-equal on each index column",
    ),
    IndexQueryTestCase(
        id="compound_regex_lead_nin_trail",
        indexes=({"key": {"p": 1, "q": 1}, "name": "p_1_q_1"},),
        doc=PAIR_DOCS,
        filter={"p": {"$regex": "^s"}, "q": {"$nin": [0, 2], "$lte": 3}},
        hint="p_1_q_1",
        expected=[{"_id": 25}],
        msg=("Should apply the prefix on the first column and the exclusion list on " "the second"),
    ),
    IndexQueryTestCase(
        id="compound_nin_lead_type_trail",
        indexes=({"key": {"p": 1, "q": 1}, "name": "p_1_q_1"},),
        doc=PAIR_DOCS,
        filter={"p": {"$nin": [0, 3]}, "q": {"$type": ["string", "number"]}},
        hint="p_1_q_1",
        expected=[
            {"_id": 7},
            {"_id": 8},
            {"_id": 9},
            {"_id": 10},
            {"_id": 11},
            {"_id": 13},
            {"_id": 14},
            {"_id": 15},
            {"_id": 16},
            {"_id": 17},
            {"_id": 25},
            {"_id": 26},
        ],
        msg=(
            "Should apply the exclusion list on the first column and the type list " "on the second"
        ),
    ),
    IndexQueryTestCase(
        id="compound_in_lead_ne_trail",
        indexes=({"key": {"p": 1, "q": 1}, "name": "p_1_q_1"},),
        doc=PAIR_DOCS,
        filter={"p": {"$in": [0, 2, "s"]}, "q": {"$ne": 1, "$lte": 3}},
        hint="p_1_q_1",
        expected=[{"_id": 1}, {"_id": 3}, {"_id": 4}, {"_id": 13}, {"_id": 15}, {"_id": 16}],
        msg=(
            "Should apply the mixed-type list on the first column and the not-equal "
            "on the second"
        ),
    ),
    IndexQueryTestCase(
        id="compound_type_both_columns",
        indexes=({"key": {"p": 1, "q": 1}, "name": "p_1_q_1"},),
        doc=PAIR_DOCS,
        filter={"p": {"$type": "number"}, "q": {"$type": ["string", "null"]}},
        hint="p_1_q_1",
        expected=[
            {"_id": 5},
            {"_id": 6},
            {"_id": 11},
            {"_id": 12},
            {"_id": 17},
            {"_id": 18},
            {"_id": 23},
            {"_id": 24},
        ],
        msg="Should apply a type range on each index column",
    ),
    IndexQueryTestCase(
        id="compound_eq_lead_ne_trail",
        indexes=({"key": {"p": 1, "q": 1}, "name": "p_1_q_1"},),
        doc=PAIR_DOCS,
        filter={"p": 1, "q": {"$ne": 1}},
        hint="p_1_q_1",
        expected=[{"_id": 7}, {"_id": 9}, {"_id": 10}, {"_id": 11}, {"_id": 12}],
        msg=("Should apply the equality on the first column and the not-equal on the " "second"),
    ),
    IndexQueryTestCase(
        id="compound_three_columns_eq_ne_ne",
        indexes=({"key": {"p": 1, "q": 1, "r": 1}, "name": "p_1_q_1_r_1"},),
        doc=TRIPLE_DOCS,
        filter={"p": 1, "q": {"$ne": 2}, "r": {"$ne": 1}},
        hint="p_1_q_1_r_1",
        expected=[{"_id": 2}, {"_id": 6}],
        msg="Should apply the equality then a not-equal on each later column",
    ),
    IndexQueryTestCase(
        id="compound_nin_lead_type_trail_with_bounds",
        indexes=({"key": {"p": 1, "q": 1}, "name": "p_1_q_1"},),
        doc=PAIR_DOCS,
        filter={"p": {"$nin": [0, 3], "$gte": 0}, "q": {"$type": ["string", "number"], "$lte": 2}},
        hint="p_1_q_1",
        expected=[{"_id": 7}, {"_id": 8}, {"_id": 9}, {"_id": 13}, {"_id": 14}, {"_id": 15}],
        msg="Should apply the bounded exclusion list and the bounded type list",
    ),
    IndexQueryTestCase(
        id="compound_nin_lead_type_number_trail_with_bound",
        indexes=({"key": {"p": 1, "q": 1}, "name": "p_1_q_1"},),
        doc=PAIR_DOCS,
        filter={"p": {"$nin": [0, 3]}, "q": {"$type": "number", "$lte": 2}},
        hint="p_1_q_1",
        expected=[
            {"_id": 7},
            {"_id": 8},
            {"_id": 9},
            {"_id": 13},
            {"_id": 14},
            {"_id": 15},
            {"_id": 25},
            {"_id": 26},
        ],
        msg="Should apply the exclusion list and the bounded number type",
    ),
]


@pytest.mark.parametrize("test", pytest_params(RANGE_COMBINATIONS_TESTS))
def test_range_combinations(collection, test):
    """Test range combinations."""
    collection.insert_many(list(test.doc))
    execute_command(collection, {"createIndexes": collection.name, "indexes": list(test.indexes)})
    result = execute_command(collection, find_command(collection, test))
    assertSuccess(result, test.expected, ignore_doc_order=True, msg=test.msg)
