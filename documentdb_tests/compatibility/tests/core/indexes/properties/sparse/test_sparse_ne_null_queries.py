"""Tests for not-equal-to-null queries on sparse indexes.

Covers single-field, compound and dotted sparse indexes, $elemMatch, stored
undefined values, and not-equal-to-null combined with exists conditions
under $nor, $not and $or.
"""

import pytest

from documentdb_tests.compatibility.tests.core.indexes.commands.utils.index_test_case import (
    IndexQueryTestCase,
)
from documentdb_tests.compatibility.tests.core.indexes.utils.range_scan_data import (
    SPARSE_DOCS,
    SPARSE_ELEMENT_DOCS,
    SPARSE_EXISTS_DOCS,
    SPARSE_PAIR_DOCS,
    SPARSE_PATH_DOCS,
    find_command,
)
from documentdb_tests.framework.assertions import assertSuccess
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

pytestmark = pytest.mark.index


# Property [Sparse Negation Of Null]
SPARSE_NEGATION_OF_NULL_TESTS: list[IndexQueryTestCase] = [
    IndexQueryTestCase(
        id="sparse_ne_null",
        indexes=({"key": {"s": 1}, "name": "s_1", "sparse": True},),
        doc=SPARSE_DOCS,
        filter={"s": {"$ne": None}},
        expected=[{"_id": 1}, {"_id": 2}, {"_id": 5}, {"_id": 7}, {"_id": 8}],
        msg=("Should return the non-null values the sparse index holds, undefined " "included"),
    ),
    IndexQueryTestCase(
        id="sparse_ne_null_hinted",
        indexes=({"key": {"s": 1}, "name": "s_1", "sparse": True},),
        doc=SPARSE_DOCS,
        filter={"s": {"$ne": None}},
        hint="s_1",
        expected=[{"_id": 1}, {"_id": 2}, {"_id": 5}, {"_id": 7}, {"_id": 8}],
        msg="Should return the same non-null values through the hinted sparse index",
    ),
    IndexQueryTestCase(
        id="sparse_elemmatch_ne_null",
        indexes=({"key": {"s": 1}, "name": "s_1", "sparse": True},),
        doc=SPARSE_DOCS,
        filter={"s": {"$elemMatch": {"$ne": None}}},
        hint="s_1",
        expected=[{"_id": 5}, {"_id": 8}],
        msg="Should return the arrays with a non-null element",
    ),
    IndexQueryTestCase(
        id="sparse_compound_ne_null_lead",
        indexes=({"key": {"s": 1, "t": 1}, "name": "s_1_t_1", "sparse": True},),
        doc=SPARSE_PAIR_DOCS,
        filter={"s": {"$ne": None}},
        hint="s_1_t_1",
        expected=[{"_id": 1}, {"_id": 2}, {"_id": 5}, {"_id": 6}, {"_id": 7}, {"_id": 8}],
        msg=("Should return the non-null first-column values of the sparse compound " "index"),
    ),
    IndexQueryTestCase(
        id="sparse_compound_ne_null_trail",
        indexes=({"key": {"t": 1, "s": 1}, "name": "t_1_s_1", "sparse": True},),
        doc=SPARSE_PAIR_DOCS,
        filter={"t": 1, "s": {"$ne": None}},
        hint="t_1_s_1",
        expected=[{"_id": 1}, {"_id": 2}, {"_id": 6}, {"_id": 7}, {"_id": 8}],
        msg="Should return the non-null second-column values under the equality",
    ),
    IndexQueryTestCase(
        id="sparse_nested_path_ne_null",
        indexes=({"key": {"s.m.n.o": 1}, "name": "s.m.n.o_1", "sparse": True},),
        doc=SPARSE_PATH_DOCS,
        filter={"s.m.n.o": {"$ne": None}},
        hint="s.m.n.o_1",
        expected=[{"_id": 1}, {"_id": 2}, {"_id": 5}, {"_id": 7}],
        msg="Should return the non-null values of the dotted path",
    ),
]


@pytest.mark.parametrize("test", pytest_params(SPARSE_NEGATION_OF_NULL_TESTS))
def test_sparse_negation_of_null(collection, test):
    """Test sparse negation of null."""
    collection.insert_many(list(test.doc))
    execute_command(collection, {"createIndexes": collection.name, "indexes": list(test.indexes)})
    result = execute_command(collection, find_command(collection, test))
    assertSuccess(result, test.expected, ignore_doc_order=True, msg=test.msg)


