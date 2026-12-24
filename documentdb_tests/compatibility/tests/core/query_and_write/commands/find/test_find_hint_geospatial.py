"""Tests for the find hint option with geospatial filters."""

import pytest
from pymongo import IndexModel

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

# Property [Hint with geospatial filters]: a hint naming a geo, ascending or compound index, or
# the natural order, is accepted with a $geoWithin filter; the natural order is rejected with
# $nearSphere.
TESTS_1: list[CommandTestCase] = [
    CommandTestCase(
        "hint_geo_index_with_geo_predicate",
        indexes=[IndexModel([("loc", "2dsphere")]), IndexModel([("k", 1)])],
        docs=[
            {"_id": 1, "loc": {"type": "Point", "coordinates": [1, 1]}, "k": 1},
            {"_id": 2, "loc": {"type": "Point", "coordinates": [2, 2]}, "k": 0},
            {"_id": 3, "loc": {"type": "Point", "coordinates": [3, 3]}, "k": 1},
            {"_id": 4, "loc": {"type": "Point", "coordinates": [4, 4]}, "k": 0},
            {"_id": 5, "loc": {"type": "Point", "coordinates": [5, 5]}, "k": 1},
        ],
        command=lambda ctx: {
            "find": ctx.collection,
            "filter": {
                "loc": {
                    "$geoWithin": {
                        "$geometry": {
                            "type": "Polygon",
                            "coordinates": [[[0, 0], [0, 3.5], [3.5, 3.5], [3.5, 0], [0, 0]]],
                        }
                    }
                }
            },
            "hint": {"loc": "2dsphere"},
            "projection": {"_id": 1},
            "sort": {"_id": 1},
        },
        expected=[{"_id": 1}, {"_id": 2}, {"_id": 3}],
        msg="Should accept a 2dsphere index hint and return the documents inside the region",
    ),
    CommandTestCase(
        "hint_btree_index_with_geo_predicate",
        indexes=[IndexModel([("loc", "2dsphere")]), IndexModel([("k", 1)])],
        docs=[
            {"_id": 1, "loc": {"type": "Point", "coordinates": [1, 1]}, "k": 1},
            {"_id": 2, "loc": {"type": "Point", "coordinates": [2, 2]}, "k": 0},
            {"_id": 3, "loc": {"type": "Point", "coordinates": [3, 3]}, "k": 1},
            {"_id": 4, "loc": {"type": "Point", "coordinates": [4, 4]}, "k": 0},
            {"_id": 5, "loc": {"type": "Point", "coordinates": [5, 5]}, "k": 1},
        ],
        command=lambda ctx: {
            "find": ctx.collection,
            "filter": {
                "loc": {
                    "$geoWithin": {
                        "$geometry": {
                            "type": "Polygon",
                            "coordinates": [[[0, 0], [0, 3.5], [3.5, 3.5], [3.5, 0], [0, 0]]],
                        }
                    }
                }
            },
            "hint": {"k": 1},
            "projection": {"_id": 1},
            "sort": {"_id": 1},
        },
        expected=[{"_id": 1}, {"_id": 2}, {"_id": 3}],
        msg="Should accept an ascending index hint and return the documents inside the region",
    ),
    CommandTestCase(
        "hint_compound_geo_index_with_geo_and_btree_predicates",
        indexes=[IndexModel([("loc", "2dsphere"), ("k", 1)])],
        docs=[
            {"_id": 1, "loc": {"type": "Point", "coordinates": [1, 1]}, "k": 1},
            {"_id": 2, "loc": {"type": "Point", "coordinates": [2, 2]}, "k": 0},
            {"_id": 3, "loc": {"type": "Point", "coordinates": [3, 3]}, "k": 1},
            {"_id": 4, "loc": {"type": "Point", "coordinates": [4, 4]}, "k": 0},
            {"_id": 5, "loc": {"type": "Point", "coordinates": [5, 5]}, "k": 1},
        ],
        command=lambda ctx: {
            "find": ctx.collection,
            "filter": {
                "loc": {
                    "$geoWithin": {
                        "$geometry": {
                            "type": "Polygon",
                            "coordinates": [[[0, 0], [0, 3.5], [3.5, 3.5], [3.5, 0], [0, 0]]],
                        }
                    }
                },
                "k": 1,
            },
            "hint": {"loc": "2dsphere", "k": 1},
            "projection": {"_id": 1},
            "sort": {"_id": 1},
        },
        expected=[{"_id": 1}, {"_id": 3}],
        msg=(
            "Should accept a compound index hint and return the documents meeting both predicates"
        ),
    ),
    CommandTestCase(
        "hint_geo_index_without_geo_predicate",
        indexes=[IndexModel([("loc", "2dsphere")])],
        docs=[
            {"_id": 1, "loc": {"type": "Point", "coordinates": [1, 1]}, "k": 1},
            {"_id": 2, "loc": {"type": "Point", "coordinates": [2, 2]}, "k": 0},
            {"_id": 3, "loc": {"type": "Point", "coordinates": [3, 3]}, "k": 1},
            {"_id": 4, "loc": {"type": "Point", "coordinates": [4, 4]}, "k": 0},
            {"_id": 5, "loc": {"type": "Point", "coordinates": [5, 5]}, "k": 1},
        ],
        command=lambda ctx: {
            "find": ctx.collection,
            "filter": {"k": 1},
            "hint": {"loc": "2dsphere"},
            "projection": {"_id": 1},
            "sort": {"_id": 1},
        },
        expected=[{"_id": 1}, {"_id": 3}, {"_id": 5}],
        msg="Should accept a 2dsphere index hint when the filter holds no geo predicate",
    ),
    CommandTestCase(
        "hint_natural_with_geo_predicate",
        indexes=[IndexModel([("loc", "2dsphere")])],
        docs=[
            {"_id": 1, "loc": {"type": "Point", "coordinates": [1, 1]}, "k": 1},
            {"_id": 2, "loc": {"type": "Point", "coordinates": [2, 2]}, "k": 0},
            {"_id": 3, "loc": {"type": "Point", "coordinates": [3, 3]}, "k": 1},
            {"_id": 4, "loc": {"type": "Point", "coordinates": [4, 4]}, "k": 0},
            {"_id": 5, "loc": {"type": "Point", "coordinates": [5, 5]}, "k": 1},
        ],
        command=lambda ctx: {
            "find": ctx.collection,
            "filter": {
                "loc": {
                    "$geoWithin": {
                        "$geometry": {
                            "type": "Polygon",
                            "coordinates": [[[0, 0], [0, 3.5], [3.5, 3.5], [3.5, 0], [0, 0]]],
                        }
                    }
                }
            },
            "hint": {"$natural": 1},
            "projection": {"_id": 1},
            "sort": {"_id": 1},
        },
        expected=[{"_id": 1}, {"_id": 2}, {"_id": 3}],
        msg="Should return the documents inside the region in natural order scan",
    ),
    CommandTestCase(
        "hint_natural_with_nearSphere_rejected",
        indexes=[IndexModel([("loc", "2dsphere")])],
        docs=[
            {"_id": 1, "loc": {"type": "Point", "coordinates": [1, 1]}, "k": 1},
            {"_id": 2, "loc": {"type": "Point", "coordinates": [2, 2]}, "k": 0},
            {"_id": 3, "loc": {"type": "Point", "coordinates": [3, 3]}, "k": 1},
            {"_id": 4, "loc": {"type": "Point", "coordinates": [4, 4]}, "k": 0},
            {"_id": 5, "loc": {"type": "Point", "coordinates": [5, 5]}, "k": 1},
        ],
        command=lambda ctx: {
            "find": ctx.collection,
            "filter": {
                "loc": {"$nearSphere": {"$geometry": {"type": "Point", "coordinates": [0, 0]}}}
            },
            "hint": {"$natural": 1},
        },
        error_code=BAD_VALUE_ERROR,
        msg="Should reject the natural hint with a $nearSphere filter",
    ),
]

ALL_TESTS = TESTS_1


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_find_hint_geospatial(database_client, collection, test):
    """Tests for the find hint option with geospatial filters."""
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
