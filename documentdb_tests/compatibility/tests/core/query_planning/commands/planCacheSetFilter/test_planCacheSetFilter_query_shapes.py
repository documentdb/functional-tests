"""Tests for planCacheSetFilter with query operators that have their own query shape.

Covers $in, $nin and $all (with and without regex elements), both $elemMatch forms,
$not, $expr, $jsonSchema and $sampleRate, and which of these shapes match each other.
"""

from __future__ import annotations

import pytest
from bson import Regex

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.property_checks import Eq, Len

DOCS = [{"_id": i, "a": i, "b": [i, i + 1], "c": [{"x": i}]} for i in range(3)]


def _set_filter(coll, query, index):
    execute_command(coll, {"planCacheSetFilter": coll.name, "query": query, "indexes": [index]})


def _setup(*pairs):
    def setup(coll):
        coll.create_index("a")
        coll.create_index("b")
        for query, index in pairs:
            _set_filter(coll, query, index)

    return setup


def _one_shape(test_id, query, msg):
    return CommandTestCase(
        test_id,
        docs=DOCS,
        setup=_setup((query, {"a": 1})),
        command=lambda ctx: {"planCacheListFilters": ctx.collection},
        expected={
            "filters": Len(1),
            "filters.0.query": Eq(query),
            "filters.0.indexes": Eq([{"a": 1}]),
        },
        msg=msg,
    )


# Property [Query Operator Shapes]: a filter set for a query that uses each of these
# operators is stored, and planCacheListFilters returns it with the query as given.
QUERY_OPERATOR_SHAPE_TESTS: list[CommandTestCase] = [
    _one_shape(
        "in_operator",
        {"a": {"$in": [1, 2]}},
        "A filter for an $in query should be listed with its query",
    ),
    _one_shape(
        "nin_operator",
        {"a": {"$nin": [1, 2]}},
        "A filter for a $nin query should be listed with its query",
    ),
    _one_shape(
        "all_operator",
        {"b": {"$all": [1, 2]}},
        "A filter for an $all query should be listed with its query",
    ),
    _one_shape(
        "in_with_regex_element",
        {"a": {"$in": [Regex("^x"), 1]}},
        "A filter for an $in query with a regex element should be listed with its query",
    ),
    _one_shape(
        "nin_with_regex_element",
        {"a": {"$nin": [Regex("^x")]}},
        "A filter for a $nin query with a regex element should be listed with its query",
    ),
    _one_shape(
        "all_with_regex_element",
        {"a": {"$all": [Regex("^x")]}},
        "A filter for an $all query with a regex element should be listed with its query",
    ),
    _one_shape(
        "elemMatch_query_form",
        {"c": {"$elemMatch": {"x": 1, "y": 2}}},
        "A filter for an $elemMatch query on fields should be listed with its query",
    ),
    _one_shape(
        "elemMatch_value_form",
        {"b": {"$elemMatch": {"$gt": 1, "$lt": 5}}},
        "A filter for an $elemMatch query on element values should be listed with its query",
    ),
    _one_shape(
        "not_operator",
        {"a": {"$not": {"$gt": 1}}},
        "A filter for a $not query should be listed with its query",
    ),
    _one_shape(
        "expr_query",
        {"$expr": {"$eq": ["$a", 1]}},
        "A filter for an $expr query should be listed with its query",
    ),
    _one_shape(
        "jsonSchema_query",
        {"$jsonSchema": {"required": ["a"]}},
        "A filter for a $jsonSchema query should be listed with its query",
    ),
    _one_shape(
        "sampleRate_query",
        {"$sampleRate": 0.5},
        "A filter for a $sampleRate query should be listed with its query",
    ),
]

# Property [Shape Matching]: two queries that differ only in operand values have one shape,
# so the second filter replaces the first; a different operator, also inside $not, makes
# a second shape.
SHAPE_MATCHING_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        "in_other_values_same_shape",
        docs=DOCS,
        setup=_setup(({"a": {"$in": [1, 2]}}, {"a": 1}), ({"a": {"$in": [7, 8]}}, {"b": 1})),
        command=lambda ctx: {"planCacheListFilters": ctx.collection},
        expected={
            "filters": Len(1),
            "filters.0.query": Eq({"a": {"$in": [7, 8]}}),
            "filters.0.indexes": Eq([{"b": 1}]),
        },
        msg="$in queries that differ only in values should share one filter, the last set",
    ),
    CommandTestCase(
        "in_and_nin_distinct_shapes",
        docs=DOCS,
        setup=_setup(({"a": {"$in": [1, 2]}}, {"a": 1}), ({"a": {"$nin": [1, 2]}}, {"b": 1})),
        command=lambda ctx: {"planCacheListFilters": ctx.collection},
        expected={"filters": Len(2)},
        msg="An $in query and a $nin query should keep two filters",
    ),
    CommandTestCase(
        "elemMatch_other_value_same_shape",
        docs=DOCS,
        setup=_setup(
            ({"c": {"$elemMatch": {"x": 1}}}, {"a": 1}),
            ({"c": {"$elemMatch": {"x": 9}}}, {"b": 1}),
        ),
        command=lambda ctx: {"planCacheListFilters": ctx.collection},
        expected={
            "filters": Len(1),
            "filters.0.query": Eq({"c": {"$elemMatch": {"x": 9}}}),
            "filters.0.indexes": Eq([{"b": 1}]),
        },
        msg="$elemMatch queries that differ only in values should share one filter, the last set",
    ),
    CommandTestCase(
        "not_other_inner_operator_distinct",
        docs=DOCS,
        setup=_setup(
            ({"a": {"$not": {"$gt": 1}}}, {"a": 1}),
            ({"a": {"$not": {"$lt": 1}}}, {"b": 1}),
        ),
        command=lambda ctx: {"planCacheListFilters": ctx.collection},
        expected={"filters": Len(2)},
        msg="$not over $gt and $not over $lt should keep two filters",
    ),
]

ALL_TESTS = QUERY_OPERATOR_SHAPE_TESTS + SHAPE_MATCHING_TESTS


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_planCacheSetFilter_query_shapes(database_client, collection, test):
    """Verifies planCacheSetFilter stores and matches operator query shapes."""
    collection = test.prepare(database_client, collection)
    test.setup(collection)
    ctx = CommandContext.from_collection(collection)
    result = execute_command(collection, test.build_command(ctx))
    assertResult(
        result,
        expected=test.build_expected(ctx),
        error_code=test.error_code,
        msg=test.msg,
        raw_res=True,
    )
