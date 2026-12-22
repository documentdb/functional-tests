"""Tests for sort order over split ranges on a compound index whose second
column holds arrays.

Covers an equality or in-list first column with a negation on the array
column, sorted on the first column or on both.
"""

import pytest

from documentdb_tests.compatibility.tests.core.indexes.commands.utils.index_test_case import (
    IndexQueryTestCase,
)
from documentdb_tests.compatibility.tests.core.indexes.utils.range_scan_data import (
    PAIR_ARRAY_DOCS,
    find_command,
    sort_groups,
)
from documentdb_tests.framework.assertions import assertSuccess
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

pytestmark = pytest.mark.index


# Property [Sort Over Ranges With An Array Trail]
SORT_OVER_RANGES_WITH_AN_ARRAY_TRAIL_TESTS: list[IndexQueryTestCase] = [
    IndexQueryTestCase(
        id="csort_mk_eq_neg_p1",
        indexes=({"key": {"p": 1, "q": 1}, "name": "p_1_q_1"},),
        doc=PAIR_ARRAY_DOCS,
        filter={"p": 2, "q": {"$nin": [0, 3]}},
        sort={"p": 1},
        hint="p_1_q_1",
        expected=[[11, 12]],
        msg=(
            "Should return the matches of an equality on the first column and a "
            "negation on the second with an array second column in order of "
            "ascending first column"
        ),
    ),
    IndexQueryTestCase(
        id="csort_mk_in_neg_p1",
        indexes=({"key": {"p": 1, "q": 1}, "name": "p_1_q_1"},),
        doc=PAIR_ARRAY_DOCS,
        filter={"p": {"$in": [1, 3]}, "q": {"$not": {"$in": [1, 2]}}},
        sort={"p": 1},
        hint="p_1_q_1",
        expected=[],
        msg=(
            "Should return the matches of an in-list on the first column and a "
            "negation on the second with an array second column in order of "
            "ascending first column"
        ),
    ),
    IndexQueryTestCase(
        id="csort_mk_eq_neg_pm1",
        indexes=({"key": {"p": 1, "q": 1}, "name": "p_1_q_1"},),
        doc=PAIR_ARRAY_DOCS,
        filter={"p": 2, "q": {"$not": {"$in": [1, 2]}}},
        sort={"p": -1},
        hint="p_1_q_1",
        expected=[],
        msg=(
            "Should return the matches of an equality on the first column and a "
            "negation on the second with an array second column in order of "
            "descending first column"
        ),
    ),
    IndexQueryTestCase(
        id="csort_mk_in_neg_pm1",
        indexes=({"key": {"p": 1, "q": 1}, "name": "p_1_q_1"},),
        doc=PAIR_ARRAY_DOCS,
        filter={"p": {"$in": [1, 3]}, "q": {"$ne": 1}},
        sort={"p": -1},
        hint="p_1_q_1",
        expected=[[14, 16], [6, 8]],
        msg=(
            "Should return the matches of an in-list on the first column and a "
            "negation on the second with an array second column in order of "
            "descending first column"
        ),
    ),
    IndexQueryTestCase(
        id="csort_mk_eq_neg_p1q1",
        indexes=({"key": {"p": 1, "q": 1}, "name": "p_1_q_1"},),
        doc=PAIR_ARRAY_DOCS,
        filter={"p": 2, "q": {"$ne": 1}},
        sort={"p": 1, "q": 1},
        hint="p_1_q_1",
        expected=[[12], [10]],
        msg=(
            "Should return the matches of an equality on the first column and a "
            "negation on the second with an array second column in order of "
            "ascending both columns"
        ),
    ),
    IndexQueryTestCase(
        id="csort_mk_in_neg_p1q1",
        indexes=({"key": {"p": 1, "q": 1}, "name": "p_1_q_1"},),
        doc=PAIR_ARRAY_DOCS,
        filter={"p": {"$in": [1, 3]}, "q": {"$nin": [0, 3]}},
        sort={"p": 1, "q": 1},
        hint="p_1_q_1",
        expected=[[8], [7], [16], [15]],
        msg=(
            "Should return the matches of an in-list on the first column and a "
            "negation on the second with an array second column in order of "
            "ascending both columns"
        ),
    ),
]


@pytest.mark.parametrize("test", pytest_params(SORT_OVER_RANGES_WITH_AN_ARRAY_TRAIL_TESTS))
def test_sort_over_ranges_with_an_array_trail(collection, test):
    """Test sort over ranges with an array trail."""
    collection.insert_many(list(test.doc))
    execute_command(collection, {"createIndexes": collection.name, "indexes": list(test.indexes)})
    result = execute_command(collection, find_command(collection, test))
    assertSuccess(result, test.expected, transform=sort_groups(list(test.sort)), msg=test.msg)
