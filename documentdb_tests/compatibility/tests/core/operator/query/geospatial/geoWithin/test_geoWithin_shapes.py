"""Tests for $geoWithin over stored shapes, big polygons and legacy shapes.

Covers legacy shapes against stored GeoJSON points, polygons larger than a hemisphere
given with the strict winding crs (queries, writes, n-sided rings, rejected shapes and
index builds), stored geometries that carry a crs, exact results after an index scan,
geo predicates inside $or, containment of points, lines and polygons including thin,
long and overlapping polygons, and $centerSphere over lines and polygons.
"""

import math

import pytest
from pymongo import IndexModel

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import (
    BAD_VALUE_ERROR,
    CANNOT_CREATE_INDEX_ERROR,
    CANT_EXTRACT_GEO_KEYS_ERROR,
    LOCATION_ARRAY_FORMAT_ERROR,
)
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_constants import FLOAT_NEGATIVE_INFINITY

SPHERE = [IndexModel([("loc", "2dsphere")])]


FLAT = [IndexModel([("loc", "2d")])]


STRICT_CRS = {"type": "name", "properties": {"name": "urn:x-mongodb:crs:strictwinding:EPSG:4326"}}


NAMED_CRS = {"type": "name", "properties": {"name": "EPSG:4326"}}


def _case(case_id, **fields):
    return CommandTestCase(id=case_id, **fields)


def _point(x, y):
    return {"type": "Point", "coordinates": [x, y]}


def _line(*points):
    return {"type": "LineString", "coordinates": [list(p) for p in points]}


def _ring(x0, y0, x1, y1):
    return [[x0, y0], [x1, y0], [x1, y1], [x0, y1], [x0, y0]]


def _rect(x0, y0, x1, y1):
    return {"type": "Polygon", "coordinates": [_ring(x0, y0, x1, y1)]}


def _square(lo, hi):
    return _rect(lo, lo, hi, hi)


def _strict(geometry):
    return {**geometry, "crs": STRICT_CRS}


def _find(flt, sort=True):
    cmd = {"filter": flt, "projection": {"_id": 1}}
    if sort:
        cmd["sort"] = {"_id": 1}
    return lambda ctx: {"find": ctx.collection, **cmd}


def _within(geometry):
    return {"loc": {"$geoWithin": {"$geometry": geometry}}}


def _insert(*docs):
    return lambda ctx: {"insert": ctx.collection, "documents": list(docs)}


def _create(key):
    return lambda ctx: {"createIndexes": ctx.collection, "indexes": [{"key": key, "name": "idx"}]}


# Property [Legacy shapes]: legacy shapes against a stored GeoJSON point.
LEGACY_DOCS = [{"_id": 1, "loc": _point(2, 2)}, {"_id": 2, "loc": _point(30, 30)}]


LEGACY_SHAPES = {
    "box": {"$box": [[0, 0], [4, 4]]},
    "polygon": {"$polygon": [[0, 0], [4, 0], [4, 4], [0, 4]]},
    "center": {"$center": [[0, 0], 5]},
    "centerSphere": {"$centerSphere": [[0, 0], 0.1]},
}


# Property [Big polygons]: a ring with the strict winding crs whose interior is on its
# left, so a clockwise ring around a small square covers the rest of the globe.
SMALL_CCW = _strict(_square(-10, 10))


BIG_CW = _strict(
    {"type": "Polygon", "coordinates": [[[-10, -10], [-10, 10], [10, 10], [10, -10], [-10, -10]]]}
)


BIG_DOCS = [
    {"_id": 1, "loc": _point(0, 0)},
    {"_id": 2, "loc": _point(50, 50)},
    {"_id": 3, "loc": _line((40, 0), (60, 0))},
    {"_id": 4, "loc": _rect(-5, -5, 5, 5)},
    {"_id": 5, "loc": _line((5, 0), (15, 0))},
]


def _n_gon(n, radius, clockwise):
    """A ring of n vertices on a circle of the given radius in degrees around (0, 0)."""
    step = -1 if clockwise else 1
    ring = [
        [
            round(radius * math.cos(2 * math.pi * i / n), 6),
            round(radius * math.sin(2 * math.pi * i / n), 6),
        ]
        for i in range(0, step * n, step)
    ]
    return _strict({"type": "Polygon", "coordinates": [ring + [ring[0]]]})


