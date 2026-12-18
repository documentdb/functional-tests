"""Tests for $geoIntersects over stored points, lines, polygons and multi-geometries.

Covers shared vertices and edges, the intersection of each pair of point, line and
polygon, geometries that cross the antimeridian, multi-geometries with double and
Decimal128 coordinates, the rejection of unknown operators, invalid query geometries and
a second geo operator on the same field, and a table of valid and invalid query polygons.
"""

import pytest
from bson import Decimal128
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


def _intersects(geometry):
    return {"loc": {"$geoIntersects": {"$geometry": geometry}}}


# Property [Shape semantics]: points and lines on the boundary of a stored polygon.
EDGE_DOCS = [{"_id": 1, "loc": _square(0, 4)}, {"_id": 2, "loc": _point(20, 20)}]


# Property [Shape semantics]: each pair of stored and queried point, line and polygon.
MATRIX_DOCS = [
    {"_id": 1, "loc": _point(1, 1)},
    {"_id": 2, "loc": _line((0, -1), (0, 3))},
    {"_id": 3, "loc": _square(2, 4)},
]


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


def _dec(*values):
    return [Decimal128(str(v)) for v in values]


DECIMAL_DOCS = [
    {"_id": 1, "loc": {"type": "MultiPoint", "coordinates": [_dec(1, 1), _dec(5, 5)]}},
    {
        "_id": 2,
        "loc": {
            "type": "MultiPolygon",
            "coordinates": [
                [[_dec(10, 10), _dec(12, 10), _dec(12, 12), _dec(10, 12), _dec(10, 10)]]
            ],
        },
    },
]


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


EDGE_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        id="intersects_on_shared_edges_and_vertices_point_on_vertex",
        indexes=SPHERE,
        docs=EDGE_DOCS,
        command=_find(_intersects(_point(4, 4))),
        expected=[{"_id": 1}],
        msg="Should match the polygon for a point on its vertex",
    ),
    CommandTestCase(
        id="intersects_on_shared_edges_and_vertices_point_on_edge",
        indexes=SPHERE,
        docs=EDGE_DOCS,
        command=_find(_intersects(_point(0, 2))),
        expected=[{"_id": 1}],
        msg="Should match the polygon for a point on its meridian edge",
    ),
    CommandTestCase(
        id="intersects_on_shared_edges_and_vertices_line_along_edge",
        indexes=SPHERE,
        docs=EDGE_DOCS,
        command=_find(_intersects(_line((4, 1), (4, 3)))),
        expected=[{"_id": 1}],
        msg="Should match the polygon for a line along its meridian edge",
    ),
]


MATRIX_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        id="intersection_matrix_point_line_polygon_point_inside_polygon",
        indexes=SPHERE,
        docs=MATRIX_DOCS,
        command=_find(_intersects(_point(3, 3))),
        expected=[{"_id": 3}],
        msg="Should match only the polygon for a point inside it",
    ),
    CommandTestCase(
        id="intersection_matrix_point_line_polygon_point_on_line_vertex",
        indexes=SPHERE,
        docs=MATRIX_DOCS,
        command=_find(_intersects(_point(0, 3))),
        expected=[{"_id": 2}],
        msg="Should match only the line for a point on its end vertex",
    ),
    CommandTestCase(
        id="intersection_matrix_point_line_polygon_line_crossing_line_and_polygon",
        indexes=SPHERE,
        docs=MATRIX_DOCS,
        command=_find(_intersects(_line((-1, 2.5), (3, 2.5)))),
        expected=[{"_id": 2}, {"_id": 3}],
        msg="Should match the line and the polygon the query line crosses",
    ),
    CommandTestCase(
        id="intersection_matrix_point_line_polygon_polygon_covering_point_and_line",
        indexes=SPHERE,
        docs=MATRIX_DOCS,
        command=_find(_intersects(_square(-0.5, 1.5))),
        expected=[{"_id": 1}, {"_id": 2}],
        msg="Should match the point inside and the line crossing the query polygon",
    ),
    CommandTestCase(
        id="intersection_matrix_point_line_polygon_disjoint_polygon",
        indexes=SPHERE,
        docs=MATRIX_DOCS,
        command=_find(_intersects(_square(10, 12))),
        expected=[],
        msg="Should match nothing for a disjoint polygon",
    ),
]


MERIDIAN_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        id="meridian_crossing_geometries_line_intersects",
        indexes=SPHERE,
        docs=MERIDIAN_DOCS,
        command=_find(_intersects(_line((180, -2), (180, 3)))),
        expected=[{"_id": 1}],
        msg="Should match the line that crosses the antimeridian",
    ),
]