# Property [Sparse Negation Of Null With Exists]
SPARSE_NEGATION_OF_NULL_WITH_EXISTS_TESTS: list[IndexQueryTestCase] = [
    IndexQueryTestCase(
        id="sparse_exists_true_and_ne_null",
        indexes=({"key": {"s": 1}, "name": "s_1", "sparse": True},),
        doc=SPARSE_EXISTS_DOCS,
        filter={"s": {"$exists": True}, "$and": [{"s": {"$ne": None}}]},
        hint="s_1",
        expected=[{"_id": 2}, {"_id": 3}],
        msg="Should return the documents that have a non-null value",
    ),
    IndexQueryTestCase(
        id="sparse_nor_missing_and_ne_null",
        indexes=({"key": {"s": 1}, "name": "s_1", "sparse": True},),
        doc=SPARSE_EXISTS_DOCS,
        filter={"$nor": [{"s": {"$exists": False}}], "$and": [{"s": {"$ne": None}}]},
        hint="s_1",
        expected=[{"_id": 2}, {"_id": 3}],
        msg="Should return the documents that have a non-null value",
    ),
    IndexQueryTestCase(
        id="sparse_nor_missing_subfield_and_ne_null",
        indexes=({"key": {"s": 1}, "name": "s_1", "sparse": True},),
        doc=SPARSE_EXISTS_DOCS,
        filter={"$nor": [{"s.k": {"$exists": False}}], "$and": [{"s": {"$ne": None}}]},
        hint="s_1",
        expected=[{"_id": 3}],
        msg="Should return the document whose value has the subfield",
    ),
    IndexQueryTestCase(
        id="sparse_not_missing_and_ne_null",
        indexes=({"key": {"s": 1}, "name": "s_1", "sparse": True},),
        doc=SPARSE_EXISTS_DOCS,
        filter={"s": {"$not": {"$exists": False}}, "$and": [{"s": {"$ne": None}}]},
        hint="s_1",
        expected=[{"_id": 2}, {"_id": 3}],
        msg="Should return the documents that have a non-null value",
    ),
    IndexQueryTestCase(
        id="sparse_nor_other_field_missing_and_ne_null",
        indexes=({"key": {"s": 1}, "name": "s_1", "sparse": True},),
        doc=SPARSE_EXISTS_DOCS,
        filter={"$nor": [{"t": {"$exists": False}}], "$and": [{"s": {"$ne": None}}]},
        hint="s_1",
        expected=[{"_id": 3}],
        msg="Should return the document that also has the other field",
    ),
    IndexQueryTestCase(
        id="sparse_or_exists_and_ne_null",
        indexes=({"key": {"s": 1}, "name": "s_1", "sparse": True},),
        doc=SPARSE_EXISTS_DOCS,
        filter={"$or": [{"s": {"$exists": True}}], "$and": [{"s": {"$ne": None}}]},
        hint="s_1",
        expected=[{"_id": 2}, {"_id": 3}],
        msg="Should return the documents that have a non-null value",
    ),
    IndexQueryTestCase(
        id="sparse_elemmatch_exists_and_ne_null",
        indexes=({"key": {"s.k": 1}, "name": "s.k_1", "sparse": True},),
        doc=SPARSE_ELEMENT_DOCS,
        filter={"s": {"$elemMatch": {"k": {"$exists": True}}}, "$and": [{"s.k": {"$ne": None}}]},
        hint="s.k_1",
        expected=[{"_id": 2}, {"_id": 3}],
        msg="Should return the arrays whose elements hold the subfield",
    ),
    IndexQueryTestCase(
        id="sparse_dotted_elemmatch_not_missing_and_ne_null",
        indexes=({"key": {"s.k": 1}, "name": "s.k_1", "sparse": True},),
        doc=SPARSE_ELEMENT_DOCS,
        filter={
            "s.k": {"$elemMatch": {"$not": {"$exists": False}}},
            "$and": [{"s.k": {"$ne": None}}],
        },
        hint="s.k_1",
        expected=[{"_id": 3}],
        msg="Should return the document whose dotted value is an array",
    ),
    IndexQueryTestCase(
        id="sparse_dotted_elemmatch_gt_not_missing_and_ne_null",
        indexes=({"key": {"s.k": 1}, "name": "s.k_1", "sparse": True},),
        doc=SPARSE_ELEMENT_DOCS,
        filter={
            "s.k": {"$elemMatch": {"$gt": 0, "$not": {"$exists": False}}},
            "$and": [{"s.k": {"$ne": None}}],
        },
        hint="s.k_1",
        expected=[{"_id": 3}],
        msg="Should return the document with a positive array element",
    ),
]


@pytest.mark.parametrize("test", pytest_params(SPARSE_NEGATION_OF_NULL_WITH_EXISTS_TESTS))
def test_sparse_negation_of_null_with_exists(collection, test):
    """Test sparse negation of null with exists."""
    collection.insert_many(list(test.doc))
    execute_command(collection, {"createIndexes": collection.name, "indexes": list(test.indexes)})
    result = execute_command(collection, find_command(collection, test))
    assertSuccess(result, test.expected, ignore_doc_order=True, msg=test.msg)
