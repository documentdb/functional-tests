"""Tests for sort order over split ranges on a two-column ascending index.

Covers an equality, in-list, range or negation on the first column with a
negation, exists, in-list, modulo or range on the second, sorted on the first
column or on both, in each direction.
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


# Property [Sort Over Type And Negation Ranges]
SORT_OVER_TYPE_AND_NEGATION_RANGES_TESTS: list[IndexQueryTestCase] = [
    IndexQueryTestCase(
        id="compound_type_lead_ne_trail_sort",
        indexes=({"key": {"p": 1, "q": 1}, "name": "p_1_q_1"},),
        doc=PAIR_DOCS,
        filter={"p": {"$type": "number", "$gte": 1}, "q": {"$ne": 2}},
        sort={"p": 1, "q": 1},
        hint="p_1_q_1",
        expected=[
            [12],
            [7],
            [8],
            [10],
            [11],
            [18],
            [13],
            [14],
            [16],
            [17],
            [24],
            [19],
            [20],
            [22],
            [23],
        ],
        msg=("Should return the type and not-equal ranges in ascending order of both " "columns"),
    ),
    IndexQueryTestCase(
        id="compound_ne_lead_type_trail_sort_desc",
        indexes=({"key": {"p": 1, "q": 1}, "name": "p_1_q_1"},),
        doc=PAIR_DOCS,
        filter={"p": {"$ne": 1, "$lte": 3}, "q": {"$type": ["string", "number"], "$gte": 1}},
        sort={"p": -1, "q": -1},
        hint="p_1_q_1",
        expected=[[22], [21], [20], [16], [15], [14], [4], [3], [2]],
        msg=("Should return the not-equal and type ranges in descending order of " "both columns"),
    ),
]


@pytest.mark.parametrize("test", pytest_params(SORT_OVER_TYPE_AND_NEGATION_RANGES_TESTS))
def test_sort_over_type_and_negation_ranges(collection, test):
    """Test sort over type and negation ranges."""
    collection.insert_many(list(test.doc))
    execute_command(collection, {"createIndexes": collection.name, "indexes": list(test.indexes)})
    result = execute_command(collection, find_command(collection, test))
    assertSuccess(result, test.expected, transform=sort_groups(list(test.sort)), msg=test.msg)


# Property [Sort Over Combined Ranges]
SORT_OVER_COMBINED_RANGES_TESTS: list[IndexQueryTestCase] = [
    IndexQueryTestCase(
        id="csort_eq_neg_p1",
        indexes=({"key": {"p": 1, "q": 1}, "name": "p_1_q_1"},),
        doc=PAIR_DOCS,
        filter={"p": 2, "q": {"$nin": [0, 3]}},
        sort={"p": 1},
        hint="p_1_q_1",
        expected=[[14, 15, 17, 18]],
        msg=(
            "Should return the matches of an equality on the first column and a "
            "negation on the second in order of ascending first column"
        ),
    ),
    IndexQueryTestCase(
        id="csort_in_neg_p1",
        indexes=({"key": {"p": 1, "q": 1}, "name": "p_1_q_1"},),
        doc=PAIR_DOCS,
        filter={"p": {"$in": [1, 3]}, "q": {"$not": {"$in": [1, 2]}}},
        sort={"p": 1},
        hint="p_1_q_1",
        expected=[[7, 10, 11, 12], [19, 22, 23, 24]],
        msg=(
            "Should return the matches of an in-list on the first column and a "
            "negation on the second in order of ascending first column"
        ),
    ),
    IndexQueryTestCase(
        id="csort_range_neg_p1",
        indexes=({"key": {"p": 1, "q": 1}, "name": "p_1_q_1"},),
        doc=PAIR_DOCS,
        filter={"p": {"$gt": 0}, "q": {"$ne": 1}},
        sort={"p": 1},
        hint="p_1_q_1",
        expected=[[7, 9, 10, 11, 12], [13, 15, 16, 17, 18], [19, 21, 22, 23, 24]],
        msg=(
            "Should return the matches of a range on the first column and a "
            "negation on the second in order of ascending first column"
        ),
    ),
    IndexQueryTestCase(
        id="csort_neg_exists_p1",
        indexes=({"key": {"p": 1, "q": 1}, "name": "p_1_q_1"},),
        doc=PAIR_DOCS,
        filter={"p": {"$nin": [0, 3]}, "q": {"$exists": True}},
        sort={"p": 1},
        hint="p_1_q_1",
        expected=[[26], [7, 8, 9, 10, 11, 12], [13, 14, 15, 16, 17, 18], [25]],
        msg=(
            "Should return the matches of a negation on the first column and an "
            "exists on the second in order of ascending first column"
        ),
    ),
    IndexQueryTestCase(
        id="csort_neg_in_p1",
        indexes=({"key": {"p": 1, "q": 1}, "name": "p_1_q_1"},),
        doc=PAIR_DOCS,
        filter={"p": {"$not": {"$in": [1, 2]}}, "q": {"$in": [0, 3]}},
        sort={"p": 1},
        hint="p_1_q_1",
        expected=[[1, 4], [19, 22]],
        msg=(
            "Should return the matches of a negation on the first column and an "
            "in-list on the second in order of ascending first column"
        ),
    ),
    IndexQueryTestCase(
        id="csort_neg_mod_p1",
        indexes=({"key": {"p": 1, "q": 1}, "name": "p_1_q_1"},),
        doc=PAIR_DOCS,
        filter={"p": {"$ne": 1}, "q": {"$mod": [2, 1]}},
        sort={"p": 1},
        hint="p_1_q_1",
        expected=[[2, 4], [14, 16], [20, 22], [25]],
        msg=(
            "Should return the matches of a negation on the first column and a "
            "modulo on the second in order of ascending first column"
        ),
    ),
    IndexQueryTestCase(
        id="csort_neg_range_p1",
        indexes=({"key": {"p": 1, "q": 1}, "name": "p_1_q_1"},),
        doc=PAIR_DOCS,
        filter={"p": {"$nin": [0, 3]}, "q": {"$gte": 1, "$lte": 2}},
        sort={"p": 1},
        hint="p_1_q_1",
        expected=[[26], [8, 9], [14, 15], [25]],
        msg=(
            "Should return the matches of a negation on the first column and a "
            "range on the second in order of ascending first column"
        ),
    ),
    IndexQueryTestCase(
        id="csort_neg_neg_p1",
        indexes=({"key": {"p": 1, "q": 1}, "name": "p_1_q_1"},),
        doc=PAIR_DOCS,
        filter={"p": {"$not": {"$in": [1, 2]}}, "q": {"$ne": 1}},
        sort={"p": 1},
        hint="p_1_q_1",
        expected=[[26], [1, 3, 4, 5, 6], [19, 21, 22, 23, 24]],
        msg=(
            "Should return the matches of a negation on the first column and a "
            "negation on the second in order of ascending first column"
        ),
    ),
    IndexQueryTestCase(
        id="csort_eq_neg_pm1",
        indexes=({"key": {"p": 1, "q": 1}, "name": "p_1_q_1"},),
        doc=PAIR_DOCS,
        filter={"p": 2, "q": {"$nin": [0, 3]}},
        sort={"p": -1},
        hint="p_1_q_1",
        expected=[[14, 15, 17, 18]],
        msg=(
            "Should return the matches of an equality on the first column and a "
            "negation on the second in order of descending first column"
        ),
    ),
    IndexQueryTestCase(
        id="csort_in_neg_pm1",
        indexes=({"key": {"p": 1, "q": 1}, "name": "p_1_q_1"},),
        doc=PAIR_DOCS,
        filter={"p": {"$in": [1, 3]}, "q": {"$not": {"$in": [1, 2]}}},
        sort={"p": -1},
        hint="p_1_q_1",
        expected=[[19, 22, 23, 24], [7, 10, 11, 12]],
        msg=(
            "Should return the matches of an in-list on the first column and a "
            "negation on the second in order of descending first column"
        ),
    ),
    IndexQueryTestCase(
        id="csort_range_neg_pm1",
        indexes=({"key": {"p": 1, "q": 1}, "name": "p_1_q_1"},),
        doc=PAIR_DOCS,
        filter={"p": {"$gt": 0}, "q": {"$ne": 1}},
        sort={"p": -1},
        hint="p_1_q_1",
        expected=[[19, 21, 22, 23, 24], [13, 15, 16, 17, 18], [7, 9, 10, 11, 12]],
        msg=(
            "Should return the matches of a range on the first column and a "
            "negation on the second in order of descending first column"
        ),
    ),
    IndexQueryTestCase(
        id="csort_neg_exists_pm1",
        indexes=({"key": {"p": 1, "q": 1}, "name": "p_1_q_1"},),
        doc=PAIR_DOCS,
        filter={"p": {"$nin": [0, 3]}, "q": {"$exists": True}},
        sort={"p": -1},
        hint="p_1_q_1",
        expected=[[25], [13, 14, 15, 16, 17, 18], [7, 8, 9, 10, 11, 12], [26]],
        msg=(
            "Should return the matches of a negation on the first column and an "
            "exists on the second in order of descending first column"
        ),
    ),
    IndexQueryTestCase(
        id="csort_neg_in_pm1",
        indexes=({"key": {"p": 1, "q": 1}, "name": "p_1_q_1"},),
        doc=PAIR_DOCS,
        filter={"p": {"$not": {"$in": [1, 2]}}, "q": {"$in": [0, 3]}},
        sort={"p": -1},
        hint="p_1_q_1",
        expected=[[19, 22], [1, 4]],
        msg=(
            "Should return the matches of a negation on the first column and an "
            "in-list on the second in order of descending first column"
        ),
    ),
    IndexQueryTestCase(
        id="csort_neg_mod_pm1",
        indexes=({"key": {"p": 1, "q": 1}, "name": "p_1_q_1"},),
        doc=PAIR_DOCS,
        filter={"p": {"$ne": 1}, "q": {"$mod": [2, 1]}},
        sort={"p": -1},
        hint="p_1_q_1",
        expected=[[25], [20, 22], [14, 16], [2, 4]],
        msg=(
            "Should return the matches of a negation on the first column and a "
            "modulo on the second in order of descending first column"
        ),
    ),
    IndexQueryTestCase(
        id="csort_neg_range_pm1",
        indexes=({"key": {"p": 1, "q": 1}, "name": "p_1_q_1"},),
        doc=PAIR_DOCS,
        filter={"p": {"$nin": [0, 3]}, "q": {"$gte": 1, "$lte": 2}},
        sort={"p": -1},
        hint="p_1_q_1",
        expected=[[25], [14, 15], [8, 9], [26]],
        msg=(
            "Should return the matches of a negation on the first column and a "
            "range on the second in order of descending first column"
        ),
    ),
    IndexQueryTestCase(
        id="csort_neg_neg_pm1",
        indexes=({"key": {"p": 1, "q": 1}, "name": "p_1_q_1"},),
        doc=PAIR_DOCS,
        filter={"p": {"$not": {"$in": [1, 2]}}, "q": {"$ne": 1}},
        sort={"p": -1},
        hint="p_1_q_1",
        expected=[[19, 21, 22, 23, 24], [1, 3, 4, 5, 6], [26]],
        msg=(
            "Should return the matches of a negation on the first column and a "
            "negation on the second in order of descending first column"
        ),
    ),
    IndexQueryTestCase(
        id="csort_eq_neg_p1q1",
        indexes=({"key": {"p": 1, "q": 1}, "name": "p_1_q_1"},),
        doc=PAIR_DOCS,
        filter={"p": 2, "q": {"$nin": [0, 3]}},
        sort={"p": 1, "q": 1},
        hint="p_1_q_1",
        expected=[[18], [14], [15], [17]],
        msg=(
            "Should return the matches of an equality on the first column and a "
            "negation on the second in order of ascending both columns"
        ),
    ),
    IndexQueryTestCase(
        id="csort_in_neg_p1q1",
        indexes=({"key": {"p": 1, "q": 1}, "name": "p_1_q_1"},),
        doc=PAIR_DOCS,
        filter={"p": {"$in": [1, 3]}, "q": {"$not": {"$in": [1, 2]}}},
        sort={"p": 1, "q": 1},
        hint="p_1_q_1",
        expected=[[12], [7], [10], [11], [24], [19], [22], [23]],
        msg=(
            "Should return the matches of an in-list on the first column and a "
            "negation on the second in order of ascending both columns"
        ),
    ),
    IndexQueryTestCase(
        id="csort_range_neg_p1q1",
        indexes=({"key": {"p": 1, "q": 1}, "name": "p_1_q_1"},),
        doc=PAIR_DOCS,
        filter={"p": {"$gt": 0}, "q": {"$ne": 1}},
        sort={"p": 1, "q": 1},
        hint="p_1_q_1",
        expected=[
            [12],
            [7],
            [9],
            [10],
            [11],
            [18],
            [13],
            [15],
            [16],
            [17],
            [24],
            [19],
            [21],
            [22],
            [23],
        ],
        msg=(
            "Should return the matches of a range on the first column and a "
            "negation on the second in order of ascending both columns"
        ),
    ),
    IndexQueryTestCase(
        id="csort_neg_exists_p1q1",
        indexes=({"key": {"p": 1, "q": 1}, "name": "p_1_q_1"},),
        doc=PAIR_DOCS,
        filter={"p": {"$nin": [0, 3]}, "q": {"$exists": True}},
        sort={"p": 1, "q": 1},
        hint="p_1_q_1",
        expected=[[26], [12], [7], [8], [9], [10], [11], [18], [13], [14], [15], [16], [17], [25]],
        msg=(
            "Should return the matches of a negation on the first column and an "
            "exists on the second in order of ascending both columns"
        ),
    ),
    IndexQueryTestCase(
        id="csort_neg_in_p1q1",
        indexes=({"key": {"p": 1, "q": 1}, "name": "p_1_q_1"},),
        doc=PAIR_DOCS,
        filter={"p": {"$not": {"$in": [1, 2]}}, "q": {"$in": [0, 3]}},
        sort={"p": 1, "q": 1},
        hint="p_1_q_1",
        expected=[[1], [4], [19], [22]],
        msg=(
            "Should return the matches of a negation on the first column and an "
            "in-list on the second in order of ascending both columns"
        ),
    ),
    IndexQueryTestCase(
        id="csort_neg_mod_p1q1",
        indexes=({"key": {"p": 1, "q": 1}, "name": "p_1_q_1"},),
        doc=PAIR_DOCS,
        filter={"p": {"$ne": 1}, "q": {"$mod": [2, 1]}},
        sort={"p": 1, "q": 1},
        hint="p_1_q_1",
        expected=[[2], [4], [14], [16], [20], [22], [25]],
        msg=(
            "Should return the matches of a negation on the first column and a "
            "modulo on the second in order of ascending both columns"
        ),
    ),
    IndexQueryTestCase(
        id="csort_neg_range_p1q1",
        indexes=({"key": {"p": 1, "q": 1}, "name": "p_1_q_1"},),
        doc=PAIR_DOCS,
        filter={"p": {"$nin": [0, 3]}, "q": {"$gte": 1, "$lte": 2}},
        sort={"p": 1, "q": 1},
        hint="p_1_q_1",
        expected=[[26], [8], [9], [14], [15], [25]],
        msg=(
            "Should return the matches of a negation on the first column and a "
            "range on the second in order of ascending both columns"
        ),
    ),
    IndexQueryTestCase(
        id="csort_neg_neg_p1q1",
        indexes=({"key": {"p": 1, "q": 1}, "name": "p_1_q_1"},),
        doc=PAIR_DOCS,
        filter={"p": {"$not": {"$in": [1, 2]}}, "q": {"$ne": 1}},
        sort={"p": 1, "q": 1},
        hint="p_1_q_1",
        expected=[[26], [6], [1], [3], [4], [5], [24], [19], [21], [22], [23]],
        msg=(
            "Should return the matches of a negation on the first column and a "
            "negation on the second in order of ascending both columns"
        ),
    ),
    IndexQueryTestCase(
        id="csort_eq_neg_pm1qm1",
        indexes=({"key": {"p": 1, "q": 1}, "name": "p_1_q_1"},),
        doc=PAIR_DOCS,
        filter={"p": 2, "q": {"$nin": [0, 3]}},
        sort={"p": -1, "q": -1},
        hint="p_1_q_1",
        expected=[[17], [15], [14], [18]],
        msg=(
            "Should return the matches of an equality on the first column and a "
            "negation on the second in order of descending both columns"
        ),
    ),
    IndexQueryTestCase(
        id="csort_in_neg_pm1qm1",
        indexes=({"key": {"p": 1, "q": 1}, "name": "p_1_q_1"},),
        doc=PAIR_DOCS,
        filter={"p": {"$in": [1, 3]}, "q": {"$not": {"$in": [1, 2]}}},
        sort={"p": -1, "q": -1},
        hint="p_1_q_1",
        expected=[[23], [22], [19], [24], [11], [10], [7], [12]],
        msg=(
            "Should return the matches of an in-list on the first column and a "
            "negation on the second in order of descending both columns"
        ),
    ),
    IndexQueryTestCase(
        id="csort_range_neg_pm1qm1",
        indexes=({"key": {"p": 1, "q": 1}, "name": "p_1_q_1"},),
        doc=PAIR_DOCS,
        filter={"p": {"$gt": 0}, "q": {"$ne": 1}},
        sort={"p": -1, "q": -1},
        hint="p_1_q_1",
        expected=[
            [23],
            [22],
            [21],
            [19],
            [24],
            [17],
            [16],
            [15],
            [13],
            [18],
            [11],
            [10],
            [9],
            [7],
            [12],
        ],
        msg=(
            "Should return the matches of a range on the first column and a "
            "negation on the second in order of descending both columns"
        ),
    ),
    IndexQueryTestCase(
        id="csort_neg_exists_pm1qm1",
        indexes=({"key": {"p": 1, "q": 1}, "name": "p_1_q_1"},),
        doc=PAIR_DOCS,
        filter={"p": {"$nin": [0, 3]}, "q": {"$exists": True}},
        sort={"p": -1, "q": -1},
        hint="p_1_q_1",
        expected=[[25], [17], [16], [15], [14], [13], [18], [11], [10], [9], [8], [7], [12], [26]],
        msg=(
            "Should return the matches of a negation on the first column and an "
            "exists on the second in order of descending both columns"
        ),
    ),
    IndexQueryTestCase(
        id="csort_neg_in_pm1qm1",
        indexes=({"key": {"p": 1, "q": 1}, "name": "p_1_q_1"},),
        doc=PAIR_DOCS,
        filter={"p": {"$not": {"$in": [1, 2]}}, "q": {"$in": [0, 3]}},
        sort={"p": -1, "q": -1},
        hint="p_1_q_1",
        expected=[[22], [19], [4], [1]],
        msg=(
            "Should return the matches of a negation on the first column and an "
            "in-list on the second in order of descending both columns"
        ),
    ),
    IndexQueryTestCase(
        id="csort_neg_mod_pm1qm1",
        indexes=({"key": {"p": 1, "q": 1}, "name": "p_1_q_1"},),
        doc=PAIR_DOCS,
        filter={"p": {"$ne": 1}, "q": {"$mod": [2, 1]}},
        sort={"p": -1, "q": -1},
        hint="p_1_q_1",
        expected=[[25], [22], [20], [16], [14], [4], [2]],
        msg=(
            "Should return the matches of a negation on the first column and a "
            "modulo on the second in order of descending both columns"
        ),
    ),
    IndexQueryTestCase(
        id="csort_neg_range_pm1qm1",
        indexes=({"key": {"p": 1, "q": 1}, "name": "p_1_q_1"},),
        doc=PAIR_DOCS,
        filter={"p": {"$nin": [0, 3]}, "q": {"$gte": 1, "$lte": 2}},
        sort={"p": -1, "q": -1},
        hint="p_1_q_1",
        expected=[[25], [15], [14], [9], [8], [26]],
        msg=(
            "Should return the matches of a negation on the first column and a "
            "range on the second in order of descending both columns"
        ),
    ),
    IndexQueryTestCase(
        id="csort_neg_neg_pm1qm1",
        indexes=({"key": {"p": 1, "q": 1}, "name": "p_1_q_1"},),
        doc=PAIR_DOCS,
        filter={"p": {"$not": {"$in": [1, 2]}}, "q": {"$ne": 1}},
        sort={"p": -1, "q": -1},
        hint="p_1_q_1",
        expected=[[23], [22], [21], [19], [24], [5], [4], [3], [1], [6], [26]],
        msg=(
            "Should return the matches of a negation on the first column and a "
            "negation on the second in order of descending both columns"
        ),
    ),
    IndexQueryTestCase(
        id="csort_eq_neg_p1qm1",
        indexes=({"key": {"p": 1, "q": 1}, "name": "p_1_q_1"},),
        doc=PAIR_DOCS,
        filter={"p": 2, "q": {"$nin": [0, 3]}},
        sort={"p": 1, "q": -1},
        hint="p_1_q_1",
        expected=[[17], [15], [14], [18]],
        msg=(
            "Should return the matches of an equality on the first column and a "
            "negation on the second in order of ascending first and descending "
            "second column"
        ),
    ),
    IndexQueryTestCase(
        id="csort_in_neg_p1qm1",
        indexes=({"key": {"p": 1, "q": 1}, "name": "p_1_q_1"},),
        doc=PAIR_DOCS,
        filter={"p": {"$in": [1, 3]}, "q": {"$not": {"$in": [1, 2]}}},
        sort={"p": 1, "q": -1},
        hint="p_1_q_1",
        expected=[[11], [10], [7], [12], [23], [22], [19], [24]],
        msg=(
            "Should return the matches of an in-list on the first column and a "
            "negation on the second in order of ascending first and descending "
            "second column"
        ),
    ),
    IndexQueryTestCase(
        id="csort_range_neg_p1qm1",
        indexes=({"key": {"p": 1, "q": 1}, "name": "p_1_q_1"},),
        doc=PAIR_DOCS,
        filter={"p": {"$gt": 0}, "q": {"$ne": 1}},
        sort={"p": 1, "q": -1},
        hint="p_1_q_1",
        expected=[
            [11],
            [10],
            [9],
            [7],
            [12],
            [17],
            [16],
            [15],
            [13],
            [18],
            [23],
            [22],
            [21],
            [19],
            [24],
        ],
        msg=(
            "Should return the matches of a range on the first column and a "
            "negation on the second in order of ascending first and descending "
            "second column"
        ),
    ),
    IndexQueryTestCase(
        id="csort_neg_exists_p1qm1",
        indexes=({"key": {"p": 1, "q": 1}, "name": "p_1_q_1"},),
        doc=PAIR_DOCS,
        filter={"p": {"$nin": [0, 3]}, "q": {"$exists": True}},
        sort={"p": 1, "q": -1},
        hint="p_1_q_1",
        expected=[[26], [11], [10], [9], [8], [7], [12], [17], [16], [15], [14], [13], [18], [25]],
        msg=(
            "Should return the matches of a negation on the first column and an "
            "exists on the second in order of ascending first and descending second "
            "column"
        ),
    ),
    IndexQueryTestCase(
        id="csort_neg_in_p1qm1",
        indexes=({"key": {"p": 1, "q": 1}, "name": "p_1_q_1"},),
        doc=PAIR_DOCS,
        filter={"p": {"$not": {"$in": [1, 2]}}, "q": {"$in": [0, 3]}},
        sort={"p": 1, "q": -1},
        hint="p_1_q_1",
        expected=[[4], [1], [22], [19]],
        msg=(
            "Should return the matches of a negation on the first column and an "
            "in-list on the second in order of ascending first and descending "
            "second column"
        ),
    ),
    IndexQueryTestCase(
        id="csort_neg_mod_p1qm1",
        indexes=({"key": {"p": 1, "q": 1}, "name": "p_1_q_1"},),
        doc=PAIR_DOCS,
        filter={"p": {"$ne": 1}, "q": {"$mod": [2, 1]}},
        sort={"p": 1, "q": -1},
        hint="p_1_q_1",
        expected=[[4], [2], [16], [14], [22], [20], [25]],
        msg=(
            "Should return the matches of a negation on the first column and a "
            "modulo on the second in order of ascending first and descending second "
            "column"
        ),
    ),
    IndexQueryTestCase(
        id="csort_neg_range_p1qm1",
        indexes=({"key": {"p": 1, "q": 1}, "name": "p_1_q_1"},),
        doc=PAIR_DOCS,
        filter={"p": {"$nin": [0, 3]}, "q": {"$gte": 1, "$lte": 2}},
        sort={"p": 1, "q": -1},
        hint="p_1_q_1",
        expected=[[26], [9], [8], [15], [14], [25]],
        msg=(
            "Should return the matches of a negation on the first column and a "
            "range on the second in order of ascending first and descending second "
            "column"
        ),
    ),
    IndexQueryTestCase(
        id="csort_neg_neg_p1qm1",
        indexes=({"key": {"p": 1, "q": 1}, "name": "p_1_q_1"},),
        doc=PAIR_DOCS,
        filter={"p": {"$not": {"$in": [1, 2]}}, "q": {"$ne": 1}},
        sort={"p": 1, "q": -1},
        hint="p_1_q_1",
        expected=[[26], [5], [4], [3], [1], [6], [23], [22], [21], [19], [24]],
        msg=(
            "Should return the matches of a negation on the first column and a "
            "negation on the second in order of ascending first and descending "
            "second column"
        ),
    ),
]


@pytest.mark.parametrize("test", pytest_params(SORT_OVER_COMBINED_RANGES_TESTS))
def test_sort_over_combined_ranges(collection, test):
    """Test sort over combined ranges."""
    collection.insert_many(list(test.doc))
    execute_command(collection, {"createIndexes": collection.name, "indexes": list(test.indexes)})
    result = execute_command(collection, find_command(collection, test))
    assertSuccess(result, test.expected, transform=sort_groups(list(test.sort)), msg=test.msg)
