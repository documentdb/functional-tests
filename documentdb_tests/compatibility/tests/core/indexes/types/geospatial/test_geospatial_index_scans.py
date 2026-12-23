"""Tests for query results through 2dsphere index scans on larger collections.

Covers $or queries that combine a geo predicate with a predicate on another indexed field
or with a second geo predicate, $near on a compound index with an equality, $in or range
on the leading key, and $nearSphere over more index entries in one cell than fit in one
memory check interval.
"""

import pytest
from pymongo import IndexModel

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.lazy_payload import lazy
from documentdb_tests.framework.parametrize import pytest_params

pytestmark = pytest.mark.index


def _point(x, y):
    return {"type": "Point", "coordinates": [x, y]}


def _square(lo, hi):
    return {
        "type": "Polygon",
        "coordinates": [[[lo, lo], [hi, lo], [hi, hi], [lo, hi], [lo, lo]]],
    }


# 20,000 points on a 200 x 100 grid with 0.04 degree spacing, x in [-4, 3.96] and y in
# [-2, 1.96]; t is the position, k and u split the grid into 5 and 7 classes.
def _grid():
    return [
        {
            "_id": i,
            "t": i,
            "k": i % 5,
            "u": i % 7,
            "loc": _point(round((i % 200) * 0.04 - 4, 2), round((i // 200) * 0.04 - 2, 2)),
        }
        for i in range(20000)
    ]


GRID = lazy(_grid)
GRID_INDEXES = [
    IndexModel([("loc", "2dsphere")]),
    IndexModel([("t", 1)]),
    IndexModel([("k", 1), ("loc", "2dsphere")]),
    IndexModel([("loc", "2dsphere"), ("u", 1)]),
]
PREFIX_INDEX = {"k": 1, "loc": "2dsphere"}
NEAR_ORIGIN = {"$near": {"$geometry": _point(0.013, 0.021)}}

# 22,000 documents at one point, more entries in one index cell than one memory check
# interval holds.
SAME_POINT = lazy(lambda: [{"_id": i, "loc": _point(1.5, 1.5)} for i in range(22000)])


def _count(flt):
    return lambda ctx: {"count": ctx.collection, "query": flt}


def _find(flt, **extra):
    return lambda ctx: {
        "find": ctx.collection,
        "filter": flt,
        "projection": {"_id": 1},
        **extra,
    }


# Property [Bitmap OR plan]: an $or whose branches each use an index returns the union of
# the branches.
OR_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        id="or_geoIntersects_or_indexed_field",
        indexes=GRID_INDEXES,
        docs=GRID,
        command=_find(
            {"$or": [{"loc": {"$geoIntersects": {"$geometry": _point(0, 0)}}}, {"t": 7}]},
            sort={"_id": 1},
        ),
        expected=[{"_id": 7}, {"_id": 10100}],
        msg="Should return the point at the origin and the document with t equal to 7",
    ),
    CommandTestCase(
        id="or_geoWithin_or_range_on_indexed_field",
        indexes=GRID_INDEXES,
        docs=GRID,
        command=_count(
            {
                "$or": [
                    {"loc": {"$geoWithin": {"$geometry": _square(-0.5, 0.5)}}},
                    {"t": {"$gt": 19950}},
                ]
            }
        ),
        expected={"n": 674},
        msg="Should count the points inside the square plus the documents above the range bound",
    ),
    CommandTestCase(
        id="or_two_geoWithin_polygons",
        indexes=GRID_INDEXES,
        docs=GRID,
        command=_count(
            {
                "$or": [
                    {"loc": {"$geoWithin": {"$geometry": _square(-0.5, 0.5)}}},
                    {"loc": {"$geoWithin": {"$geometry": _square(-1.01, 1.01)}}},
                ]
            }
        ),
        expected={"n": 2601},
        msg="Should count the points inside the larger square once",
    ),
    CommandTestCase(
        id="or_two_geoWithin_polygons_same_as_larger",
        indexes=GRID_INDEXES,
        docs=GRID,
        command=_count({"loc": {"$geoWithin": {"$geometry": _square(-1.01, 1.01)}}}),
        expected={"n": 2601},
        msg="Should count the same points for the larger square alone as for the $or",
    ),
]

# Property [Compound rescan]: $near on a compound index whose leading key is constrained
# returns only documents matching that key, nearest first.
PREFIX_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        id="near_with_equality_on_prefix_field",
        indexes=GRID_INDEXES,
        docs=GRID,
        command=_find({"k": 1, "loc": NEAR_ORIGIN}, limit=5),
        expected=[{"_id": 10301}, {"_id": 10101}, {"_id": 10501}, {"_id": 9901}, {"_id": 10701}],
        msg="Should return the five nearest documents with k equal to 1, nearest first",
    ),
    CommandTestCase(
        id="near_with_in_on_prefix_field",
        indexes=GRID_INDEXES,
        docs=GRID,
        command=_find({"k": {"$in": [2, 4]}, "loc": NEAR_ORIGIN}, limit=5, hint=PREFIX_INDEX),
        expected=[{"_id": 10299}, {"_id": 10099}, {"_id": 10302}, {"_id": 10102}, {"_id": 10499}],
        msg="Should return the five nearest documents with k in the set, nearest first",
    ),
    CommandTestCase(
        id="near_with_range_on_prefix_field",
        indexes=GRID_INDEXES,
        docs=GRID,
        command=_find({"k": {"$gte": 3}, "loc": NEAR_ORIGIN}, limit=5, hint=PREFIX_INDEX),
        expected=[{"_id": 10299}, {"_id": 10099}, {"_id": 10499}, {"_id": 9899}, {"_id": 10298}],
        msg="Should return the five nearest documents with k in the range, nearest first",
    ),
]

# Property [Large cell range]: a $nearSphere over more entries in one cell than one memory
# check interval still returns documents.
LARGE_CELL_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        id="nearSphere_more_entries_than_memory_check_interval",
        indexes=[IndexModel([("loc", "2dsphere")])],
        docs=SAME_POINT,
        command=lambda ctx: {
            "find": ctx.collection,
            "filter": {"loc": {"$nearSphere": {"$geometry": _point(1.5, 1.5)}}},
            "projection": {"_id": 0, "loc": 1},
            "limit": 5,
        },
        expected=[
            {"loc": {"type": "Point", "coordinates": [1.5, 1.5]}},
            {"loc": {"type": "Point", "coordinates": [1.5, 1.5]}},
            {"loc": {"type": "Point", "coordinates": [1.5, 1.5]}},
            {"loc": {"type": "Point", "coordinates": [1.5, 1.5]}},
            {"loc": {"type": "Point", "coordinates": [1.5, 1.5]}},
        ],
        msg="Should return five documents at the query point",
    ),
]

ALL_TESTS = OR_TESTS + PREFIX_TESTS + LARGE_CELL_TESTS


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_geospatial_index_scans(database_client, collection, test):
    """Test query results through 2dsphere index scans."""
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
