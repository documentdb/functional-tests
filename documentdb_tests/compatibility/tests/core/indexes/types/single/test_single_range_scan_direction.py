"""Tests for sort order over split index ranges on a single-field index.

Covers ascending and descending sorts of not-equal, exclusion-list, regex and
$type queries on an ascending index and on a descending index.
"""

import pytest

from documentdb_tests.compatibility.tests.core.indexes.commands.utils.index_test_case import (
    IndexQueryTestCase,
)
from documentdb_tests.compatibility.tests.core.indexes.utils.range_scan_data import (
    MIXED_DOCS,
    PAIR_DOCS,
    find_command,
    sort_groups,
)
from documentdb_tests.framework.assertions import assertSuccess
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

pytestmark = pytest.mark.index


# Property [Backward Scan]
BACKWARD_SCAN_TESTS: list[IndexQueryTestCase] = [
    IndexQueryTestCase(
        id="ne_sort_desc",
        indexes=({"key": {"v": 1}, "name": "v_1"},),
        doc=MIXED_DOCS,
        filter={"v": {"$ne": 7, "$lte": 10}},
        sort={"v": -1},
        hint="v_1",
        expected=[[9], [6], [5], [4]],
        msg="Should return the matching numbers in descending order",
    ),
    IndexQueryTestCase(
        id="ne_sort_asc",
        indexes=({"key": {"v": 1}, "name": "v_1"},),
        doc=MIXED_DOCS,
        filter={"v": {"$ne": 7, "$lte": 10}},
        sort={"v": 1},
        hint="v_1",
        expected=[[4], [5], [6], [9]],
        msg="Should return the matching numbers in ascending order",
    ),
    IndexQueryTestCase(
        id="nin_sort_desc",
        indexes=({"key": {"v": 1}, "name": "v_1"},),
        doc=MIXED_DOCS,
        filter={"v": {"$nin": [0, 7], "$gt": -5, "$lt": 20}},
        sort={"v": -1},
        hint="v_1",
        expected=[[10], [9], [5]],
        msg=("Should return the numbers inside the bounds, not listed, in descending " "order"),
    ),
    IndexQueryTestCase(
        id="type_list_sort_desc",
        indexes=({"key": {"v": 1}, "name": "v_1"},),
        doc=MIXED_DOCS,
        filter={"v": {"$type": ["long", "double", "date"]}},
        sort={"v": -1},
        hint="v_1",
        expected=[[28], [11], [9], [8], [4], [3]],
        msg="Should return the matching types in descending order",
    ),
    IndexQueryTestCase(
        id="regex_sort_desc",
        indexes=({"key": {"v": 1}, "name": "v_1"},),
        doc=MIXED_DOCS,
        filter={"v": {"$regex": "^ca", "$lte": "cat"}},
        sort={"v": -1},
        hint="v_1",
        expected=[[14], [13], [12]],
        msg="Should return the prefixed strings up to the bound in descending order",
    ),
    IndexQueryTestCase(
        id="not_in_sort_asc",
        indexes=({"key": {"v": 1}, "name": "v_1"},),
        doc=MIXED_DOCS,
        filter={"v": {"$not": {"$in": [0, 7]}, "$gte": 0}},
        sort={"v": 1},
        hint="v_1",
        expected=[[9], [10], [11]],
        msg="Should return the values not in the list in ascending order",
    ),
    IndexQueryTestCase(
        id="type_list_sort_asc",
        indexes=({"key": {"v": 1}, "name": "v_1"},),
        doc=MIXED_DOCS,
        filter={"v": {"$type": ["long", "double", "date"]}},
        sort={"v": 1},
        hint="v_1",
        expected=[[3], [4], [8], [9], [11], [28]],
        msg="Should return the matching types in ascending order, each number once",
    ),
    IndexQueryTestCase(
        id="type_list_with_lower_bound_sort_asc",
        indexes=({"key": {"v": 1}, "name": "v_1"},),
        doc=MIXED_DOCS,
        filter={"v": {"$type": ["string", "number"], "$gt": 7.2}},
        sort={"v": 1},
        hint="v_1",
        expected=[[22], [9], [10], [11]],
        msg="Should return the values above the bound in ascending order",
    ),
    IndexQueryTestCase(
        id="type_list_with_lower_bound_sort_desc",
        indexes=({"key": {"v": 1}, "name": "v_1"},),
        doc=MIXED_DOCS,
        filter={"v": {"$type": ["string", "number"], "$gt": 7.2}},
        sort={"v": -1},
        hint="v_1",
        expected=[[11], [10], [22], [9]],
        msg="Should return the values above the bound in descending order",
    ),
    IndexQueryTestCase(
        id="type_null_numbers_bool_sort_asc",
        indexes=({"key": {"v": 1}, "name": "v_1"},),
        doc=MIXED_DOCS,
        filter={"v": {"$type": ["null", "decimal", "bool"]}},
        sort={"v": 1},
        hint="v_1",
        expected=[[1], [10], [24], [23]],
        msg="Should return null, decimal and booleans in ascending order",
    ),
    IndexQueryTestCase(
        id="type_number_with_upper_bound_sort_desc",
        indexes=({"key": {"v": 1}, "name": "v_1"},),
        doc=MIXED_DOCS,
        filter={"v": {"$type": "number", "$lt": -1}},
        sort={"v": -1},
        hint="v_1",
        expected=[[5], [4]],
        msg="Should return the numbers below the bound in descending order",
    ),
    IndexQueryTestCase(
        id="regex_with_lower_bound_sort_asc",
        indexes=({"key": {"v": 1}, "name": "v_1"},),
        doc=MIXED_DOCS,
        filter={"v": {"$regex": "^ca", "$gt": "ca"}},
        sort={"v": 1},
        hint="v_1",
        expected=[[13], [14]],
        msg="Should return the prefixed strings above the bound in ascending order",
    ),
    IndexQueryTestCase(
        id="solo_neg_sort_asc",
        indexes=({"key": {"p": 1}, "name": "p_1"},),
        doc=PAIR_DOCS,
        filter={"p": {"$nin": [1, 2]}},
        sort={"p": 1},
        hint="p_1",
        expected=[[26], [1, 2, 3, 4, 5, 6], [19, 20, 21, 22, 23, 24], [25]],
        msg="Should return the values not in the list in ascending order",
    ),
    IndexQueryTestCase(
        id="solo_neg_sort_desc",
        indexes=({"key": {"p": 1}, "name": "p_1"},),
        doc=PAIR_DOCS,
        filter={"p": {"$ne": 1}},
        sort={"p": -1},
        hint="p_1",
        expected=[
            [25],
            [19, 20, 21, 22, 23, 24],
            [13, 14, 15, 16, 17, 18],
            [1, 2, 3, 4, 5, 6],
            [26],
        ],
        msg="Should return the values not equal to 1 in descending order",
    ),
]


