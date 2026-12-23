"""Tests for the keys a 2dsphere index extracts from stored values.

Covers empty documents and empty arrays at the indexed path, arrays of documents on a
nested indexed path, compound indexes whose non-geo key holds an array, arrays that hold
GeoJSON values, GeoJSON shapes with empty or missing coordinates, values a 2d index
cannot index, Decimal128 coordinates that are not finite, and the same valid and invalid
values under several index shapes.
"""

from typing import Any

import pytest
from pymongo import IndexModel

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import (
    CANT_EXTRACT_GEO_KEYS_ERROR,
    GEO_2D_COORDINATE_PAIR_REQUIRED_ERROR,
    LOCATION_ARRAY_FORMAT_ERROR,
)
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_constants import (
    DECIMAL128_INFINITY,
    DECIMAL128_INT64_OVERFLOW,
    DECIMAL128_NAN,
    DECIMAL128_NEGATIVE_INFINITY,
)

pytestmark = pytest.mark.index

SPHERE = [IndexModel([("loc", "2dsphere")])]
NESTED_SPHERE = [IndexModel([("a.loc", "2dsphere")])]
FLAT = [IndexModel([("loc", "2d")])]


def _point(x, y):
    return {"type": "Point", "coordinates": [x, y]}


def _square(lo, hi):
    return {
        "type": "Polygon",
        "coordinates": [[[lo, lo], [hi, lo], [hi, hi], [lo, hi], [lo, lo]]],
    }


def _insert(*docs):
    return lambda ctx: {"insert": ctx.collection, "documents": list(docs)}


def _find(flt):
    return lambda ctx: {
        "find": ctx.collection,
        "filter": flt,
        "projection": {"_id": 1},
        "sort": {"_id": 1},
    }


def _count():
    return lambda ctx: {"count": ctx.collection}


def _within(path, lo, hi):
    return {path: {"$geoWithin": {"$geometry": _square(lo, hi)}}}


def _intersects(path, geometry):
    return {path: {"$geoIntersects": {"$geometry": geometry}}}


def _create(*indexes):
    return lambda ctx: {
        "createIndexes": ctx.collection,
        "indexes": [{"key": key, "name": name} for key, name in indexes],
    }


def _create_index(key):
    return lambda coll: coll.create_index(key)


def _try_insert(doc):
    return lambda coll: execute_command(coll, {"insert": coll.name, "documents": [doc]})


# Property [Index key extraction]: an empty document or empty array at the indexed path
# produces no geo key, so the insert succeeds and no geo query matches the document.
EXTRACTION_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        id="empty_object_insert_succeeds",
        indexes=SPHERE,
        command=_insert({"_id": 1, "loc": {}}),
        expected={"n": 1},
        msg="Should accept an empty document at the 2dsphere path",
    ),
    CommandTestCase(
        id="empty_object_not_matched_by_geo_queries_geoWithin",
        indexes=SPHERE,
        docs=[{"_id": 1, "loc": _point(3.5, 4.5)}, {"_id": 2, "loc": {}}],
        command=_find(_within("loc", 0, 10)),
        expected=[{"_id": 1}],
        msg="Should return only the point document for $geoWithin",
    ),
    CommandTestCase(
        id="empty_object_not_matched_by_geo_queries_geoIntersects",
        indexes=SPHERE,
        docs=[{"_id": 1, "loc": _point(3.5, 4.5)}, {"_id": 2, "loc": {}}],
        command=_find(_intersects("loc", _point(3.5, 4.5))),
        expected=[{"_id": 1}],
        msg="Should return only the point document for $geoIntersects",
    ),
    CommandTestCase(
        id="empty_array_in_geo_field_insert_single_key",
        indexes=SPHERE,
        command=_insert({"_id": 1, "loc": []}),
        expected={"n": 1},
        msg="Should accept an empty array at the 2dsphere path",
    ),
    CommandTestCase(
        id="empty_array_in_geo_field_insert_nested_path",
        indexes=NESTED_SPHERE,
        command=_insert({"_id": 1, "a": {"loc": []}}),
        expected={"n": 1},
        msg="Should accept an empty array at a nested 2dsphere path",
    ),
    CommandTestCase(
        id="empty_array_in_geo_field_insert_compound",
        indexes=[IndexModel([("loc", "2dsphere"), ("k", 1)])],
        command=_insert({"_id": 1, "loc": [], "k": 4}),
        expected={"n": 1},
        msg="Should accept an empty array at the geo key of a compound index",
    ),
    CommandTestCase(
        id="empty_array_in_geo_field_insert_not_matched",
        indexes=SPHERE,
        docs=[{"_id": 1, "loc": []}, {"_id": 2, "loc": _point(-2.25, 1.75)}],
        command=_find(_within("loc", -5, 5)),
        expected=[{"_id": 2}],
        msg="Should return only the point document, not the empty array",
    ),
]

