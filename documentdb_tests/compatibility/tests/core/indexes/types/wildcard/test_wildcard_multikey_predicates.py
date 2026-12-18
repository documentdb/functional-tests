"""Tests wildcard indexes over multikey paths: ranges, $elemMatch, nested arrays, scoped and
projected index forms, $exists and $or."""

import pytest

from documentdb_tests.compatibility.tests.core.indexes.commands.utils.index_test_case import (
    IndexQueryTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

pytestmark = pytest.mark.index


def _ids(*ids):
    """Build the expected result: documents projected to _id, in _id order."""
    return [{"_id": i} for i in ids]


_DOCS_1 = (
    {"_id": 1, "a": [1, 10], "n": {"p": [1, 10], "q": [{"r": 2}, {"r": 20}]}},
    {"_id": 2, "a": [3, 4], "n": {"p": 5, "q": {"r": 5}}},
    {"_id": 3, "a": 20, "n": [{"p": [{"q": [{"r": [{"s": [1, 20]}]}]}]}]},
    {"_id": 4, "n": {"p": {"q": [{"r": {"s": 4}}]}}},
)

_INDEXES_1 = ({"key": {"$**": 1}, "name": "wc"},)

_INDEXES_2 = ({"key": {"a.$**": 1}, "name": "wc"},)

_INDEXES_3 = ({"key": {"n.$**": 1}, "name": "wc"},)

_INDEXES_4 = ({"key": {"n.p.$**": 1}, "name": "wc"},)

_INDEXES_5 = ({"key": {"n.q.$**": 1}, "name": "wc"},)

_INDEXES_6 = ({"key": {"$**": 1}, "name": "wc", "wildcardProjection": {"a": 1}},)

_INDEXES_7 = ({"key": {"$**": 1}, "name": "wc", "wildcardProjection": {"n": 1}},)

_INDEXES_8 = ({"key": {"$**": 1}, "name": "wc", "wildcardProjection": {"n.q": 1}},)

_INDEXES_9 = ({"key": {"$**": 1}, "name": "wc", "wildcardProjection": {"a": 0}},)

_INDEXES_10 = ({"key": {"$**": 1}, "name": "wc", "wildcardProjection": {"n": 0}},)

_INDEXES_11 = ({"key": {"$**": 1}, "name": "wc", "wildcardProjection": {"n.p": 0}},)

_INDEXES_12 = ({"key": {"$**": 1, "o": 1}, "name": "wc", "wildcardProjection": {"o": 0}},)

_INDEXES_13 = ({"key": {"$**": -1, "o": 1}, "name": "wc", "wildcardProjection": {"o": 0}},)

_INDEXES_14 = ({"key": {"a.$**": 1, "o": 1}, "name": "wc"},)

_DOCS_2 = (
    {"_id": 1, "a": [{"b": 1, "c": 2}, {"b": 2}]},
    {"_id": 2, "a": [{"b": 1}, {"c": 2}]},
)


# Property [Wildcard Multikey Paths]: every wildcard index form returns what a collection scan
# returns over array paths.
WILDCARD_MULTIKEY_PATHS_TESTS: list[IndexQueryTestCase] = [
    IndexQueryTestCase(
        id="range_on_multikey_path",
        indexes=_INDEXES_1,
        doc=_DOCS_1,
        filter={"a": {"$gt": 2, "$lt": 9}},
        expected=_ids(1, 2),
        msg="Should match when different elements satisfy each bound",
    ),
    IndexQueryTestCase(
        id="elemmatch_range_on_multikey_path",
        indexes=_INDEXES_1,
        doc=_DOCS_1,
        filter={"a": {"$elemMatch": {"$gt": 2, "$lt": 9}}},
        expected=_ids(2),
        msg="Should match only when one element satisfies both bounds",
    ),
    IndexQueryTestCase(
        id="nested_range_on_multikey_path",
        indexes=_INDEXES_1,
        doc=_DOCS_1,
        filter={"n.p.q.r.s": {"$gt": 2, "$lt": 9}},
        expected=_ids(3, 4),
        msg="Should match a range on a deep path through arrays",
    ),
    IndexQueryTestCase(
        id="nested_elemmatch_range",
        indexes=_INDEXES_1,
        doc=_DOCS_1,
        filter={"n.p.q": {"$elemMatch": {"r.s": {"$gt": 2, "$lt": 9}}}},
        expected=_ids(3, 4),
        msg="Should match only when one deep element satisfies both bounds",
    ),
    IndexQueryTestCase(
        id="scoped_index_results_a_q0",
        indexes=_INDEXES_2,
        doc=_DOCS_1,
        filter={"a": {"$gt": 2, "$lt": 9}},
        expected=_ids(1, 2),
        msg="Should return what a collection scan returns for the query",
    ),
    IndexQueryTestCase(
        id="scoped_index_results_a_q1",
        indexes=_INDEXES_2,
        doc=_DOCS_1,
        filter={"n.p": {"$gte": 5}},
        expected=_ids(1, 2),
        msg="Should return what a collection scan returns for the query",
    ),
    IndexQueryTestCase(
        id="scoped_index_results_a_q2",
        indexes=_INDEXES_2,
        doc=_DOCS_1,
        filter={"n.q.r": {"$lt": 10}},
        expected=_ids(1, 2),
        msg="Should return what a collection scan returns for the query",
    ),
    IndexQueryTestCase(
        id="scoped_index_results_n_q0",
        indexes=_INDEXES_3,
        doc=_DOCS_1,
        filter={"a": {"$gt": 2, "$lt": 9}},
        expected=_ids(1, 2),
        msg="Should return what a collection scan returns for the query",
    ),
    IndexQueryTestCase(
        id="scoped_index_results_n_q1",
        indexes=_INDEXES_3,
        doc=_DOCS_1,
        filter={"n.p": {"$gte": 5}},
        expected=_ids(1, 2),
        msg="Should return what a collection scan returns for the query",
    ),
    IndexQueryTestCase(
        id="scoped_index_results_n_q2",
        indexes=_INDEXES_3,
        doc=_DOCS_1,
        filter={"n.q.r": {"$lt": 10}},
        expected=_ids(1, 2),
        msg="Should return what a collection scan returns for the query",
    ),
    IndexQueryTestCase(
        id="scoped_index_results_np_q0",
        indexes=_INDEXES_4,
        doc=_DOCS_1,
        filter={"a": {"$gt": 2, "$lt": 9}},
        expected=_ids(1, 2),
        msg="Should return what a collection scan returns for the query",
    ),
    IndexQueryTestCase(
        id="scoped_index_results_np_q1",
        indexes=_INDEXES_4,
        doc=_DOCS_1,
        filter={"n.p": {"$gte": 5}},
        expected=_ids(1, 2),
        msg="Should return what a collection scan returns for the query",
    ),
    IndexQueryTestCase(
        id="scoped_index_results_np_q2",
        indexes=_INDEXES_4,
        doc=_DOCS_1,
        filter={"n.q.r": {"$lt": 10}},
        expected=_ids(1, 2),
        msg="Should return what a collection scan returns for the query",
    ),
    IndexQueryTestCase(
        id="scoped_index_results_nq_q0",
        indexes=_INDEXES_5,
        doc=_DOCS_1,
        filter={"a": {"$gt": 2, "$lt": 9}},
        expected=_ids(1, 2),
        msg="Should return what a collection scan returns for the query",
    ),
    IndexQueryTestCase(
        id="scoped_index_results_nq_q1",
        indexes=_INDEXES_5,
        doc=_DOCS_1,
        filter={"n.p": {"$gte": 5}},
        expected=_ids(1, 2),
        msg="Should return what a collection scan returns for the query",
    ),
    IndexQueryTestCase(
        id="scoped_index_results_nq_q2",
        indexes=_INDEXES_5,
        doc=_DOCS_1,
        filter={"n.q.r": {"$lt": 10}},
        expected=_ids(1, 2),
        msg="Should return what a collection scan returns for the query",
    ),
    IndexQueryTestCase(
        id="inclusion_projection_results_a_q0",
        indexes=_INDEXES_6,
        doc=_DOCS_1,
        filter={"a": {"$gt": 2, "$lt": 9}},
        expected=_ids(1, 2),
        msg="Should return what a collection scan returns for the query",
    ),
    IndexQueryTestCase(
        id="inclusion_projection_results_a_q1",
        indexes=_INDEXES_6,
        doc=_DOCS_1,
        filter={"n.p": {"$gte": 5}},
        expected=_ids(1, 2),
        msg="Should return what a collection scan returns for the query",
    ),
    IndexQueryTestCase(
        id="inclusion_projection_results_a_q2",
        indexes=_INDEXES_6,
        doc=_DOCS_1,
        filter={"n.q.r": {"$lt": 10}},
        expected=_ids(1, 2),
        msg="Should return what a collection scan returns for the query",
    ),
    IndexQueryTestCase(
        id="inclusion_projection_results_n_q0",
        indexes=_INDEXES_7,
        doc=_DOCS_1,
        filter={"a": {"$gt": 2, "$lt": 9}},
        expected=_ids(1, 2),
        msg="Should return what a collection scan returns for the query",
    ),
    IndexQueryTestCase(
        id="inclusion_projection_results_n_q1",
        indexes=_INDEXES_7,
        doc=_DOCS_1,
        filter={"n.p": {"$gte": 5}},
        expected=_ids(1, 2),
        msg="Should return what a collection scan returns for the query",
    ),
    IndexQueryTestCase(
        id="inclusion_projection_results_n_q2",
        indexes=_INDEXES_7,
        doc=_DOCS_1,
        filter={"n.q.r": {"$lt": 10}},
        expected=_ids(1, 2),
        msg="Should return what a collection scan returns for the query",
    ),
    IndexQueryTestCase(
        id="inclusion_projection_results_nq_q0",
        indexes=_INDEXES_8,
        doc=_DOCS_1,
        filter={"a": {"$gt": 2, "$lt": 9}},
        expected=_ids(1, 2),
        msg="Should return what a collection scan returns for the query",
    ),
    IndexQueryTestCase(
        id="inclusion_projection_results_nq_q1",
        indexes=_INDEXES_8,
        doc=_DOCS_1,
        filter={"n.p": {"$gte": 5}},
        expected=_ids(1, 2),
        msg="Should return what a collection scan returns for the query",
    ),
    IndexQueryTestCase(
        id="inclusion_projection_results_nq_q2",
        indexes=_INDEXES_8,
        doc=_DOCS_1,
        filter={"n.q.r": {"$lt": 10}},
        expected=_ids(1, 2),
        msg="Should return what a collection scan returns for the query",
    ),
    IndexQueryTestCase(
        id="exclusion_projection_results_a_q0",
        indexes=_INDEXES_9,
        doc=_DOCS_1,
        filter={"a": {"$gt": 2, "$lt": 9}},
        expected=_ids(1, 2),
        msg="Should return what a collection scan returns for the query",
    ),
    IndexQueryTestCase(
        id="exclusion_projection_results_a_q1",
        indexes=_INDEXES_9,
        doc=_DOCS_1,
        filter={"n.p": {"$gte": 5}},
        expected=_ids(1, 2),
        msg="Should return what a collection scan returns for the query",
    ),
    IndexQueryTestCase(
        id="exclusion_projection_results_a_q2",
        indexes=_INDEXES_9,
        doc=_DOCS_1,
        filter={"n.q.r": {"$lt": 10}},
        expected=_ids(1, 2),
        msg="Should return what a collection scan returns for the query",
    ),
    IndexQueryTestCase(
        id="exclusion_projection_results_n_q0",
        indexes=_INDEXES_10,
        doc=_DOCS_1,
        filter={"a": {"$gt": 2, "$lt": 9}},
        expected=_ids(1, 2),
        msg="Should return what a collection scan returns for the query",
    ),
    IndexQueryTestCase(
        id="exclusion_projection_results_n_q1",
        indexes=_INDEXES_10,
        doc=_DOCS_1,
        filter={"n.p": {"$gte": 5}},
        expected=_ids(1, 2),
        msg="Should return what a collection scan returns for the query",
    ),
    IndexQueryTestCase(
        id="exclusion_projection_results_n_q2",
        indexes=_INDEXES_10,
        doc=_DOCS_1,
        filter={"n.q.r": {"$lt": 10}},
        expected=_ids(1, 2),
        msg="Should return what a collection scan returns for the query",
    ),
    IndexQueryTestCase(
        id="exclusion_projection_results_np_q0",
        indexes=_INDEXES_11,
        doc=_DOCS_1,
        filter={"a": {"$gt": 2, "$lt": 9}},
        expected=_ids(1, 2),
        msg="Should return what a collection scan returns for the query",
    ),
    IndexQueryTestCase(
        id="exclusion_projection_results_np_q1",
        indexes=_INDEXES_11,
        doc=_DOCS_1,
        filter={"n.p": {"$gte": 5}},
        expected=_ids(1, 2),
        msg="Should return what a collection scan returns for the query",
    ),
    IndexQueryTestCase(
        id="exclusion_projection_results_np_q2",
        indexes=_INDEXES_11,
        doc=_DOCS_1,
        filter={"n.q.r": {"$lt": 10}},
        expected=_ids(1, 2),
        msg="Should return what a collection scan returns for the query",
    ),
    IndexQueryTestCase(
        id="compound_wildcard_results_asc_q0",
        indexes=_INDEXES_12,
        doc=_DOCS_1,
        filter={"a": {"$gt": 2, "$lt": 9}},
        expected=_ids(1, 2),
        msg="Should return what a collection scan returns for the query",
    ),
    IndexQueryTestCase(
        id="compound_wildcard_results_asc_q1",
        indexes=_INDEXES_12,
        doc=_DOCS_1,
        filter={"n.p": {"$gte": 5}},
        expected=_ids(1, 2),
        msg="Should return what a collection scan returns for the query",
    ),
    IndexQueryTestCase(
        id="compound_wildcard_results_asc_q2",
        indexes=_INDEXES_12,
        doc=_DOCS_1,
        filter={"n.q.r": {"$lt": 10}},
        expected=_ids(1, 2),
        msg="Should return what a collection scan returns for the query",
    ),
    IndexQueryTestCase(
        id="compound_wildcard_results_desc_q0",
        indexes=_INDEXES_13,
        doc=_DOCS_1,
        filter={"a": {"$gt": 2, "$lt": 9}},
        expected=_ids(1, 2),
        msg="Should return what a collection scan returns for the query",
    ),
    IndexQueryTestCase(
        id="compound_wildcard_results_desc_q1",
        indexes=_INDEXES_13,
        doc=_DOCS_1,
        filter={"n.p": {"$gte": 5}},
        expected=_ids(1, 2),
        msg="Should return what a collection scan returns for the query",
    ),
    IndexQueryTestCase(
        id="compound_wildcard_results_desc_q2",
        indexes=_INDEXES_13,
        doc=_DOCS_1,
        filter={"n.q.r": {"$lt": 10}},
        expected=_ids(1, 2),
        msg="Should return what a collection scan returns for the query",
    ),
    IndexQueryTestCase(
        id="compound_wildcard_results_scoped_q0",
        indexes=_INDEXES_14,
        doc=_DOCS_1,
        filter={"a": {"$gt": 2, "$lt": 9}},
        expected=_ids(1, 2),
        msg="Should return what a collection scan returns for the query",
    ),
    IndexQueryTestCase(
        id="compound_wildcard_results_scoped_q1",
        indexes=_INDEXES_14,
        doc=_DOCS_1,
        filter={"n.p": {"$gte": 5}},
        expected=_ids(1, 2),
        msg="Should return what a collection scan returns for the query",
    ),
    IndexQueryTestCase(
        id="compound_wildcard_results_scoped_q2",
        indexes=_INDEXES_14,
        doc=_DOCS_1,
        filter={"n.q.r": {"$lt": 10}},
        expected=_ids(1, 2),
        msg="Should return what a collection scan returns for the query",
    ),
    IndexQueryTestCase(
        id="exists_on_multikey_path",
        indexes=_INDEXES_1,
        doc=_DOCS_1,
        filter={"n.q.r": {"$exists": True}},
        expected=_ids(1, 2),
        msg="Should return the documents with the path through arrays",
    ),
    IndexQueryTestCase(
        id="exists_on_multikey_path_absent",
        indexes=_INDEXES_1,
        doc=_DOCS_1,
        filter={"n.q.r": {"$exists": False}},
        expected=_ids(3, 4),
        msg="Should return the documents without the path",
    ),
    IndexQueryTestCase(
        id="deep_array_path_results",
        indexes=_INDEXES_1,
        doc=(
            {
                "_id": 1,
                "a": [{"b": [{"c": [{"d": [{"e": [{"f": [{"g": [{"h": [{"i": [7]}]}]}]}]}]}]}]}],
            },
            {"_id": 2, "a": {"b": {"c": {"d": {"e": {"f": {"g": {"h": {"i": 8}}}}}}}}},
        ),
        filter={"a.b.c.d.e.f.g.h.i": {"$gte": 7}},
        expected=_ids(1, 2),
        msg="Should match through nine levels of arrays and objects",
    ),
    IndexQueryTestCase(
        id="and_with_not_results",
        indexes=_INDEXES_1,
        doc=_DOCS_1,
        filter={"$and": [{"a": {"$gt": 0}}, {"a": {"$not": {"$gt": 15}}}]},
        expected=_ids(1, 2),
        msg="Should return the documents with a positive element and no element above 15",
    ),
    IndexQueryTestCase(
        id="elemmatch_on_wildcard_paths",
        indexes=_INDEXES_1,
        doc=_DOCS_2,
        filter={"a": {"$elemMatch": {"b": 1, "c": 2}}},
        expected=_ids(1),
        msg="Should return the document whose one element matches both",
    ),
    IndexQueryTestCase(
        id="elemmatch_on_wildcard_paths_in",
        indexes=_INDEXES_1,
        doc=_DOCS_2,
        filter={"a": {"$elemMatch": {"b": {"$in": [1, 3]}, "c": 2}}},
        expected=_ids(1),
        msg="Should return the document whose one element matches both",
    ),
    IndexQueryTestCase(
        id="or_branches_on_wildcard_paths",
        indexes=_INDEXES_1,
        doc=(
            {"_id": 1, "a": 1, "b": 4},
            {"_id": 2, "b": 2},
            {"_id": 3, "c": 2},
            {"_id": 4, "a": 1, "b": 10},
        ),
        filter={"$or": [{"a": 1, "b": 10}, {"c": 2}]},
        expected=_ids(3, 4),
        msg="Should return the documents matching either branch",
    ),
    IndexQueryTestCase(
        id="in_and_all_on_multikey_path_in",
        indexes=_INDEXES_1,
        doc=_DOCS_1,
        filter={"a": {"$in": [1, 4]}},
        expected=_ids(1, 2),
        msg="Should return the documents with an element in the list",
    ),
    IndexQueryTestCase(
        id="in_and_all_on_multikey_path_all",
        indexes=_INDEXES_1,
        doc=_DOCS_1,
        filter={"a": {"$all": [1, 10]}},
        expected=_ids(1),
        msg="Should return the document holding both values",
    ),
]

ALL_TESTS = WILDCARD_MULTIKEY_PATHS_TESTS


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_wildcard_multikey_predicates(collection, test):
    """Test wildcard index results over array paths."""
    collection.insert_many(list(test.doc))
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
