"""Tests for distinct with a $near query.

Covers a $near query with and without a geo index.
"""

import pytest
from pymongo import IndexModel

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import NO_QUERY_EXECUTION_PLANS_ERROR
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

SPHERE = [IndexModel([("loc", "2dsphere")])]


def _case(case_id, **fields):
    return CommandTestCase(id=case_id, **fields)


def _point(x, y):
    return {"type": "Point", "coordinates": [x, y]}


PLACES = [
    {"_id": 1, "tag": "a", "n": 1, "loc": _point(0.5, 0.5)},
    {"_id": 2, "tag": "b", "n": 2, "loc": _point(2, 2)},
    {"_id": 3, "tag": "a", "n": 3, "loc": _point(-0.25, 0.75)},
    {"_id": 4, "tag": "c", "n": 4, "loc": _point(20, 20)},
]


def _distinct(key, query=None):
    return lambda ctx: {"distinct": ctx.collection, "key": key, "query": query or {}}


# Property [Command contexts]: distinct over geometry values and with a near query.
DISTINCT_TESTS: list[CommandTestCase] = [
    _case(
        "distinct_over_geometry_values_and_near_query_near_no_index",
        docs=PLACES,
        command=_distinct("tag", {"loc": {"$near": {"$geometry": _point(0, 0)}}}),
        error_code=NO_QUERY_EXECUTION_PLANS_ERROR,
        msg="Should reject a $near query without a geo index",
    ),
    _case(
        "distinct_over_geometry_values_and_near_query_near_with_index",
        indexes=SPHERE,
        docs=PLACES,
        command=_distinct(
            "tag", {"loc": {"$near": {"$geometry": _point(0, 0), "$maxDistance": 300000}}}
        ),
        ignore_order_in=["values"],
        expected={"values": ["a"]},
        msg="Should return the tags of the documents within the near bound",
    ),
]


ALL_TESTS = DISTINCT_TESTS


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_near_distinct_contexts(database_client, collection, test):
    """Test distinct with a $near query with and without a geo index."""
    target = test.prepare(database_client, collection)
    if test.setup:
        test.setup(target)
    result = execute_command(target, test.build_command(CommandContext.from_collection(target)))
    assertResult(
        result,
        expected=test.expected,
        error_code=test.error_code,
        msg=test.msg,
        partial=isinstance(test.expected, dict),
        properties=False,
        ignore_order_in=test.ignore_order_in,
    )
