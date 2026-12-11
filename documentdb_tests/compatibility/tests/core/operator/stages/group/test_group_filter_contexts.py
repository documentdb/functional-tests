"""Aggregation $group stage tests - $filter in the _id and in an accumulator.

Each $filter case runs on a collection without an index and with an index on the
field the $filter condition reads; the results are the same in both.
"""

import pytest
from pymongo import IndexModel

from documentdb_tests.compatibility.tests.core.operator.stages.utils.stage_test_case import (
    StageTestCase,
    populate_collection,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

DOCS = [{"_id": i, "a": i % 3} for i in range(1, 7)]
INDEX_A = [IndexModel([("a", 1)])]
MATCH_ALL_A = {"$match": {"a": {"$gte": 0}}}
FILTER_IN_ID = {
    "$group": {
        "_id": {"$filter": {"input": [0, 1, 2, 3], "cond": {"$lt": ["$$this", "$a"]}}},
        "n": {"$sum": 1},
    }
}
ID_EXPECTED = [{"_id": [], "n": 2}, {"_id": [0], "n": 2}, {"_id": [0, 1], "n": 2}]
FILTER_IN_ACCUMULATOR = {
    "$group": {
        "_id": "$a",
        "s": {
            "$sum": {"$size": {"$filter": {"input": [0, 1, 2], "cond": {"$lte": ["$$this", "$a"]}}}}
        },
    }
}
ACCUMULATOR_EXPECTED = [{"_id": 0, "s": 2}, {"_id": 1, "s": 4}, {"_id": 2, "s": 6}]

# Property [Filter In Group Contexts]: $filter in the _id or in an accumulator
# keeps only the input elements whose condition is true, and the results do not
# depend on whether the field the condition reads is indexed.
GROUP_FILTER_TESTS: list[StageTestCase] = [
    StageTestCase(
        id="filter_in_id",
        docs=DOCS,
        pipeline=[MATCH_ALL_A, FILTER_IN_ID],
        expected=ID_EXPECTED,
        msg="Should group by the elements the $filter condition keeps",
    ),
    StageTestCase(
        id="filter_in_id_with_index",
        docs=DOCS,
        indexes=INDEX_A,
        pipeline=[MATCH_ALL_A, FILTER_IN_ID],
        expected=ID_EXPECTED,
        msg="Should return the same groups with and without an index on the condition field",
    ),
    StageTestCase(
        id="filter_in_accumulator",
        docs=DOCS,
        pipeline=[MATCH_ALL_A, FILTER_IN_ACCUMULATOR],
        expected=ACCUMULATOR_EXPECTED,
        msg="Should sum only the elements the $filter condition keeps",
    ),
    StageTestCase(
        id="filter_in_accumulator_with_index",
        docs=DOCS,
        indexes=INDEX_A,
        pipeline=[MATCH_ALL_A, FILTER_IN_ACCUMULATOR],
        expected=ACCUMULATOR_EXPECTED,
        msg="Should return the same sums with and without an index on the condition field",
    ),
]


@pytest.mark.aggregate
@pytest.mark.parametrize("test_case", pytest_params(GROUP_FILTER_TESTS))
def test_group_filter_contexts(collection, test_case: StageTestCase):
    """Test $filter in the $group _id and in an accumulator."""
    populate_collection(collection, test_case)
    result = execute_command(
        collection,
        {"aggregate": collection.name, "pipeline": test_case.pipeline, "cursor": {}},
    )
    assertResult(
        result,
        expected=test_case.expected,
        error_code=test_case.error_code,
        msg=test_case.msg,
        ignore_doc_order=True,
    )