# Property [Multikey on nested path]: a nested indexed path reached through an array of
# documents indexes the geometry of every element.
NESTED_PATH_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        id="nested_path_array_of_documents_insert",
        indexes=NESTED_SPHERE,
        command=_insert({"_id": 1, "a": [{"loc": _point(6.5, 2.5)}, {"loc": _point(8.5, 3.5)}]}),
        expected={"n": 1},
        msg="Should accept an array of documents that each hold a point at the indexed path",
    ),
    CommandTestCase(
        id="nested_path_array_of_documents_query",
        indexes=NESTED_SPHERE,
        docs=[
            {"_id": 1, "a": [{"loc": _point(6.5, 2.5)}, {"loc": _point(8.5, 3.5)}]},
            {"_id": 2, "a": [{"loc": _point(-6.5, -2.5)}]},
        ],
        command=_find(_intersects("a.loc", _point(8.5, 3.5))),
        expected=[{"_id": 1}],
        msg="Should return the document once when its second element matches",
    ),
    CommandTestCase(
        id="nested_path_array_single_element_insert",
        indexes=NESTED_SPHERE,
        docs=[{"_id": 1, "a": [{"loc": _point(4.25, 9.75)}]}],
        command=_find(_within("a.loc", 0, 10)),
        expected=[{"_id": 1}],
        msg="Should index a one-element array of documents and return the document",
    ),
    CommandTestCase(
        id="create_index_over_nested_array_documents",
        docs=[{"_id": 1, "a": [{"loc": _point(1.5, 1.5)}, {"loc": _point(2.5, 2.5)}]}],
        command=_create(({"a.loc": "2dsphere"}, "a_loc_geo")),
        expected={
            "numIndexesBefore": 1,
            "numIndexesAfter": 2,
            "createdCollectionAutomatically": False,
        },
        msg="Should build a 2dsphere index over existing arrays of documents",
    ),
    CommandTestCase(
        id="create_index_over_nested_array_documents_query",
        docs=[{"_id": 1, "a": [{"loc": _point(1.5, 1.5)}, {"loc": _point(2.5, 2.5)}]}],
        setup=_create_index([("a.loc", "2dsphere")]),
        command=_find(_intersects("a.loc", _point(2.5, 2.5))),
        expected=[{"_id": 1}],
        msg="Should return the document through an index built after the insert",
    ),
    CommandTestCase(
        id="nested_path_array_mixed_elements_insert",
        indexes=NESTED_SPHERE,
        docs=[{"_id": 1, "a": [{"loc": _point(5.5, 5.5)}, None, {}, []]}],
        command=_find(_intersects("a.loc", _point(5.5, 5.5))),
        expected=[{"_id": 1}],
        msg="Should index the one point element next to null, empty document and empty array",
    ),
    CommandTestCase(
        id="array_without_geo_elements_on_nested_path_insert",
        indexes=NESTED_SPHERE,
        command=_insert({"_id": 1, "a": [{}, 12, "text", None, []]}),
        expected={"n": 1},
        msg="Should accept an array whose elements hold no geometry at the nested path",
    ),
    CommandTestCase(
        id="array_without_geo_elements_on_nested_path_insert_not_matched",
        indexes=NESTED_SPHERE,
        docs=[{"_id": 1, "a": [{}, 12, "text", None, []]}, {"_id": 2, "a": {"loc": _point(1, 2)}}],
        command=_find(_within("a.loc", -10, 10)),
        expected=[{"_id": 2}],
        msg="Should return only the document with a point at the nested path",
    ),
]