NGON_DOCS = [
    {"_id": 1, "loc": _point(0, 0)},
    {"_id": 2, "loc": _point(15, 15)},
    {"_id": 3, "loc": _point(-35, 10)},
    {"_id": 4, "loc": _point(120, -60)},
]


# Property [Big polygons]: stored geometries that carry a crs member.
CRS_DOCS = [
    {"_id": 1, "loc": _strict(_square(1, 2))},
    {"_id": 2, "loc": {**_square(3, 4), "crs": NAMED_CRS}},
    {"_id": 3, "loc": _square(5, 6)},
]


# Property [Index scan results]: results after an index scan are exact.
NEAR_EDGE_DOCS = [
    {"_id": 1, "loc": [0.0, 0.0]},
    {"_id": 2, "loc": [0.5, 0.0]},
    {"_id": 3, "loc": [0.62, 0.0]},
    {"_id": 4, "loc": [0.0, 0.7]},
]


# Property [Query combination]: geo predicates inside $or.
OR_DOCS = [
    {"_id": 1, "k": 0, "pair": [0.1, 0.1], "loc": _point(0.1, 0.1)},
    {"_id": 2, "k": 0, "pair": [10, 0.5], "loc": _point(10, 0.5)},
    {"_id": 3, "k": 7, "pair": [40, 40], "loc": _point(40, 40)},
    {"_id": 4, "k": 0, "pair": [-20, -20], "loc": _point(-20, -20)},
]


# Property [Shape semantics]: which stored shapes $geoWithin and $geoIntersects match.
SHAPE_DOCS = [
    {"_id": 1, "loc": _point(1, 1)},
    {"_id": 2, "loc": _line((1, 2), (3, 2))},
    {"_id": 3, "loc": _square(2, 3)},
    {"_id": 4, "loc": _line((4, 4), (9, 4))},
    {"_id": 5, "loc": _square(4, 8)},
]


# Property [Legacy shapes]: $centerSphere over stored lines and polygons.
SPHERE_SHAPES = [
    {"_id": 1, "loc": _point(0.5, 0.5)},
    {"_id": 2, "loc": _line((0.2, 0.2), (0.6, 0.6))},
    {"_id": 3, "loc": _square(0.1, 0.4)},
    {"_id": 4, "loc": _line((0.5, 0.5), (5, 5))},
    {
        "_id": 5,
        "loc": {
            "type": "MultiPolygon",
            "coordinates": [_square(0.1, 0.2)["coordinates"], _square(-0.3, -0.2)["coordinates"]],
        },
    },
]


