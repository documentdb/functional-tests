"""Tests for $geoWithin with valid and invalid query polygons and multi-part stored geometries.

Covers a valid, an unclosed, a self-intersecting and an out-of-range query polygon, a
stored geometry that crosses the antimeridian, and stored multi-part geometries.
"""

import pytest
from pymongo import IndexModel

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import BAD_VALUE_ERROR
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

SPHERE = [IndexModel([("loc", "2dsphere")])]


def _point(x, y):
    return {"type": "Point", "coordinates": [x, y]}


def _line(*points):
    return {"type": "LineString", "coordinates": [list(p) for p in points]}


def _square(lo, hi):
    return {
        "type": "Polygon",
        "coordinates": [[[lo, lo], [hi, lo], [hi, hi], [lo, hi], [lo, lo]]],
    }


def _find(flt, sort=True):
    cmd = {"filter": flt, "projection": {"_id": 1}}
    if sort:
        cmd["sort"] = {"_id": 1}
    return lambda ctx: {"find": ctx.collection, **cmd}


# Property [Shape semantics]: geometries that cross the antimeridian.
MERIDIAN_DOCS = [
    {"_id": 1, "loc": _line((178, 1), (-178, 1))},
    {"_id": 2, "loc": _point(-179.25, 0.5)},
    {"_id": 3, "loc": _point(178.5, 0.5)},
    {"_id": 4, "loc": _point(90, 0.5)},
]


# Property [Shape semantics]: stored multi-geometries.
MULTI_DOCS = [
    {"_id": 1, "loc": {"type": "MultiPoint", "coordinates": [[1, 1], [5, 5]]}},
    {
        "_id": 2,
        "loc": {"type": "MultiLineString", "coordinates": [[[1, 2], [2, 2]], [[6, 7], [8, 7]]]},
    },
    {
        "_id": 3,
        "loc": {
            "type": "MultiPolygon",
            "coordinates": [_square(10, 12)["coordinates"], _square(14, 16)["coordinates"]],
        },
    },
]


MULTI_QUERY_POLYGON = {
    "type": "MultiPolygon",
    "coordinates": [_square(0, 9)["coordinates"], _square(13, 17)["coordinates"]],
}


# Property [Argument validation]: one table of query polygons given to each geo operator.
_TABLE = {
    "valid_polygon": _square(0, 2),
    "unclosed_ring": {"type": "Polygon", "coordinates": [[[0, 0], [2, 0], [2, 2], [0, 2]]]},
    "self_intersecting_ring": {
        "type": "Polygon",
        "coordinates": [[[0, 0], [2, 2], [2, 0], [0, 2], [0, 0]]],
    },
    "latitude_out_of_range": {
        "type": "Polygon",
        "coordinates": [[[0, 0], [2, 0], [2, 95], [0, 95], [0, 0]]],
    },
}


_TABLE_OUTCOMES = {
    "valid_polygon": "Should match the point inside a valid query polygon",
    "unclosed_ring": "Should reject a query polygon whose ring is not closed with error 2",
    "self_intersecting_ring": "Should reject a self-intersecting query polygon ring with error 2",
    "latitude_out_of_range": "Should reject a query polygon with a latitude above 90 with error 2",
}


def _table_cases(op):
    return [
        CommandTestCase(
            id=f"geometry_validation_table_{op[1:]}_{name}",
            indexes=SPHERE,
            docs=[{"_id": 1, "loc": _point(1, 1)}],
            command=_find({"loc": {op: {"$geometry": geometry}}}, sort=op != "$nearSphere"),
            expected=[{"_id": 1}] if name == "valid_polygon" and op != "$nearSphere" else None,
            error_code=None if name == "valid_polygon" and op != "$nearSphere" else BAD_VALUE_ERROR,
            msg=(
                _TABLE_OUTCOMES[name]
                if op != "$nearSphere"
                else "Should reject a polygon as the near point with error 2"
            ),
        )
        for name, geometry in _TABLE.items()
    ]


MERIDIAN_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        id="meridian_crossing_geometries_within_box",
        indexes=SPHERE,
        docs=MERIDIAN_DOCS,
        command=_find(
            {
                "loc": {
                    "$geoWithin": {
                        "$geometry": {
                            "type": "Polygon",
                            "coordinates": [
                                [[175, -5], [-175, -5], [-175, 5], [175, 5], [175, -5]]
                            ],
                        }
                    }
                }
            }
        ),
        expected=[{"_id": 1}, {"_id": 2}, {"_id": 3}],
        msg="Should return the geometries inside the box around the antimeridian",
    ),
]


MULTI_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        id="multi_geometries_intersects_and_within_within_multipolygon",
        indexes=SPHERE,
        docs=MULTI_DOCS,
        command=_find({"loc": {"$geoWithin": {"$geometry": MULTI_QUERY_POLYGON}}}),
        expected=[{"_id": 1}, {"_id": 2}],
        msg="Should return the multi-geometries that lie wholly inside the query parts",
    ),
    CommandTestCase(
        id="multi_geometries_intersects_and_within_partly_outside",
        indexes=SPHERE,
        docs=MULTI_DOCS,
        command=_find({"loc": {"$geoWithin": {"$geometry": _square(0, 3)}}}),
        expected=[],
        msg="Should return nothing when every multi-geometry is partly outside",
    ),
]


WITHIN_TABLE_TESTS: list[CommandTestCase] = _table_cases("$geoWithin")


ALL_TESTS = MERIDIAN_TESTS + MULTI_TESTS + WITHIN_TABLE_TESTS


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_geoWithin_geometry_validation(database_client, collection, test):
    """Test $geoWithin argument validation and stored multi-part geometries."""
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