# Property [Compound multikey]: a compound index whose non-geo key holds an array.
COMPOUND_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        id="compound_array_before_geo_field",
        indexes=[IndexModel([("tags", 1), ("loc", "2dsphere")])],
        docs=[
            {"_id": 1, "tags": ["red", "blue"], "loc": _point(7.5, -3.5)},
            {"_id": 2, "tags": ["red"], "loc": _point(7.5, -3.5)},
        ],
        command=_find({"tags": "blue", **_within("loc", -10, 10)}),
        expected=[{"_id": 1}],
        msg="Should return the document whose array key matches and whose point is inside",
    ),
    CommandTestCase(
        id="compound_array_after_geo_field",
        indexes=[IndexModel([("loc", "2dsphere"), ("tags", 1)])],
        docs=[
            {"_id": 1, "tags": ["green", "gold"], "loc": _point(-7.5, 3.5)},
            {"_id": 2, "tags": ["green"], "loc": _point(-7.5, 3.5)},
        ],
        command=_find({"tags": "gold", **_within("loc", -10, 10)}),
        expected=[{"_id": 1}],
        msg="Should return the document whose array key matches when the geo key is first",
    ),
]

# Property [Index key validation]: values a geo index cannot extract keys from are
# rejected on insert.
VALIDATION_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        id="single_element_array_of_geojson_rejected",
        indexes=SPHERE,
        command=_insert({"_id": 1, "loc": [_point(2, 3)]}),
        expected={"n": 0, "writeErrors": [{"code": CANT_EXTRACT_GEO_KEYS_ERROR}]},
        msg="Should reject an array holding one GeoJSON point",
    ),
    CommandTestCase(
        id="array_of_geojson_with_null_rejected",
        indexes=SPHERE,
        command=_insert({"_id": 1, "loc": [_point(2, 3), None]}),
        expected={"n": 0, "writeErrors": [{"code": CANT_EXTRACT_GEO_KEYS_ERROR}]},
        msg="Should reject an array holding a GeoJSON point and null",
    ),
    CommandTestCase(
        id="array_of_arrays_rejected_coordinate_pair",
        indexes=SPHERE,
        command=_insert({"_id": 1, "loc": [[4, 5]]}),
        expected={"n": 0, "writeErrors": [{"code": CANT_EXTRACT_GEO_KEYS_ERROR}]},
        msg="Should reject an array holding one coordinate pair",
    ),
    CommandTestCase(
        id="array_of_arrays_rejected_empty_inner",
        indexes=SPHERE,
        command=_insert({"_id": 1, "loc": [[]]}),
        expected={"n": 0, "writeErrors": [{"code": CANT_EXTRACT_GEO_KEYS_ERROR}]},
        msg="Should reject an array holding an empty array",
    ),
    CommandTestCase(
        id="array_with_scalar_and_geojson_rejected",
        indexes=SPHERE,
        command=_insert({"_id": 1, "loc": ["text", 9, _point(2, 3)]}),
        expected={"n": 0, "writeErrors": [{"code": CANT_EXTRACT_GEO_KEYS_ERROR}]},
        msg="Should reject an array holding a string, a number and a GeoJSON point",
    ),
    CommandTestCase(
        id="nested_path_array_of_geojson_rejected",
        indexes=NESTED_SPHERE,
        command=_insert({"_id": 1, "a": {"loc": [_point(1, 1), _point(2, 2)]}}),
        expected={"n": 0, "writeErrors": [{"code": CANT_EXTRACT_GEO_KEYS_ERROR}]},
        msg="Should reject an array of GeoJSON points at a nested path",
    ),
    CommandTestCase(
        id="nested_path_array_of_geojson_rejected_compound",
        indexes=[IndexModel([("a.loc", "2dsphere"), ("k", 1)])],
        command=_insert({"_id": 1, "k": 2, "a": {"loc": [_point(1, 1), _point(2, 2)]}}),
        expected={"n": 0, "writeErrors": [{"code": CANT_EXTRACT_GEO_KEYS_ERROR}]},
        msg="Should reject an array of GeoJSON points at the geo key of a compound index",
    ),
    CommandTestCase(
        id="linestring_with_empty_position_rejected_last",
        indexes=SPHERE,
        command=_insert({"_id": 1, "loc": {"type": "LineString", "coordinates": [[1, 2], []]}}),
        expected={"n": 0, "writeErrors": [{"code": CANT_EXTRACT_GEO_KEYS_ERROR}]},
        msg="Should reject a LineString whose last position is empty",
    ),
    CommandTestCase(
        id="linestring_with_empty_position_rejected_first",
        indexes=SPHERE,
        command=_insert({"_id": 1, "loc": {"type": "LineString", "coordinates": [[], [1, 2]]}}),
        expected={"n": 0, "writeErrors": [{"code": CANT_EXTRACT_GEO_KEYS_ERROR}]},
        msg="Should reject a LineString whose first position is empty",
    ),
    CommandTestCase(
        id="linestring_without_positions_rejected",
        indexes=SPHERE,
        command=_insert({"_id": 1, "loc": {"type": "LineString", "coordinates": []}}),
        expected={"n": 0, "writeErrors": [{"code": CANT_EXTRACT_GEO_KEYS_ERROR}]},
        msg="Should reject a LineString with no positions",
    ),
    CommandTestCase(
        id="polygon_ring_with_empty_position_rejected",
        indexes=SPHERE,
        command=_insert(
            {
                "_id": 1,
                "loc": {"type": "Polygon", "coordinates": [[[0, 0], [3, 0], [], [0, 3], [0, 0]]]},
            }
        ),
        expected={"n": 0, "writeErrors": [{"code": CANT_EXTRACT_GEO_KEYS_ERROR}]},
        msg="Should reject a Polygon ring that holds an empty position",
    ),
    CommandTestCase(
        id="polygon_ring_with_empty_position_rejected_empty_ring",
        indexes=SPHERE,
        command=_insert({"_id": 1, "loc": {"type": "Polygon", "coordinates": [[]]}}),
        expected={"n": 0, "writeErrors": [{"code": CANT_EXTRACT_GEO_KEYS_ERROR}]},
        msg="Should reject a Polygon whose only ring is empty",
    ),
    CommandTestCase(
        id="polygon_without_rings_rejected",
        indexes=SPHERE,
        command=_insert({"_id": 1, "loc": {"type": "Polygon", "coordinates": []}}),
        expected={"n": 0, "writeErrors": [{"code": CANT_EXTRACT_GEO_KEYS_ERROR}]},
        msg="Should reject a Polygon with no rings",
    ),
    CommandTestCase(
        id="empty_multi_geometry_coordinates_rejected_multipoint",
        indexes=SPHERE,
        command=_insert({"_id": 1, "loc": {"type": "MultiPoint", "coordinates": []}}),
        expected={"n": 0, "writeErrors": [{"code": CANT_EXTRACT_GEO_KEYS_ERROR}]},
        msg="Should reject a MultiPoint with no points",
    ),
    CommandTestCase(
        id="empty_multi_geometry_coordinates_rejected_multilinestring",
        indexes=SPHERE,
        command=_insert({"_id": 1, "loc": {"type": "MultiLineString", "coordinates": []}}),
        expected={"n": 0, "writeErrors": [{"code": CANT_EXTRACT_GEO_KEYS_ERROR}]},
        msg="Should reject a MultiLineString with no lines",
    ),
    CommandTestCase(
        id="empty_multi_geometry_coordinates_rejected_multipolygon",
        indexes=SPHERE,
        command=_insert({"_id": 1, "loc": {"type": "MultiPolygon", "coordinates": []}}),
        expected={"n": 0, "writeErrors": [{"code": CANT_EXTRACT_GEO_KEYS_ERROR}]},
        msg="Should reject a MultiPolygon with no polygons",
    ),
    CommandTestCase(
        id="empty_geometry_collection_rejected",
        indexes=SPHERE,
        command=_insert({"_id": 1, "loc": {"type": "GeometryCollection", "geometries": []}}),
        expected={"n": 0, "writeErrors": [{"code": CANT_EXTRACT_GEO_KEYS_ERROR}]},
        msg="Should reject a GeometryCollection with no member geometries",
    ),
    CommandTestCase(
        id="geometry_collection_with_coordinates_member_rejected",
        indexes=SPHERE,
        command=_insert(
            {"_id": 1, "loc": {"type": "GeometryCollection", "coordinates": [[3, 4], [5, 6]]}}
        ),
        expected={"n": 0, "writeErrors": [{"code": CANT_EXTRACT_GEO_KEYS_ERROR}]},
        msg="Should reject a GeometryCollection that has coordinates instead of geometries",
    ),
    CommandTestCase(
        id="geojson_and_legacy_shapes_rejected_by_2d_index_point",
        indexes=FLAT,
        command=_insert({"_id": 1, "loc": _point(3, 4)}),
        expected={"n": 0, "writeErrors": [{"code": LOCATION_ARRAY_FORMAT_ERROR}]},
        msg="Should reject a GeoJSON Point under a 2d index",
    ),
    CommandTestCase(
        id="geojson_and_legacy_shapes_rejected_by_2d_index_linestring",
        indexes=FLAT,
        command=_insert({"_id": 1, "loc": {"type": "LineString", "coordinates": [[0, 0], [4, 4]]}}),
        expected={"n": 0, "writeErrors": [{"code": LOCATION_ARRAY_FORMAT_ERROR}]},
        msg="Should reject a GeoJSON LineString under a 2d index",
    ),
    CommandTestCase(
        id="geojson_and_legacy_shapes_rejected_by_2d_index_polygon",
        indexes=FLAT,
        command=_insert({"_id": 1, "loc": _square(0, 4)}),
        expected={"n": 0, "writeErrors": [{"code": LOCATION_ARRAY_FORMAT_ERROR}]},
        msg="Should reject a GeoJSON Polygon under a 2d index",
    ),
    CommandTestCase(
        id="geojson_and_legacy_shapes_rejected_by_2d_index_box_document",
        indexes=FLAT,
        command=_insert({"_id": 1, "loc": {"$box": [[0, 0], [4, 4]]}}),
        expected={"n": 0, "writeErrors": [{"code": GEO_2D_COORDINATE_PAIR_REQUIRED_ERROR}]},
        msg="Should reject a legacy box document under a 2d index",
    ),
    CommandTestCase(
        id="geojson_and_legacy_shapes_rejected_by_2d_index_center_document",
        indexes=FLAT,
        command=_insert({"_id": 1, "loc": {"$center": [[0, 0], 3]}}),
        expected={"n": 0, "writeErrors": [{"code": GEO_2D_COORDINATE_PAIR_REQUIRED_ERROR}]},
        msg="Should reject a legacy center document under a 2d index",
    ),
    CommandTestCase(
        id="geojson_and_legacy_shapes_rejected_by_2dsphere_point_array",
        indexes=SPHERE,
        command=_insert({"_id": 1, "loc": [_point(3, 4), _point(5, 6)]}),
        expected={"n": 0, "writeErrors": [{"code": CANT_EXTRACT_GEO_KEYS_ERROR}]},
        msg="Should reject an array of two GeoJSON points under a 2dsphere index",
    ),
    CommandTestCase(
        id="geojson_and_legacy_shapes_rejected_by_2dsphere_box_document",
        indexes=SPHERE,
        command=_insert({"_id": 1, "loc": {"$box": [[0, 0], [4, 4]]}}),
        expected={"n": 0, "writeErrors": [{"code": CANT_EXTRACT_GEO_KEYS_ERROR}]},
        msg="Should reject a legacy box document under a 2dsphere index",
    ),
    CommandTestCase(
        id="geojson_and_legacy_shapes_rejected_by_2dsphere_center_sphere_document",
        indexes=SPHERE,
        command=_insert({"_id": 1, "loc": {"$centerSphere": [[0, 0], 0.25]}}),
        expected={"n": 0, "writeErrors": [{"code": CANT_EXTRACT_GEO_KEYS_ERROR}]},
        msg="Should reject a legacy centerSphere document under a 2dsphere index",
    ),
    CommandTestCase(
        id="invalid_value_in_geo_field_rejected_with_index",
        indexes=SPHERE,
        command=_insert({"_id": 1, "loc": "not a geometry"}),
        expected={"n": 0, "writeErrors": [{"code": CANT_EXTRACT_GEO_KEYS_ERROR}]},
        msg="Should reject a string at the 2dsphere path",
    ),
    CommandTestCase(
        id="invalid_value_in_geo_field_rejected_with_index_collection_empty",
        indexes=SPHERE,
        setup=_try_insert({"_id": 1, "loc": "not a geometry"}),
        command=_count(),
        expected={"n": 0},
        msg="Should leave the collection empty after the rejected insert",
    ),
    CommandTestCase(
        id="invalid_value_in_geo_field_rejected_with_index_point_accepted",
        indexes=SPHERE,
        setup=_try_insert({"_id": 1, "loc": "not a geometry"}),
        command=_insert({"_id": 2, "loc": _point(10, 20)}),
        expected={"n": 1},
        msg="Should accept a valid point after a rejected insert",
    ),
    CommandTestCase(
        id="legacy_polygon_shapes_rejected_by_2dsphere_point_list",
        indexes=SPHERE,
        command=_insert({"_id": 1, "loc": [[0, 0], [0, 6], [6, 6]]}),
        expected={"n": 0, "writeErrors": [{"code": CANT_EXTRACT_GEO_KEYS_ERROR}]},
        msg="Should reject a list of coordinate pairs under a 2dsphere index",
    ),
    CommandTestCase(
        id="legacy_polygon_shapes_rejected_by_2dsphere_embedded_points",
        indexes=SPHERE,
        command=_insert({"_id": 1, "loc": {"p": [0, 0], "q": [0, 6], "r": [6, 6]}}),
        expected={"n": 0, "writeErrors": [{"code": CANT_EXTRACT_GEO_KEYS_ERROR}]},
        msg="Should reject a document of named coordinate pairs under a 2dsphere index",
    ),
    CommandTestCase(
        id="decimal128_non_finite_or_huge_coordinates_rejected_nan",
        indexes=[IndexModel([("loc", "2dsphere"), ("k", 1)])],
        command=_insert({"_id": 1, "k": 1, "loc": _point(DECIMAL128_NAN, 0)}),
        expected={"n": 0, "writeErrors": [{"code": CANT_EXTRACT_GEO_KEYS_ERROR}]},
        msg="Should reject a Decimal128 NaN longitude",
    ),
    CommandTestCase(
        id="decimal128_non_finite_or_huge_coordinates_rejected_infinity",
        indexes=[IndexModel([("loc", "2dsphere"), ("k", 1)])],
        command=_insert({"_id": 1, "k": 1, "loc": _point(0, DECIMAL128_INFINITY)}),
        expected={"n": 0, "writeErrors": [{"code": CANT_EXTRACT_GEO_KEYS_ERROR}]},
        msg="Should reject a Decimal128 Infinity latitude",
    ),
    CommandTestCase(
        id="decimal128_non_finite_or_huge_coordinates_rejected_negative_infinity",
        indexes=[IndexModel([("loc", "2dsphere"), ("k", 1)])],
        command=_insert({"_id": 1, "k": 1, "loc": _point(DECIMAL128_NEGATIVE_INFINITY, 0)}),
        expected={"n": 0, "writeErrors": [{"code": CANT_EXTRACT_GEO_KEYS_ERROR}]},
        msg="Should reject a Decimal128 -Infinity longitude",
    ),
    CommandTestCase(
        id="decimal128_non_finite_or_huge_coordinates_rejected_beyond_int64",
        indexes=[IndexModel([("loc", "2dsphere"), ("k", 1)])],
        command=_insert({"_id": 1, "k": 1, "loc": _point(DECIMAL128_INT64_OVERFLOW, 0)}),
        expected={"n": 0, "writeErrors": [{"code": CANT_EXTRACT_GEO_KEYS_ERROR}]},
        msg="Should reject a Decimal128 longitude beyond the int64 range",
    ),
]