LEGACY_TESTS: list[CommandTestCase] = [
    _case(
        "legacy_shapes_against_stored_geojson_point_box_no_index",
        docs=LEGACY_DOCS,
        command=_find({"loc": {"$geoWithin": LEGACY_SHAPES["box"]}}),
        expected=[{"_id": 1}],
        msg="Should match the stored GeoJSON point inside the $box",
    ),
    _case(
        "legacy_shapes_against_stored_geojson_point_polygon_no_index",
        docs=LEGACY_DOCS,
        command=_find({"loc": {"$geoWithin": LEGACY_SHAPES["polygon"]}}),
        expected=[{"_id": 1}],
        msg="Should match the stored GeoJSON point inside the $polygon",
    ),
    _case(
        "legacy_shapes_against_stored_geojson_point_center_no_index",
        docs=LEGACY_DOCS,
        command=_find({"loc": {"$geoWithin": LEGACY_SHAPES["center"]}}),
        expected=[{"_id": 1}],
        msg="Should match the stored GeoJSON point inside the $center circle",
    ),
    _case(
        "legacy_shapes_against_stored_geojson_point_centerSphere_no_index",
        docs=LEGACY_DOCS,
        command=_find({"loc": {"$geoWithin": LEGACY_SHAPES["centerSphere"]}}),
        expected=[{"_id": 1}],
        msg="Should match the stored GeoJSON point inside the $centerSphere",
    ),
    _case(
        "legacy_shapes_against_stored_geojson_point_box_2dsphere",
        indexes=SPHERE,
        docs=LEGACY_DOCS,
        command=_find({"loc": {"$geoWithin": LEGACY_SHAPES["box"]}}),
        expected=[{"_id": 1}],
        msg="Should match the point inside the $box with a 2dsphere index",
    ),
    _case(
        "legacy_shapes_against_stored_geojson_point_polygon_2dsphere",
        indexes=SPHERE,
        docs=LEGACY_DOCS,
        command=_find({"loc": {"$geoWithin": LEGACY_SHAPES["polygon"]}}),
        expected=[{"_id": 1}],
        msg="Should match the point inside the $polygon with a 2dsphere index",
    ),
    _case(
        "legacy_shapes_against_stored_geojson_point_center_2dsphere",
        indexes=SPHERE,
        docs=LEGACY_DOCS,
        command=_find({"loc": {"$geoWithin": LEGACY_SHAPES["center"]}}),
        expected=[{"_id": 1}],
        msg="Should match the point inside the $center circle with a 2dsphere index",
    ),
    _case(
        "legacy_shapes_against_stored_geojson_point_centerSphere_2dsphere",
        indexes=SPHERE,
        docs=LEGACY_DOCS,
        command=_find({"loc": {"$geoWithin": LEGACY_SHAPES["centerSphere"]}}),
        expected=[{"_id": 1}],
        msg="Should match the point inside the $centerSphere with a 2dsphere index",
    ),
    _case(
        "legacy_shapes_against_stored_geojson_point_2d_index_insert",
        indexes=FLAT,
        command=_insert({"_id": 1, "loc": _point(2, 2)}),
        expected={"n": 0, "writeErrors": [{"code": LOCATION_ARRAY_FORMAT_ERROR}]},
        msg="Should reject storing a GeoJSON point under a 2d index",
    ),
]


