"""Tests for sort order over split ranges on a compound index whose first column
is descending.

Covers range, in-list and negation conditions on either column, sorted on the
first column or on both.
"""

import pytest

from documentdb_tests.compatibility.tests.core.indexes.commands.utils.index_test_case import (
    IndexQueryTestCase,
)
from documentdb_tests.compatibility.tests.core.indexes.utils.range_scan_data import (
    PAIR_DOCS,
    find_command,
    sort_groups,
)
from documentdb_tests.framework.assertions import assertSuccess
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

pytestmark = pytest.mark.index


# Property [Descending Lead Column]
DESCENDING_LEAD_COLUMN_TESTS: list[IndexQueryTestCase] = [
    IndexQueryTestCase(
        id="csort_desclead_range_neg_p1",
        indexes=({"key": {"p": -1, "q": 1}, "name": "p_-1_q_1"},),
        doc=PAIR_DOCS,
        filter={"p": {"$gt": 0}, "q": {"$ne": 1}},
        sort={"p": 1},
        hint="p_-1_q_1",
        expected=[[7, 9, 10, 11, 12], [13, 15, 16, 17, 18], [19, 21, 22, 23, 24]],
        msg=(
            "Should return the matches of a range on the first column and a "
            "negation on the second on a descending first column in order of "
            "ascending first column"
        ),
    ),
    IndexQueryTestCase(
        id="csort_desclead_in_neg_p1",
        indexes=({"key": {"p": -1, "q": 1}, "name": "p_-1_q_1"},),
        doc=PAIR_DOCS,
        filter={"p": {"$in": [1, 3]}, "q": {"$nin": [0, 3]}},
        sort={"p": 1},
        hint="p_-1_q_1",
        expected=[[8, 9, 11, 12], [20, 21, 23, 24]],
        msg=(
            "Should return the matches of an in-list on the first column and a "
            "negation on the second on a descending first column in order of "
            "ascending first column"
        ),
    ),
    IndexQueryTestCase(
        id="csort_desclead_neg_in_p1",
        indexes=({"key": {"p": -1, "q": 1}, "name": "p_-1_q_1"},),
        doc=PAIR_DOCS,
        filter={"p": {"$not": {"$in": [1, 2]}}, "q": {"$in": [0, 3]}},
        sort={"p": 1},
        hint="p_-1_q_1",
        expected=[[1, 4], [19, 22]],
        msg=(
            "Should return the matches of a negation on the first column and an "
            "in-list on the second on a descending first column in order of "
            "ascending first column"
        ),
    ),
    IndexQueryTestCase(
        id="csort_desclead_neg_neg_p1",
        indexes=({"key": {"p": -1, "q": 1}, "name": "p_-1_q_1"},),
        doc=PAIR_DOCS,
        filter={"p": {"$ne": 1}, "q": {"$nin": [0, 3]}},
        sort={"p": 1},
        hint="p_-1_q_1",
        expected=[[26], [2, 3, 5, 6], [14, 15, 17, 18], [20, 21, 23, 24], [25]],
        msg=(
            "Should return the matches of a negation on the first column and a "
            "negation on the second on a descending first column in order of "
            "ascending first column"
        ),
    ),
    IndexQueryTestCase(
        id="csort_desclead_range_neg_pm1",
        indexes=({"key": {"p": -1, "q": 1}, "name": "p_-1_q_1"},),
        doc=PAIR_DOCS,
        filter={"p": {"$gt": 0}, "q": {"$nin": [0, 3]}},
        sort={"p": -1},
        hint="p_-1_q_1",
        expected=[[20, 21, 23, 24], [14, 15, 17, 18], [8, 9, 11, 12]],
        msg=(
            "Should return the matches of a range on the first column and a "
            "negation on the second on a descending first column in order of "
            "descending first column"
        ),
    ),
    IndexQueryTestCase(
        id="csort_desclead_in_neg_pm1",
        indexes=({"key": {"p": -1, "q": 1}, "name": "p_-1_q_1"},),
        doc=PAIR_DOCS,
        filter={"p": {"$in": [1, 3]}, "q": {"$not": {"$in": [1, 2]}}},
        sort={"p": -1},
        hint="p_-1_q_1",
        expected=[[19, 22, 23, 24], [7, 10, 11, 12]],
        msg=(
            "Should return the matches of an in-list on the first column and a "
            "negation on the second on a descending first column in order of "
            "descending first column"
        ),
    ),
    IndexQueryTestCase(
        id="csort_desclead_neg_in_pm1",
        indexes=({"key": {"p": -1, "q": 1}, "name": "p_-1_q_1"},),
        doc=PAIR_DOCS,
        filter={"p": {"$ne": 1}, "q": {"$in": [0, 3]}},
        sort={"p": -1},
        hint="p_-1_q_1",
        expected=[[19, 22], [13, 16], [1, 4]],
        msg=(
            "Should return the matches of a negation on the first column and an "
            "in-list on the second on a descending first column in order of "
            "descending first column"
        ),
    ),
    IndexQueryTestCase(
        id="csort_desclead_neg_neg_pm1",
        indexes=({"key": {"p": -1, "q": 1}, "name": "p_-1_q_1"},),
        doc=PAIR_DOCS,
        filter={"p": {"$nin": [0, 3]}, "q": {"$not": {"$in": [1, 2]}}},
        sort={"p": -1},
        hint="p_-1_q_1",
        expected=[[13, 16, 17, 18], [7, 10, 11, 12]],
        msg=(
            "Should return the matches of a negation on the first column and a "
            "negation on the second on a descending first column in order of "
            "descending first column"
        ),
    ),
    IndexQueryTestCase(
        id="csort_desclead_range_neg_p1q1",
        indexes=({"key": {"p": -1, "q": 1}, "name": "p_-1_q_1"},),
        doc=PAIR_DOCS,
        filter={"p": {"$gt": 0}, "q": {"$not": {"$in": [1, 2]}}},
        sort={"p": 1, "q": 1},
        hint="p_-1_q_1",
        expected=[[12], [7], [10], [11], [18], [13], [16], [17], [24], [19], [22], [23]],
        msg=(
            "Should return the matches of a range on the first column and a "
            "negation on the second on a descending first column in order of "
            "ascending both columns"
        ),
    ),
    IndexQueryTestCase(
        id="csort_desclead_in_neg_p1q1",
        indexes=({"key": {"p": -1, "q": 1}, "name": "p_-1_q_1"},),
        doc=PAIR_DOCS,
        filter={"p": {"$in": [1, 3]}, "q": {"$ne": 1}},
        sort={"p": 1, "q": 1},
        hint="p_-1_q_1",
        expected=[[12], [7], [9], [10], [11], [24], [19], [21], [22], [23]],
        msg=(
            "Should return the matches of an in-list on the first column and a "
            "negation on the second on a descending first column in order of "
            "ascending both columns"
        ),
    ),
    IndexQueryTestCase(
        id="csort_desclead_neg_in_p1q1",
        indexes=({"key": {"p": -1, "q": 1}, "name": "p_-1_q_1"},),
        doc=PAIR_DOCS,
        filter={"p": {"$nin": [0, 3]}, "q": {"$in": [0, 3]}},
        sort={"p": 1, "q": 1},
        hint="p_-1_q_1",
        expected=[[7], [10], [13], [16]],
        msg=(
            "Should return the matches of a negation on the first column and an "
            "in-list on the second on a descending first column in order of "
            "ascending both columns"
        ),
    ),
    IndexQueryTestCase(
        id="csort_desclead_neg_neg_p1q1",
        indexes=({"key": {"p": -1, "q": 1}, "name": "p_-1_q_1"},),
        doc=PAIR_DOCS,
        filter={"p": {"$not": {"$in": [1, 2]}}, "q": {"$ne": 1}},
        sort={"p": 1, "q": 1},
        hint="p_-1_q_1",
        expected=[[26], [6], [1], [3], [4], [5], [24], [19], [21], [22], [23]],
        msg=(
            "Should return the matches of a negation on the first column and a "
            "negation on the second on a descending first column in order of "
            "ascending both columns"
        ),
    ),
]


@pytest.mark.parametrize("test", pytest_params(DESCENDING_LEAD_COLUMN_TESTS))
def test_descending_lead_column(collection, test):
    """Test descending lead column."""
    collection.insert_many(list(test.doc))
    execute_command(collection, {"createIndexes": collection.name, "indexes": list(test.indexes)})
    result = execute_command(collection, find_command(collection, test))
    assertSuccess(result, test.expected, transform=sort_groups(list(test.sort)), msg=test.msg)