@pytest.mark.parametrize("test", pytest_params(BACKWARD_SCAN_TESTS))
def test_backward_scan(collection, test):
    """Test backward scan."""
    collection.insert_many(list(test.doc))
    execute_command(collection, {"createIndexes": collection.name, "indexes": list(test.indexes)})
    result = execute_command(collection, find_command(collection, test))
    assertSuccess(result, test.expected, transform=sort_groups(list(test.sort)), msg=test.msg)


# Property [Descending Index]
DESCENDING_INDEX_TESTS: list[IndexQueryTestCase] = [
    IndexQueryTestCase(
        id="desc_index_ne",
        indexes=({"key": {"v": -1}, "name": "v_-1"},),
        doc=MIXED_DOCS,
        filter={"v": {"$ne": 7, "$lte": 10}},
        hint="v_-1",
        expected=[{"_id": 4}, {"_id": 5}, {"_id": 6}, {"_id": 9}],
        msg="Should return the matching numbers from a descending index",
    ),
    IndexQueryTestCase(
        id="desc_index_ne_sort_asc",
        indexes=({"key": {"v": -1}, "name": "v_-1"},),
        doc=MIXED_DOCS,
        filter={"v": {"$ne": 7, "$lte": 10}},
        sort={"v": 1},
        hint="v_-1",
        expected=[[4], [5], [6], [9]],
        msg=("Should return the matching numbers in ascending order from a " "descending index"),
    ),
    IndexQueryTestCase(
        id="desc_index_ne_sort_desc",
        indexes=({"key": {"v": -1}, "name": "v_-1"},),
        doc=MIXED_DOCS,
        filter={"v": {"$ne": 7, "$lte": 10}},
        sort={"v": -1},
        hint="v_-1",
        expected=[[9], [6], [5], [4]],
        msg=("Should return the matching numbers in descending order from a " "descending index"),
    ),
    IndexQueryTestCase(
        id="desc_index_nin_sort_desc",
        indexes=({"key": {"v": -1}, "name": "v_-1"},),
        doc=MIXED_DOCS,
        filter={"v": {"$nin": [0, 7], "$gt": -5, "$lt": 20}},
        sort={"v": -1},
        hint="v_-1",
        expected=[[10], [9], [5]],
        msg=("Should return the unlisted numbers in descending order from a " "descending index"),
    ),
    IndexQueryTestCase(
        id="desc_index_not_in_sort_asc",
        indexes=({"key": {"v": -1}, "name": "v_-1"},),
        doc=MIXED_DOCS,
        filter={"v": {"$not": {"$in": [0, 7]}, "$gte": 0}},
        sort={"v": 1},
        hint="v_-1",
        expected=[[9], [10], [11]],
        msg=(
            "Should return the values not in the list in ascending order from a " "descending index"
        ),
    ),
    IndexQueryTestCase(
        id="desc_index_type_list_sort_asc",
        indexes=({"key": {"v": -1}, "name": "v_-1"},),
        doc=MIXED_DOCS,
        filter={"v": {"$type": ["null", "long", "decimal", "object"]}},
        sort={"v": 1},
        hint="v_-1",
        expected=[[1], [8], [10], [18], [19]],
        msg=("Should return the matching types in ascending order from a descending " "index"),
    ),
    IndexQueryTestCase(
        id="desc_index_type_list_sort_desc",
        indexes=({"key": {"v": -1}, "name": "v_-1"},),
        doc=MIXED_DOCS,
        filter={"v": {"$type": ["null", "long", "decimal", "object"]}},
        sort={"v": -1},
        hint="v_-1",
        expected=[[19], [18], [10], [8], [1]],
        msg=("Should return the matching types in descending order from a descending " "index"),
    ),
    IndexQueryTestCase(
        id="desc_index_type_with_bound_sort_desc",
        indexes=({"key": {"v": -1}, "name": "v_-1"},),
        doc=MIXED_DOCS,
        filter={"v": {"$type": "number", "$lt": -1}},
        sort={"v": -1},
        hint="v_-1",
        expected=[[5], [4]],
        msg=(
            "Should return the numbers below the bound in descending order from a "
            "descending index"
        ),
    ),
    IndexQueryTestCase(
        id="desc_index_regex_sort_asc",
        indexes=({"key": {"v": -1}, "name": "v_-1"},),
        doc=MIXED_DOCS,
        filter={"v": {"$regex": "^ca", "$gt": "ca"}},
        sort={"v": 1},
        hint="v_-1",
        expected=[[13], [14]],
        msg=("Should return the prefixed strings in ascending order from a " "descending index"),
    ),
    IndexQueryTestCase(
        id="desc_index_regex_sort_desc",
        indexes=({"key": {"v": -1}, "name": "v_-1"},),
        doc=MIXED_DOCS,
        filter={"v": {"$regex": "^ca", "$lte": "cat"}},
        sort={"v": -1},
        hint="v_-1",
        expected=[[14], [13], [12]],
        msg=("Should return the prefixed strings in descending order from a " "descending index"),
    ),
    IndexQueryTestCase(
        id="desc_index_type_maxkey",
        indexes=({"key": {"v": -1}, "name": "v_-1"},),
        doc=MIXED_DOCS,
        filter={"v": {"$type": ["string", "maxKey"]}},
        sort={"v": -1},
        hint="v_-1",
        expected=[[27], [32], [31], [30], [17], [33], [15], [14], [13], [12], [29], [34], [16]],
        msg=(
            "Should return MaxKey then the strings in descending order from a " "descending index"
        ),
    ),
    IndexQueryTestCase(
        id="desc_index_type_list_with_lower_bound_sort_asc",
        indexes=({"key": {"v": -1}, "name": "v_-1"},),
        doc=MIXED_DOCS,
        filter={"v": {"$type": ["string", "number"], "$gt": 7.2}},
        sort={"v": 1},
        hint="v_-1",
        expected=[[22], [9], [10], [11]],
        msg=(
            "Should return the values above the bound in ascending order from a " "descending index"
        ),
    ),
    IndexQueryTestCase(
        id="desc_index_type_list_with_lower_bound_sort_desc",
        indexes=({"key": {"v": -1}, "name": "v_-1"},),
        doc=MIXED_DOCS,
        filter={"v": {"$type": ["string", "number"], "$gt": 7.2}},
        sort={"v": -1},
        hint="v_-1",
        expected=[[11], [10], [22], [9]],
        msg=(
            "Should return the values above the bound in descending order from a "
            "descending index"
        ),
    ),
    IndexQueryTestCase(
        id="desc_index_type_number_bool_with_upper_bound",
        indexes=({"key": {"v": -1}, "name": "v_-1"},),
        doc=MIXED_DOCS,
        filter={"v": {"$type": ["bool", "number"], "$lt": 1}},
        hint="v_-1",
        expected=[{"_id": 4}, {"_id": 5}, {"_id": 6}],
        msg=(
            "Should return the numbers below the bound from a descending index, not " "the booleans"
        ),
    ),
]


@pytest.mark.parametrize("test", pytest_params(DESCENDING_INDEX_TESTS))
def test_descending_index(collection, test):
    """Test descending index."""
    collection.insert_many(list(test.doc))
    execute_command(collection, {"createIndexes": collection.name, "indexes": list(test.indexes)})
    result = execute_command(collection, find_command(collection, test))
    assertSuccess(
        result,
        test.expected,
        ignore_doc_order=not test.sort,
        transform=sort_groups(list(test.sort)) if test.sort else None,
        msg=test.msg,
    )