BIG_POLYGON_TESTS: list[CommandTestCase] = [
    _case(
        "big_polygon_within_and_intersects_counts_within_big",
        docs=BIG_DOCS,
        command=_find(_within(BIG_CW)),
        expected=[{"_id": 2}, {"_id": 3}],
        msg="Should return the geometries wholly outside the small square",
    ),
    _case(
        "big_polygon_within_and_intersects_counts_within_small",
        docs=BIG_DOCS,
        command=_find(_within(SMALL_CCW)),
        expected=[{"_id": 1}, {"_id": 4}],
        msg="Should return the geometries wholly inside the counter-clockwise square",
    ),
    _case(
        "big_polygon_within_and_intersects_counts_within_big_2dsphere",
        indexes=SPHERE,
        docs=BIG_DOCS,
        command=_find(_within(BIG_CW)),
        expected=[{"_id": 2}, {"_id": 3}],
        msg="Should return the same geometries through a 2dsphere index",
    ),
    _case(
        "big_polygon_index_build_and_insert_index_build",
        docs=[{"_id": 1, "loc": BIG_CW}],
        command=_create({"loc": "2dsphere"}),
        error_code=CANT_EXTRACT_GEO_KEYS_ERROR,
        msg="Should fail to build a 2dsphere index over a stored big polygon",
    ),
    _case(
        "big_polygon_index_build_and_insert_insert",
        indexes=SPHERE,
        command=_insert({"_id": 1, "loc": BIG_CW}),
        expected={"n": 0, "writeErrors": [{"code": CANT_EXTRACT_GEO_KEYS_ERROR}]},
        msg="Should reject storing a big polygon under a 2dsphere index",
    ),
    _case(
        "big_polygon_rejected_shapes_multipolygon",
        docs=BIG_DOCS,
        command=_find(
            _within(
                _strict({"type": "MultiPolygon", "coordinates": [_square(0, 1)["coordinates"]]})
            )
        ),
        error_code=BAD_VALUE_ERROR,
        msg="Should reject a MultiPolygon with the strict winding crs",
    ),
    _case(
        "big_polygon_nsided_counts_octagon_counter_clockwise",
        docs=NGON_DOCS,
        command=_find(_within(_n_gon(8, 30, clockwise=False))),
        expected=[{"_id": 1}, {"_id": 2}],
        msg="Should return the points inside a counter-clockwise octagon",
    ),
    _case(
        "big_polygon_nsided_counts_octagon_clockwise",
        docs=NGON_DOCS,
        command=_find(_within(_n_gon(8, 30, clockwise=True))),
        expected=[{"_id": 3}, {"_id": 4}],
        msg="Should return the points outside a clockwise octagon",
    ),
    _case(
        "big_polygon_nsided_counts_many_sided_counter_clockwise_aggregate",
        docs=NGON_DOCS,
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [
                {"$match": _within(_n_gon(720, 40, clockwise=False))},
                {"$sort": {"_id": 1}},
                {"$project": {"_id": 1}},
            ],
            "cursor": {},
        },
        expected=[{"_id": 1}, {"_id": 2}, {"_id": 3}],
        msg="Should return the points inside a 720-sided ring through $match",
    ),
    _case(
        "big_polygon_invalid_rejected_self_intersecting",
        docs=NGON_DOCS,
        command=_find(
            _within(
                _strict(
                    {
                        "type": "Polygon",
                        "coordinates": [[[0, 0], [20, 20], [20, 0], [0, 20], [0, 0]]],
                    }
                )
            )
        ),
        error_code=BAD_VALUE_ERROR,
        msg="Should reject a self-intersecting ring with the strict winding crs",
    ),
    _case(
        "big_polygon_invalid_rejected_too_few_points",
        docs=NGON_DOCS,
        command=_find(
            _within(_strict({"type": "Polygon", "coordinates": [[[0, 0], [20, 0], [0, 0]]]}))
        ),
        error_code=BAD_VALUE_ERROR,
        msg="Should reject a ring of three positions with the strict winding crs",
    ),
    _case(
        "big_polygon_index_types_rejected_compound_text",
        docs=[{"_id": 1, "loc": BIG_CW, "txt": "words"}],
        command=_create({"loc": "2dsphere", "txt": "text"}),
        error_code=CANNOT_CREATE_INDEX_ERROR,
        msg="Should reject a compound index of a 2dsphere and a text key",
    ),
    _case(
        "big_polygon_index_types_rejected_2d",
        docs=[{"_id": 1, "loc": BIG_CW}],
        command=_create({"loc": "2d"}),
        error_code=LOCATION_ARRAY_FORMAT_ERROR,
        msg="Should fail to build a 2d index over a stored big polygon",
    ),
    _case(
        "big_polygon_index_types_rejected_geoHaystack",
        docs=[{"_id": 1, "loc": [1, 1], "k": 1}],
        command=_create({"loc": "geoHaystack", "k": 1}),
        error_code=CANNOT_CREATE_INDEX_ERROR,
        msg="Should reject a geoHaystack index",
    ),
    _case(
        "big_polygon_writes_with_geo_filter_delete",
        docs=BIG_DOCS,
        command=lambda ctx: {
            "delete": ctx.collection,
            "deletes": [{"q": _within(BIG_CW), "limit": 0}],
        },
        expected={"n": 2},
        msg="Should delete every geometry wholly inside the big polygon",
    ),
    _case(
        "big_polygon_writes_with_geo_filter_remaining_after_delete",
        docs=BIG_DOCS,
        setup=lambda coll: coll.delete_many(_within(BIG_CW)),
        command=_find({}),
        expected=[{"_id": 1}, {"_id": 4}, {"_id": 5}],
        msg="Should keep only the geometries that touch the small square",
    ),
]


CRS_TESTS: list[CommandTestCase] = [
    _case(
        "stored_crs_geometries_ignored_or_matched_within",
        docs=CRS_DOCS,
        command=_find(_within(_square(0, 7))),
        expected=[{"_id": 2}, {"_id": 3}],
        msg="Should match the stored polygons with the default and the named crs",
    ),
    _case(
        "stored_crs_geometries_ignored_or_matched_2dsphere",
        indexes=SPHERE,
        docs=CRS_DOCS[1:],
        command=_find(_within(_square(0, 7))),
        expected=[{"_id": 2}, {"_id": 3}],
        msg="Should match the named-crs and default polygons through a 2dsphere index",
    ),
    _case(
        "stored_crs_geometries_ignored_or_matched_strict_insert_2dsphere",
        indexes=SPHERE,
        command=_insert(CRS_DOCS[0]),
        expected={"n": 0, "writeErrors": [{"code": CANT_EXTRACT_GEO_KEYS_ERROR}]},
        msg="Should reject storing a strict winding crs polygon under a 2dsphere index",
    ),
]