# Property [Index key validation]: the same valid point and invalid polygon under each
# index shape.
_SHAPES: dict[str, Any] = {
    "single": ([("x", "2dsphere")], lambda v: {"x": v}),
    "nested": ([("x.y", "2dsphere")], lambda v: {"x": {"y": v}}),
    "array_position": ([("x.y.0", "2dsphere")], lambda v: {"x": {"y": [v]}}),
    "compound_geo_first": ([("x", "2dsphere"), ("y", 1)], lambda v: {"x": v, "y": 1}),
    "compound_geo_second": ([("y", 1), ("x", "2dsphere")], lambda v: {"x": v, "y": 1}),
}
_UNCLOSED = {"type": "Polygon", "coordinates": [[[0, 0], [5, 0], [5, 5], [0, 5]]]}

SHAPE_TESTS: list[CommandTestCase] = [
    case
    for shape, (key, wrap) in _SHAPES.items()
    for case in (
        CommandTestCase(
            id=f"insert_success_and_error_table_per_index_shape_{shape}_valid_point",
            indexes=[IndexModel(key)],
            command=_insert({"_id": 1, **wrap(_point(11, 12))}),
            expected={"n": 1},
            msg=f"Should accept a valid point under the {shape} index shape",
        ),
        CommandTestCase(
            id=f"insert_success_and_error_table_per_index_shape_{shape}_unclosed_polygon",
            indexes=[IndexModel(key)],
            command=_insert({"_id": 1, **wrap(_UNCLOSED)}),
            expected={"n": 0, "writeErrors": [{"code": CANT_EXTRACT_GEO_KEYS_ERROR}]},
            msg=f"Should reject an unclosed polygon under the {shape} index shape",
        ),
    )
]

ALL_TESTS = EXTRACTION_TESTS + NESTED_PATH_TESTS + COMPOUND_TESTS + VALIDATION_TESTS + SHAPE_TESTS


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_geospatial_index_keys(database_client, collection, test):
    """Test the keys a geo index extracts from stored values."""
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
