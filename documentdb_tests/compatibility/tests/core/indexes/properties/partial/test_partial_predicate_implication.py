"""Tests that a partial index answers a query only when the query implies the index's
partialFilterExpression."""

import pytest
from bson import MaxKey, MinKey

from documentdb_tests.compatibility.tests.core.indexes.commands.utils.index_test_case import (
    IndexQueryTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

pytestmark = pytest.mark.index

FILLER = tuple({"_id": 1000 + i, "pad": i} for i in range(20))
FILLER_IDS = tuple(d["_id"] for d in FILLER)


def _ids(*ids):
    """Build the expected result: documents projected to _id, in _id order."""
    return [{"_id": i} for i in ids]


_DOCS_1 = (
    {"_id": 1, "x": 3},
    {"_id": 2, "x": None},
    {"_id": 3, "y": 3},
    {"_id": 4, "x": [None]},
    {"_id": 5, "x": MinKey()},
    {"_id": 6, "x": MaxKey()},
    {"_id": 7, "x": 8},
    {"_id": 8, "x": [3, None]},
    {"_id": 9, "x": "q2"},
)

_INDEXES_1 = ({"key": {"x": 1}, "name": "ix", "partialFilterExpression": {"x": {"$exists": True}}},)

_DOCS_2 = (
    {"_id": 1, "x": 4, "y": 4},
    {"_id": 2, "x": 6, "y": 6},
    {"_id": 3, "x": 7, "y": 7},
    {"_id": 4, "x": 9, "y": 9},
    {"_id": 5, "x": 12, "y": 12},
    {"_id": 6, "x": 15, "y": 15},
)

_INDEXES_2 = ({"key": {"x": 1}, "name": "ix", "partialFilterExpression": {"x": {"$gt": 6}}},)

_INDEXES_3 = ({"key": {"x": 1}, "name": "ix", "partialFilterExpression": {"x": {"$gte": 6}}},)

_INDEXES_4 = (
    {"key": {"x": 1, "y": 1}, "name": "ix", "partialFilterExpression": {"x": {"$lt": 12}}},
)

_INDEXES_5 = ({"key": {"x": 1}, "name": "ix", "partialFilterExpression": {"x": {"$lte": 12}}},)


# Property [Exists Predicate]: an $exists:true filter expression holds every document with the
# field, null included; queries that also match a missing field cannot be answered from it alone,
# so they return the full answer.
EXISTS_PREDICATE_TESTS: list[IndexQueryTestCase] = [
    IndexQueryTestCase(
        id="exists_lt_value",
        indexes=_INDEXES_1,
        doc=_DOCS_1,
        filter={"x": {"$lt": 9}},
        hint="ix",
        expected=_ids(1, 7, 8),
        msg="Should return the documents below the bound through the hinted $exists index",
    ),
    IndexQueryTestCase(
        id="exists_gte_value",
        indexes=_INDEXES_1,
        doc=_DOCS_1,
        filter={"x": {"$gte": 3}},
        hint="ix",
        expected=_ids(1, 7, 8),
        msg="Should return the documents at or above the bound through the hinted $exists index",
    ),
    IndexQueryTestCase(
        id="exists_eq_value",
        indexes=_INDEXES_1,
        doc=_DOCS_1,
        filter={"x": 8},
        hint="ix",
        expected=_ids(7),
        msg="Should return the equal document through the hinted $exists index",
    ),
    IndexQueryTestCase(
        id="exists_in_values",
        indexes=_INDEXES_1,
        doc=_DOCS_1,
        filter={"x": {"$in": [3, 8]}},
        hint="ix",
        expected=_ids(1, 7, 8),
        msg="Should return the documents holding either value through the hinted $exists index",
    ),
    IndexQueryTestCase(
        id="exists_all_values",
        indexes=_INDEXES_1,
        doc=_DOCS_1,
        filter={"x": {"$all": [3]}},
        hint="ix",
        expected=_ids(1, 8),
        msg="Should return the documents holding the value through the hinted $exists index",
    ),
    IndexQueryTestCase(
        id="exists_all_with_null",
        indexes=_INDEXES_1,
        doc=_DOCS_1,
        filter={"x": {"$all": [3, None]}},
        hint="ix",
        expected=_ids(8),
        msg="Should return the array holding both the value and null",
    ),
    IndexQueryTestCase(
        id="exists_ne_null",
        indexes=_INDEXES_1,
        doc=_DOCS_1,
        filter={"x": {"$ne": None}},
        expected=_ids(1, 5, 6, 7, 9),
        msg="Should return the documents whose field is neither null nor missing",
    ),
    IndexQueryTestCase(
        id="exists_nin_null",
        indexes=_INDEXES_1,
        doc=_DOCS_1,
        filter={"x": {"$nin": [None]}},
        expected=_ids(1, 5, 6, 7, 9),
        msg="Should return the documents whose field is neither null nor missing",
    ),
    IndexQueryTestCase(
        id="exists_type_int",
        indexes=_INDEXES_1,
        doc=_DOCS_1,
        filter={"x": {"$type": "int"}},
        hint="ix",
        expected=_ids(1, 7, 8),
        msg="Should return the documents holding an int through the hinted $exists index",
    ),
    IndexQueryTestCase(
        id="exists_exists_true",
        indexes=_INDEXES_1,
        doc=_DOCS_1,
        filter={"x": {"$exists": True}},
        hint="ix",
        expected=_ids(1, 2, 4, 5, 6, 7, 8, 9),
        msg="Should return every document with the field, null included",
    ),
    IndexQueryTestCase(
        id="exists_regex_prefix",
        indexes=_INDEXES_1,
        doc=_DOCS_1,
        filter={"x": {"$regex": "^q"}},
        hint="ix",
        expected=_ids(9),
        msg="Should return the string with the prefix through the hinted $exists index",
    ),
    IndexQueryTestCase(
        id="exists_eq_null",
        indexes=_INDEXES_1,
        doc=_DOCS_1,
        filter={"x": None},
        expected=_ids(2, 3, 4, 8, *FILLER_IDS),
        msg="Should return the null values and the documents missing the field",
    ),
    IndexQueryTestCase(
        id="exists_in_with_null",
        indexes=_INDEXES_1,
        doc=_DOCS_1,
        filter={"x": {"$in": [3, None]}},
        expected=_ids(1, 2, 3, 4, 8, *FILLER_IDS),
        msg="Should return the value, the nulls and the documents missing the field",
    ),
    IndexQueryTestCase(
        id="exists_ne_value",
        indexes=_INDEXES_1,
        doc=_DOCS_1,
        filter={"x": {"$ne": 3}},
        expected=_ids(2, 3, 4, 5, 6, 7, 9, *FILLER_IDS),
        msg="Should return every document not holding the value, missing fields included",
    ),
    IndexQueryTestCase(
        id="exists_nin_value",
        indexes=_INDEXES_1,
        doc=_DOCS_1,
        filter={"x": {"$nin": [3]}},
        expected=_ids(2, 3, 4, 5, 6, 7, 9, *FILLER_IDS),
        msg="Should return every document not holding the value, missing fields included",
    ),
    IndexQueryTestCase(
        id="exists_nin_value_and_null",
        indexes=_INDEXES_1,
        doc=_DOCS_1,
        filter={"x": {"$nin": [3, None]}},
        expected=_ids(5, 6, 7, 9),
        msg="Should return the documents holding neither the value nor null",
    ),
    IndexQueryTestCase(
        id="exists_exists_false",
        indexes=_INDEXES_1,
        doc=_DOCS_1,
        filter={"x": {"$exists": False}},
        expected=_ids(3, *FILLER_IDS),
        msg="Should return the documents missing the field",
    ),
    IndexQueryTestCase(
        id="exists_eq_array_value",
        indexes=_INDEXES_1,
        doc=_DOCS_1,
        filter={"x": [3, None]},
        hint="ix",
        expected=_ids(8),
        msg="Should return the document whose whole array equals the value",
    ),
]

# Property [Comparison Predicate]: a comparison filter expression is implied by a clause on the
# same field whose matches all satisfy it; other clauses run without the hint and return the full
# answer.
COMPARISON_PREDICATE_TESTS: list[IndexQueryTestCase] = [
    IndexQueryTestCase(
        id="gt_pred_gt_above",
        indexes=_INDEXES_2,
        doc=_DOCS_2,
        filter={"x": {"$gt": 7}},
        hint="ix",
        expected=_ids(4, 5, 6),
        msg="Should return the documents above a bound higher than the filter expression's",
    ),
    IndexQueryTestCase(
        id="gt_pred_gte_above",
        indexes=_INDEXES_2,
        doc=_DOCS_2,
        filter={"x": {"$gte": 7}},
        hint="ix",
        expected=_ids(3, 4, 5, 6),
        msg="Should return the documents at or above a bound inside the filter expression",
    ),
    IndexQueryTestCase(
        id="gt_pred_eq_above",
        indexes=_INDEXES_2,
        doc=_DOCS_2,
        filter={"x": 7},
        hint="ix",
        expected=_ids(3),
        msg="Should return the equal document inside the filter expression",
    ),
    IndexQueryTestCase(
        id="gt_pred_gt_same_bound",
        indexes=_INDEXES_2,
        doc=_DOCS_2,
        filter={"x": {"$gt": 6}},
        hint="ix",
        expected=_ids(3, 4, 5, 6),
        msg="Should return the documents above the same bound",
    ),
    IndexQueryTestCase(
        id="gt_pred_gte_same_bound",
        indexes=_INDEXES_2,
        doc=_DOCS_2,
        filter={"x": {"$gte": 6}},
        expected=_ids(2, 3, 4, 5, 6),
        msg="Should return the bound document too, which the filter expression excludes",
    ),
    IndexQueryTestCase(
        id="gt_pred_eq_bound",
        indexes=_INDEXES_2,
        doc=_DOCS_2,
        filter={"x": 6},
        expected=_ids(2),
        msg="Should return the document equal to the excluded bound",
    ),
    IndexQueryTestCase(
        id="gte_pred_gte_same_bound",
        indexes=_INDEXES_3,
        doc=_DOCS_2,
        filter={"x": {"$gte": 6}},
        hint="ix",
        expected=_ids(2, 3, 4, 5, 6),
        msg="Should return the documents at or above the same bound",
    ),
    IndexQueryTestCase(
        id="gte_pred_gt_same_bound",
        indexes=_INDEXES_3,
        doc=_DOCS_2,
        filter={"x": {"$gt": 6}},
        hint="ix",
        expected=_ids(3, 4, 5, 6),
        msg="Should return the documents above the inclusive bound",
    ),
    IndexQueryTestCase(
        id="gte_pred_eq_bound",
        indexes=_INDEXES_3,
        doc=_DOCS_2,
        filter={"x": 6},
        hint="ix",
        expected=_ids(2),
        msg="Should return the document at the inclusive bound",
    ),
    IndexQueryTestCase(
        id="gte_pred_gte_below",
        indexes=_INDEXES_3,
        doc=_DOCS_2,
        filter={"x": {"$gte": 5}},
        expected=_ids(2, 3, 4, 5, 6),
        msg="Should return every document at or above a bound below the filter expression's",
    ),
    IndexQueryTestCase(
        id="gte_pred_eq_below",
        indexes=_INDEXES_3,
        doc=_DOCS_2,
        filter={"x": 4},
        expected=_ids(1),
        msg="Should return the document below the filter expression",
    ),
    IndexQueryTestCase(
        id="lt_pred_lte_below",
        indexes=_INDEXES_4,
        doc=_DOCS_2,
        filter={"x": {"$lte": 9}},
        hint="ix",
        expected=_ids(1, 2, 3, 4),
        msg="Should return the documents at or below a bound inside the filter expression",
    ),
    IndexQueryTestCase(
        id="lt_pred_lt_same_bound",
        indexes=_INDEXES_4,
        doc=_DOCS_2,
        filter={"x": {"$lt": 12}},
        hint="ix",
        expected=_ids(1, 2, 3, 4),
        msg="Should return the documents below the same bound",
    ),
    IndexQueryTestCase(
        id="lt_pred_eq_below",
        indexes=_INDEXES_4,
        doc=_DOCS_2,
        filter={"x": 9},
        hint="ix",
        expected=_ids(4),
        msg="Should return the equal document inside the filter expression",
    ),
    IndexQueryTestCase(
        id="lt_pred_lt_above",
        indexes=_INDEXES_4,
        doc=_DOCS_2,
        filter={"x": {"$lt": 13}},
        expected=_ids(1, 2, 3, 4, 5),
        msg="Should return the bound document too, which the filter expression excludes",
    ),
    IndexQueryTestCase(
        id="lt_pred_lte_bound",
        indexes=_INDEXES_4,
        doc=_DOCS_2,
        filter={"x": {"$lte": 12}},
        expected=_ids(1, 2, 3, 4, 5),
        msg="Should return the document at the excluded bound",
    ),
    IndexQueryTestCase(
        id="lt_pred_eq_bound",
        indexes=_INDEXES_4,
        doc=_DOCS_2,
        filter={"x": 12},
        expected=_ids(5),
        msg="Should return the document equal to the excluded bound",
    ),
    IndexQueryTestCase(
        id="lte_pred_lte_same_bound",
        indexes=_INDEXES_5,
        doc=_DOCS_2,
        filter={"x": {"$lte": 12}},
        hint="ix",
        expected=_ids(1, 2, 3, 4, 5),
        msg="Should return the documents at or below the same bound",
    ),
    IndexQueryTestCase(
        id="lte_pred_lt_same_bound",
        indexes=_INDEXES_5,
        doc=_DOCS_2,
        filter={"x": {"$lt": 12}},
        hint="ix",
        expected=_ids(1, 2, 3, 4),
        msg="Should return the documents below the inclusive bound",
    ),
    IndexQueryTestCase(
        id="lte_pred_eq_bound",
        indexes=_INDEXES_5,
        doc=_DOCS_2,
        filter={"x": 12},
        hint="ix",
        expected=_ids(5),
        msg="Should return the document at the inclusive bound",
    ),
    IndexQueryTestCase(
        id="lte_pred_lt_above",
        indexes=_INDEXES_5,
        doc=_DOCS_2,
        filter={"x": {"$lt": 13}},
        expected=_ids(1, 2, 3, 4, 5),
        msg="Should return every document below a bound above the filter expression's",
    ),
    IndexQueryTestCase(
        id="lte_pred_eq_above",
        indexes=_INDEXES_5,
        doc=_DOCS_2,
        filter={"x": 15},
        expected=_ids(6),
        msg="Should return the document above the filter expression",
    ),
]

ALL_TESTS = EXISTS_PREDICATE_TESTS + COMPARISON_PREDICATE_TESTS


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_partial_predicate_implication(collection, test):
    """Test partial index results by how the query relates to the filter expression."""
    collection.insert_many(list(test.doc) + list(FILLER))
    collection.database.command({"createIndexes": collection.name, "indexes": list(test.indexes)})
    if test.command_options:
        pipeline = list(test.command_options["pipeline"]) + [{"$sort": {"_id": 1}}]
        cmd = {"aggregate": collection.name, "pipeline": pipeline, "cursor": {}}
    else:
        cmd = {
            "find": collection.name,
            "filter": test.filter,
            "projection": {"_id": 1},
            "sort": {"_id": 1},
        }
        if test.hint is not None:
            cmd["hint"] = test.hint
    if test.collation:
        cmd["collation"] = test.collation
    result = execute_command(collection, cmd)
    assertResult(result, expected=test.expected, error_code=test.error_code, msg=test.msg)