SCAN_TESTS: list[CommandTestCase] = [
    _case(
        "exact_fetch_after_index_scan_2dsphere",
        indexes=SPHERE,
        docs=NEAR_EDGE_DOCS,
        command=_find({"loc": {"$geoWithin": {"$centerSphere": [[0, 0], 0.01]}}}),
        expected=[{"_id": 1}, {"_id": 2}],
        msg="Should return only the points inside the 0.01 radian circle",
    ),
    _case(
        "exact_fetch_after_index_scan_2d",
        indexes=FLAT,
        docs=NEAR_EDGE_DOCS,
        command=_find({"loc": {"$geoWithin": {"$centerSphere": [[0, 0], 0.01]}}}),
        expected=[{"_id": 1}, {"_id": 2}],
        msg="Should return only the points inside the circle through a 2d index",
    ),
]


OR_TESTS: list[CommandTestCase] = [
    _case(
        "geo_predicates_inside_or_2d_index",
        indexes=[IndexModel([("pair", "2d")])],
        docs=OR_DOCS,
        command=_find({"$or": [{"pair": {"$geoWithin": {"$box": [[-1, -1], [1, 1]]}}}, {"k": 7}]}),
        expected=[{"_id": 1}, {"_id": 3}],
        msg="Should return the union of a $box branch and an equality through a 2d index",
    ),
    _case(
        "or_of_geo_and_other_predicates_same_field",
        indexes=SPHERE,
        docs=OR_DOCS,
        command=_find(
            {"$or": [_within(_square(-1, 1)), {"loc": None}, {"loc": {"$exists": False}}]}
        ),
        expected=[{"_id": 1}],
        msg="Should return the point inside the square for an $or on the same field",
    ),
    _case(
        "or_of_geo_and_other_predicates_other_field",
        indexes=[IndexModel([("loc", "2dsphere")]), IndexModel([("k", 1)])],
        docs=OR_DOCS,
        command=_find({"$or": [_within(_square(-25, -15)), {"k": {"$gt": 5}}]}),
        expected=[{"_id": 3}, {"_id": 4}],
        msg="Should return the point inside the square and the document with k above 5",
    ),
    _case(
        "or_of_geo_and_other_predicates_and_inside_or",
        indexes=SPHERE,
        docs=OR_DOCS,
        command=_find({"$or": [{"$and": [_within(_square(-1, 11)), {"k": 0}]}, {"k": 7}]}),
        expected=[{"_id": 1}, {"_id": 2}, {"_id": 3}],
        msg="Should return the k=0 points inside the square and the k=7 document",
    ),
    _case(
        "or_of_geo_and_other_predicates_2d_index",
        indexes=[IndexModel([("pair", "2d"), ("k", 1)])],
        docs=OR_DOCS,
        command=_find(
            {
                "$or": [
                    {"pair": {"$geoWithin": {"$center": [[0, 0], 1]}}},
                    {"pair": {"$geoWithin": {"$center": [[-20, -20], 1]}}},
                ]
            }
        ),
        expected=[{"_id": 1}, {"_id": 4}],
        msg="Should return the points in either circle through a compound 2d index",
    ),
]


