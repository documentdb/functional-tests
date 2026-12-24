"""Tests for $geoWithin with many predicates in one query."""

import pytest

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import (
    BAD_VALUE_ERROR,
)
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params


def _intersects_branches(count):
    return [
        {
            "site": {
                "$geoIntersects": {
                    "$geometry": {"type": "Point", "coordinates": [i * 2 - 30, (i % 7) * 3 - 9]}
                }
            }
        }
        for i in range(count)
    ]


def _within_branches(count):
    return [
        {"site": {"$geoWithin": {"$geometry": _triangle(i * 2 - 30.1, (i % 7) * 3 - 9.1, 0.5)}}}
        for i in range(count)
    ]


def _triangle(x, y, s):
    return {"type": "Polygon", "coordinates": [[[x, y], [x + s, y], [x, y + s], [x, y]]]}


def _cache_docs():
    return [
        {
            "_id": i,
            "site": {"type": "Point", "coordinates": [i * 2 - 30, (i % 7) * 3 - 9]},
            "alt": {"type": "Point", "coordinates": [i, -i]},
        }
        for i in range(30)
    ]


# Property [Predicate count]: a query holding more distinct geometries than the engine keeps at
# once still returns the matching documents; an invalid geometry anywhere in the query is
# rejected.
TESTS_1: list[CommandTestCase] = [
    CommandTestCase(
        "or_beyond_cache_capacity",
        docs=_cache_docs(),
        command=lambda ctx: {
            "find": ctx.collection,
            "filter": {"$or": _within_branches(24)},
            "projection": {"_id": 1},
            "sort": {"_id": 1},
        },
        expected=[
            {"_id": 0},
            {"_id": 1},
            {"_id": 2},
            {"_id": 3},
            {"_id": 4},
            {"_id": 5},
            {"_id": 6},
            {"_id": 7},
            {"_id": 8},
            {"_id": 9},
            {"_id": 10},
            {"_id": 11},
            {"_id": 12},
            {"_id": 13},
            {"_id": 14},
            {"_id": 15},
            {"_id": 16},
            {"_id": 17},
            {"_id": 18},
            {"_id": 19},
            {"_id": 20},
            {"_id": 21},
            {"_id": 22},
            {"_id": 23},
        ],
        msg="Should return the documents inside any of 24 distinct triangle regions",
    ),
    CommandTestCase(
        "and_valid_then_invalid_polygon_errors",
        docs=[{"_id": 1, "loc": {"type": "Point", "coordinates": [1, 1]}}],
        command=lambda ctx: {
            "find": ctx.collection,
            "filter": {
                "$and": [
                    {
                        "loc": {
                            "$geoWithin": {
                                "$geometry": {
                                    "type": "Polygon",
                                    "coordinates": [[[0, 0], [0, 5], [5, 5], [5, 0], [0, 0]]],
                                }
                            }
                        }
                    },
                    {
                        "loc": {
                            "$geoWithin": {
                                "$geometry": {
                                    "type": "Polygon",
                                    "coordinates": [[[0, 0], [0, 5], [5, 5], [5, 0]]],
                                }
                            }
                        }
                    },
                ]
            },
            "projection": {"_id": 1},
            "sort": {"_id": 1},
        },
        error_code=BAD_VALUE_ERROR,
        msg="Should reject an $and holding a valid and an unclosed polygon",
    ),
    CommandTestCase(
        "and_valid_then_invalid_polygon_errors_empty_collection",
        docs=[],
        command=lambda ctx: {
            "find": ctx.collection,
            "filter": {
                "$and": [
                    {
                        "loc": {
                            "$geoWithin": {
                                "$geometry": {
                                    "type": "Polygon",
                                    "coordinates": [[[0, 0], [0, 5], [5, 5], [5, 0], [0, 0]]],
                                }
                            }
                        }
                    },
                    {
                        "loc": {
                            "$geoWithin": {
                                "$geometry": {
                                    "type": "Polygon",
                                    "coordinates": [[[0, 0], [0, 5], [5, 5], [5, 0]]],
                                }
                            }
                        }
                    },
                ]
            },
            "projection": {"_id": 1},
            "sort": {"_id": 1},
        },
        error_code=BAD_VALUE_ERROR,
        msg=(
            "Should reject an $and holding a valid and an unclosed polygon on an empty collection"
        ),
    ),
]

ALL_TESTS = TESTS_1


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_geoWithin_many_predicates(database_client, collection, test):
    """Tests for $geoWithin with many predicates in one query."""
    target = test.prepare(database_client, collection)
    result = execute_command(target, test.build_command(CommandContext.from_collection(target)))
    assertResult(
        result,
        expected=test.expected,
        error_code=test.error_code,
        msg=test.msg,
        partial=isinstance(test.expected, dict),
        properties=False,
    )