MULTI_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        id="multi_geometries_intersects_and_within_point_on_multipoint",
        indexes=SPHERE,
        docs=MULTI_DOCS,
        command=_find(_intersects(_point(5, 5))),
        expected=[{"_id": 1}],
        msg="Should match the MultiPoint for its second point",
    ),
    CommandTestCase(
        id="multi_geometries_intersects_and_within_point_in_second_polygon",
        indexes=SPHERE,
        docs=MULTI_DOCS,
        command=_find(_intersects(_point(15, 15))),
        expected=[{"_id": 3}],
        msg="Should match the MultiPolygon for a point in its second part",
    ),
    CommandTestCase(
        id="multi_geometries_intersects_and_within_multipoint_query",
        indexes=SPHERE,
        docs=MULTI_DOCS,
        command=_find(_intersects({"type": "MultiPoint", "coordinates": [[1, 1], [15, 15]]})),
        expected=[{"_id": 1}, {"_id": 3}],
        msg="Should match the MultiPoint and the MultiPolygon for a two-point query",
    ),
]


DECIMAL_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        id="multi_geometries_decimal128_coordinates_point_query",
        indexes=SPHERE,
        docs=DECIMAL_DOCS,
        command=_find(_intersects({"type": "Point", "coordinates": _dec(5, 5)})),
        expected=[{"_id": 1}],
        msg="Should match the Decimal128 MultiPoint for a Decimal128 point",
    ),
    CommandTestCase(
        id="multi_geometries_decimal128_coordinates_polygon_query",
        indexes=SPHERE,
        docs=DECIMAL_DOCS,
        command=_find(_intersects(_square(11, 13))),
        expected=[{"_id": 2}],
        msg="Should match the Decimal128 MultiPolygon for an overlapping double polygon",
    ),
    CommandTestCase(
        id="multi_geometries_decimal128_coordinates_no_index",
        docs=DECIMAL_DOCS,
        command=_find(_intersects({"type": "Point", "coordinates": _dec(11, 11)})),
        expected=[{"_id": 2}],
        msg="Should match the Decimal128 MultiPolygon without an index",
    ),
]


# Property [Argument validation]: unknown operators, invalid geometries and a second
# geo operator on the same field.
VALIDATION_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        id="unknown_geo_operator_and_bad_geometry_rejected_unknown_operator",
        indexes=SPHERE,
        docs=[{"_id": 1, "loc": _point(1, 1)}],
        command=_find({"loc": {"$fooGeo": {"$geometry": _point(1, 1)}}}),
        error_code=BAD_VALUE_ERROR,
        msg="Should reject an unknown operator on the geo field",
    ),
    CommandTestCase(
        id="unknown_geo_operator_and_bad_geometry_rejected_next_to_other_predicate",
        indexes=SPHERE,
        docs=[{"_id": 1, "k": 1, "loc": _point(1, 1)}],
        command=_find(
            {
                "k": 1,
                "loc": {
                    "$geoIntersects": {
                        "$geometry": {"type": "Polygon", "coordinates": [[[0, 0], [2, 0], [2, 2]]]}
                    }
                },
            }
        ),
        error_code=BAD_VALUE_ERROR,
        msg="Should reject an unclosed query polygon next to an equality on another field",
    ),
    CommandTestCase(
        id="geometry_collection_with_invalid_member_rejected",
        docs=[{"_id": 1, "loc": _point(1, 1)}],
        command=_find(
            _intersects(
                {
                    "type": "GeometryCollection",
                    "geometries": [{"type": "Point", "coordinates": ["east", 1]}],
                }
            )
        ),
        error_code=BAD_VALUE_ERROR,
        msg="Should reject a GeometryCollection whose member has a string coordinate",
    ),
    CommandTestCase(
        id="geoIntersects_with_extra_geoNear_operator_rejected",
        indexes=SPHERE,
        docs=[{"_id": 1, "loc": _point(1, 1)}],
        command=_find({"loc": {"$geoIntersects": {"$geometry": _square(0, 2)}, "$geoNear": {}}}),
        error_code=BAD_VALUE_ERROR,
        msg="Should reject an empty $geoNear after $geoIntersects on the same field",
    ),
    CommandTestCase(
        id="geoIntersects_with_other_operator_same_field",
        indexes=SPHERE,
        docs=[{"_id": 1, "loc": _point(1, 1)}, {"_id": 2, "loc": _point(1.5, 1.5)}],
        command=_find(
            {"loc": {"$eq": _point(1, 1), "$geoIntersects": {"$geometry": _square(0, 2)}}}
        ),
        error_code=BAD_VALUE_ERROR,
        msg="Should reject $geoIntersects after $eq on the same field",
    ),
]


TABLE_TESTS: list[CommandTestCase] = _table_cases("$geoIntersects")


ALL_TESTS = (
    EDGE_TESTS
    + MATRIX_TESTS
    + MERIDIAN_TESTS
    + MULTI_TESTS
    + DECIMAL_TESTS
    + VALIDATION_TESTS
    + TABLE_TESTS
)


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_geoIntersects_shapes(database_client, collection, test):
    """Test $geoIntersects over stored shapes and its argument validation."""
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