SHAPE_TESTS: list[CommandTestCase] = [
    _case(
        "s2index_shapes_within_and_intersects_within",
        indexes=SPHERE,
        docs=SHAPE_DOCS,
        command=_find(_within(_square(0, 5))),
        expected=[{"_id": 1}, {"_id": 2}, {"_id": 3}],
        msg="Should return only the shapes wholly inside the square",
    ),
    _case(
        "within_line_and_polygon_containment",
        indexes=SPHERE,
        docs=SHAPE_DOCS,
        command=_find(_within(_square(3.5, 10))),
        expected=[{"_id": 4}, {"_id": 5}],
        msg="Should return the line and the polygon wholly inside and not the ones crossing",
    ),
    _case(
        "legacy_points_found_by_2dsphere_queries_within",
        indexes=SPHERE,
        docs=[{"_id": 1, "loc": [1.5, 2.5]}, {"_id": 2, "loc": [15, 25]}],
        command=_find(_within(_square(0, 5))),
        expected=[{"_id": 1}],
        msg="Should match the stored coordinate pair inside the polygon",
    ),
    _case(
        "large_polygon_within_dense_points",
        indexes=SPHERE,
        docs=[{"_id": 0, "loc": _point(0, 0)}]
        + [{"_id": i + 1, "loc": _point(60 + i * 0.001, 60)} for i in range(50)],
        command=_find(_within(_square(-20, 20))),
        expected=[{"_id": 0}],
        msg="Should return only the origin point inside the large polygon",
    ),
    _case(
        "odd_shapes_within_and_intersects_thin",
        indexes=SPHERE,
        docs=[{"_id": 1, "loc": _point(0.00005, 1)}, {"_id": 2, "loc": _point(0.0002, 1)}],
        command=_find(_within(_rect(0, 0, 0.0001, 2))),
        expected=[{"_id": 1}],
        msg="Should return only the point inside the very thin polygon",
    ),
    _case(
        "odd_shapes_within_and_intersects_long",
        indexes=SPHERE,
        docs=[{"_id": 1, "loc": _point(100, 0.5)}, {"_id": 2, "loc": _point(100, 1.5)}],
        command=_find(
            _within(
                {
                    "type": "Polygon",
                    "coordinates": [
                        [[-170, 0], [0, 0], [170, 0], [170, 1], [0, 1], [-170, 1], [-170, 0]]
                    ],
                }
            )
        ),
        expected=[{"_id": 1}, {"_id": 2}],
        msg="Should return both points below the geodesic upper edge of the long polygon",
    ),
    _case(
        "overlapping_polygons_within_and_intersects_within",
        indexes=SPHERE,
        docs=[
            {"_id": 1, "loc": _square(0, 4)},
            {"_id": 2, "loc": _square(2, 6)},
            {"_id": 3, "loc": _rect(4, 0, 8, 4)},
            {"_id": 4, "loc": _square(1, 2)},
            {"_id": 5, "loc": _square(20, 22)},
        ],
        command=_find(_within(_rect(-1, -1, 5, 5))),
        expected=[{"_id": 1}, {"_id": 4}],
        msg="Should return only the polygons wholly inside the query rectangle",
    ),
]


CENTER_SPHERE_TESTS: list[CommandTestCase] = [
    _case(
        "centerSphere_on_lines_and_polygons_no_index",
        docs=SPHERE_SHAPES,
        command=_find({"loc": {"$geoWithin": {"$centerSphere": [[0, 0], 0.02]}}}),
        expected=[{"_id": 1}, {"_id": 2}, {"_id": 3}, {"_id": 5}],
        msg="Should return the shapes wholly inside the circle",
    ),
    _case(
        "centerSphere_on_lines_and_polygons_2dsphere",
        indexes=SPHERE,
        docs=SPHERE_SHAPES,
        command=_find({"loc": {"$geoWithin": {"$centerSphere": [[0, 0], 0.02]}}}),
        expected=[{"_id": 1}, {"_id": 2}, {"_id": 3}, {"_id": 5}],
        msg="Should return the shapes wholly inside the circle through a 2dsphere index",
    ),
    _case(
        "centerSphere_negative_infinity_longitude_rejected",
        docs=SPHERE_SHAPES,
        command=_find(
            {"loc": {"$geoWithin": {"$centerSphere": [[FLOAT_NEGATIVE_INFINITY, 0], 0.02]}}}
        ),
        error_code=BAD_VALUE_ERROR,
        msg="Should reject a $centerSphere center with -Infinity longitude",
    ),
]


ALL_TESTS = (
    LEGACY_TESTS
    + BIG_POLYGON_TESTS
    + CRS_TESTS
    + SCAN_TESTS
    + OR_TESTS
    + SHAPE_TESTS
    + CENTER_SPHERE_TESTS
)


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_geoWithin_shapes(database_client, collection, test):
    """Test $geoWithin over stored shapes, big polygons and legacy shapes."""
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
    )
