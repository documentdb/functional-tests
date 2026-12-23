"""Tests for $nearSphere query forms, restrictions and sparse values.

Covers cursor limit, skip and batch size, compound indexes with array values, documents
whose geo field is reached through an array of documents, documents without geometry
under single, nested and compound indexes, the $geometry and bare point forms with
distance operators inside, beside and outside them, other operators on the same field,
$nearSphere nested in logical operators and $elemMatch, and combinations with $in,
$geoWithin and an explicit sort.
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
    BAD_VALUE_ERROR,
    CANNOT_MIX_GEO_WITH_OTHER_OP_ERROR,
)
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_constants import FLOAT_INFINITY

SPHERE = [IndexModel([("loc", "2dsphere")])]


ORIGIN = [2, 3]


STRICT_CRS = {"type": "name", "properties": {"name": "urn:x-mongodb:crs:strictwinding:EPSG:4326"}}


NAMED_CRS = {"type": "name", "properties": {"name": "EPSG:4326"}}


def _case(case_id, **fields):
    return CommandTestCase(id=case_id, **fields)


def _point(x, y):
    return {"type": "Point", "coordinates": [x, y]}


def _find(flt, **extra):
    return lambda ctx: {"find": ctx.collection, "filter": flt, "projection": {"_id": 1}, **extra}


NEAR = {"$nearSphere": {"$geometry": _point(*ORIGIN)}}


BARE = {"type": "Point", "coordinates": ORIGIN}


SQUARE = {
    "type": "Polygon",
    "coordinates": [[[1.5, 2.5], [3, 2.5], [3, 3.5], [1.5, 3.5], [1.5, 2.5]]],
}


# Five points at distinct distances from ORIGIN, nearest first by _id.
PLACES: list[dict[str, Any]] = [
    {"_id": 1, "k": 1, "name": "p", "loc": _point(2.1, 3)},
    {"_id": 2, "k": 2, "name": "q", "loc": _point(2, 3.3)},
    {"_id": 3, "k": 1, "name": "r", "loc": _point(2.5, 2.5)},
    {"_id": 4, "k": 2, "name": "s", "loc": _point(4, 4)},
    {"_id": 5, "k": 1, "name": "t", "loc": _point(10, 10)},
]


NO_GEOMETRY: list[dict[str, Any]] = [
    {"_id": 11, "loc": {}},
    {"_id": 12, "loc": None},
    {"_id": 13},
]


SCATTER = [
    {"_id": i, "loc": _point(round((i * 0.618) % 20 - 10, 4), round((i * 0.377) % 16 - 8, 4))}
    for i in range(1000)
]


# Property [Compound index]: compound indexes with array values in the other key.
ARRAY_DOCS = [
    {"_id": 1, "tags": ["x", "y"], "deep": {"vals": [7, 8]}, "loc": _point(2.1, 3)},
    {"_id": 2, "tags": ["y"], "deep": {"vals": [9]}, "loc": _point(2, 3.3)},
    {"_id": 3, "tags": [], "deep": {"vals": []}, "loc": _point(2.5, 2.5)},
]


# Property [Multikey]: a nested geo path reached through an array of documents.
MULTI_DOCS = [
    {"_id": 1, "k": 1, "a": [{"loc": _point(9, 9)}, {"loc": _point(2.2, 3)}]},
    {"_id": 2, "k": 2, "a": [{"loc": _point(2.4, 3)}, {"loc": _point(2.1, 3.1)}]},
    {"_id": 3, "k": 1, "a": [{"loc": _point(5, 5)}]},
]


MULTI_NEAR = {"a.loc": {"$nearSphere": {"$geometry": _point(*ORIGIN)}}}


# Property [Argument handling]: accepted point forms and plain keys.
ANNULUS = {"loc": {"$nearSphere": BARE, "$minDistance": 20000, "$maxDistance": 300000}}


# Property [Cursor behaviour]: limit, skip and batch size keep the nearest-first order.
CURSOR_TESTS: list[CommandTestCase] = [
    _case(
        "cursor_limit_skip_and_batches_limit",
        indexes=SPHERE,
        docs=SCATTER,
        command=_find({"loc": {"$nearSphere": {"$geometry": _point(0, 0)}}}, limit=10),
        expected=[
            {"_id": 955},
            {"_id": 275},
            {"_id": 404},
            {"_id": 954},
            {"_id": 276},
            {"_id": 405},
            {"_id": 826},
            {"_id": 956},
            {"_id": 403},
            {"_id": 274},
        ],
        msg="Should return the ten nearest points, nearest first",
    ),
    _case(
        "cursor_limit_skip_and_batches_skip",
        indexes=SPHERE,
        docs=SCATTER,
        command=_find({"loc": {"$nearSphere": {"$geometry": _point(0, 0)}}}, skip=5, limit=5),
        expected=[{"_id": 405}, {"_id": 826}, {"_id": 956}, {"_id": 403}, {"_id": 274}],
        msg="Should return the sixth to tenth nearest points after skip 5",
    ),
    _case(
        "cursor_limit_skip_and_batches_first_batch",
        indexes=SPHERE,
        docs=SCATTER,
        command=_find({"loc": {"$nearSphere": {"$geometry": _point(0, 0)}}}, batchSize=4),
        expected=[{"_id": 955}, {"_id": 275}, {"_id": 404}, {"_id": 954}],
        msg="Should return the four nearest points in a first batch of four",
    ),
]


COMPOUND_TESTS: list[CommandTestCase] = [
    _case(
        "nearSphere_with_non_geo_array_fields_array",
        indexes=[IndexModel([("loc", "2dsphere"), ("tags", 1)])],
        docs=ARRAY_DOCS,
        command=_find({"tags": "y", "loc": NEAR}),
        expected=[{"_id": 1}, {"_id": 2}],
        msg="Should return the documents whose tags hold y, nearest first",
    ),
    _case(
        "nearSphere_with_non_geo_array_fields_embedded_array",
        indexes=[IndexModel([("deep.vals", 1), ("loc", "2dsphere")])],
        docs=ARRAY_DOCS,
        command=_find({"deep.vals": 9, "loc": NEAR}),
        expected=[{"_id": 2}],
        msg="Should return the document whose embedded array holds 9",
    ),
    _case(
        "nearSphere_count_over_compound_index_with_array_values_equality",
        indexes=[IndexModel([("loc", "2dsphere"), ("tags", 1)])],
        docs=ARRAY_DOCS,
        command=lambda ctx: {"count": ctx.collection, "query": {"tags": "x", "loc": NEAR}},
        expected={"n": 1},
        msg="Should count the one document whose tags hold x",
    ),
    _case(
        "nearSphere_count_over_compound_index_with_array_values_whole_array",
        indexes=[IndexModel([("loc", "2dsphere"), ("tags", 1)])],
        docs=ARRAY_DOCS,
        command=lambda ctx: {"count": ctx.collection, "query": {"tags": ["y"], "loc": NEAR}},
        expected={"n": 1},
        msg="Should count the one document whose tags equal the whole array",
    ),
]


MULTIKEY_TESTS: list[CommandTestCase] = [
    _case(
        "nearSphere_over_array_of_points",
        indexes=[IndexModel([("a.loc", "2dsphere")])],
        docs=MULTI_DOCS,
        command=_find(MULTI_NEAR),
        expected=[{"_id": 2}, {"_id": 1}, {"_id": 3}],
        msg="Should return each document once, ordered by its nearest point",
    ),
    _case(
        "nearSphere_over_array_of_points_limit",
        indexes=[IndexModel([("a.loc", "2dsphere")])],
        docs=MULTI_DOCS,
        command=_find(MULTI_NEAR, limit=2),
        expected=[{"_id": 2}, {"_id": 1}],
        msg="Should return the two documents with the nearest points",
    ),
    _case(
        "nearSphere_over_array_of_points_filter",
        indexes=[IndexModel([("a.loc", "2dsphere")])],
        docs=MULTI_DOCS,
        command=_find({"k": 1, **MULTI_NEAR}),
        expected=[{"_id": 1}, {"_id": 3}],
        msg="Should return the k=1 documents ordered by their nearest point",
    ),
]


# Property [Sparse values]: documents without geometry are skipped.
SPARSE_TESTS: list[CommandTestCase] = [
    _case(
        "skips_documents_without_geometry",
        indexes=SPHERE,
        docs=NO_GEOMETRY + PLACES[:2],
        command=_find({"loc": NEAR}),
        expected=[{"_id": 1}, {"_id": 2}],
        msg="Should return only the two points, nearest first",
    ),
    _case(
        "skips_documents_without_geometry_min_zero",
        indexes=SPHERE,
        docs=NO_GEOMETRY + PLACES[:2],
        command=_find({"loc": {"$nearSphere": {"$geometry": _point(*ORIGIN), "$minDistance": 0}}}),
        expected=[{"_id": 1}, {"_id": 2}],
        msg="Should return only the two points for a zero minimum distance",
    ),
    _case(
        "skips_documents_without_geometry_max_infinity_rejected",
        indexes=SPHERE,
        docs=NO_GEOMETRY + PLACES[:2],
        command=_find(
            {"loc": {"$nearSphere": {"$geometry": _point(*ORIGIN), "$maxDistance": FLOAT_INFINITY}}}
        ),
        error_code=BAD_VALUE_ERROR,
        msg="Should reject an infinite $maxDistance as not non-negative",
    ),
    _case(
        "nearSphere_on_collection_without_geometry_docs",
        indexes=SPHERE,
        docs=NO_GEOMETRY,
        command=_find({"loc": NEAR}),
        expected=[],
        msg="Should return nothing when no document holds a geometry",
    ),
    _case(
        "nearSphere_on_collection_without_geometry_docs_id_range",
        indexes=SPHERE,
        docs=NO_GEOMETRY,
        command=_find({"_id": {"$gte": 12}, "loc": NEAR}),
        expected=[],
        msg="Should return nothing for an _id range when no document holds a geometry",
    ),
    _case(
        "skips_documents_without_geometry_nested_path",
        indexes=[IndexModel([("g.loc", "2dsphere")])],
        docs=[{"_id": d["_id"], "g": d} for d in NO_GEOMETRY + PLACES[:2]],
        command=_find({"g.loc": NEAR}),
        expected=[{"_id": 1}, {"_id": 2}],
        msg="Should return only the two nested points, nearest first",
    ),
    _case(
        "skips_documents_without_geometry_nested_path_max_infinity_rejected",
        indexes=[IndexModel([("g.loc", "2dsphere")])],
        docs=[{"_id": d["_id"], "g": d} for d in NO_GEOMETRY + PLACES[:2]],
        command=_find(
            {
                "g.loc": {
                    "$nearSphere": {"$geometry": _point(*ORIGIN), "$maxDistance": FLOAT_INFINITY}
                }
            }
        ),
        error_code=BAD_VALUE_ERROR,
        msg="Should reject an infinite $maxDistance on a nested path",
    ),
    _case(
        "skips_documents_without_geometry_compound_suffix",
        indexes=[IndexModel([("loc", "2dsphere"), ("k", 1)])],
        docs=NO_GEOMETRY + [{"_id": 21, "loc": _point(2.3, 3)}] + PLACES[:2],
        command=_find({"loc": NEAR}),
        expected=[{"_id": 1}, {"_id": 21}, {"_id": 2}],
        msg="Should return every geometry document, with or without the other key",
    ),
    _case(
        "skips_documents_without_geometry_compound_prefix",
        indexes=[IndexModel([("k", 1), ("loc", "2dsphere")])],
        docs=[{**d, "k": 1} for d in NO_GEOMETRY] + PLACES,
        command=_find({"k": {"$gte": 1}, "loc": NEAR}),
        expected=[{"_id": 1}, {"_id": 2}, {"_id": 3}, {"_id": 4}, {"_id": 5}],
        msg="Should return only the geometry documents for a range on the prefix",
    ),
]


# Property [Restrictions]: other operators on the same field and nested $nearSphere.
REJECT_TESTS: list[CommandTestCase] = [
    _case(
        "geoIntersects_after_nearSphere_same_field_rejected",
        indexes=SPHERE,
        docs=PLACES,
        command=_find({"loc": {**NEAR, "$geoIntersects": {"$geometry": SQUARE}}}),
        error_code=CANNOT_MIX_GEO_WITH_OTHER_OP_ERROR,
        msg="Should reject $geoIntersects after $nearSphere on the same field",
    ),
    _case(
        "other_operator_before_nearSphere_same_field_rejected",
        indexes=SPHERE,
        docs=PLACES,
        command=_find({"loc": {"$eq": _point(2.1, 3), **NEAR}}),
        error_code=BAD_VALUE_ERROR,
        msg="Should reject an equality before $nearSphere on the same field",
    ),
    _case(
        "other_operator_after_nearSphere_same_field_rejected",
        indexes=SPHERE,
        docs=PLACES,
        command=_find({"loc": {**NEAR, "$eq": _point(2.1, 3)}}),
        error_code=CANNOT_MIX_GEO_WITH_OTHER_OP_ERROR,
        msg="Should reject an equality after $nearSphere on the same field",
    ),
    _case(
        "other_operator_after_nearSphere_same_field_rejected_with_distances",
        indexes=SPHERE,
        docs=PLACES,
        command=_find(
            {
                "loc": {
                    "$nearSphere": {"$geometry": _point(*ORIGIN), "$maxDistance": 90000},
                    "$eq": _point(2.1, 3),
                }
            }
        ),
        error_code=CANNOT_MIX_GEO_WITH_OTHER_OP_ERROR,
        msg="Should reject an equality after a bounded $nearSphere on the same field",
    ),
    _case(
        "geoWithin_after_nearSphere_same_field_rejected",
        indexes=SPHERE,
        docs=PLACES,
        command=_find({"loc": {**NEAR, "$geoWithin": {"$geometry": SQUARE}}}),
        error_code=CANNOT_MIX_GEO_WITH_OTHER_OP_ERROR,
        msg="Should reject $geoWithin after $nearSphere on the same field",
    ),
    _case(
        "nearSphere_nested_under_logical_not_rejected",
        indexes=SPHERE,
        docs=PLACES,
        command=_find({"loc": {"$not": NEAR}}),
        error_code=BAD_VALUE_ERROR,
        msg="Should reject $nearSphere under $not",
    ),
    _case(
        "nearSphere_nested_under_logical_and_not_rejected",
        indexes=SPHERE,
        docs=PLACES,
        command=_find({"$and": [{"loc": {"$not": NEAR}}, {"k": 1}]}),
        error_code=BAD_VALUE_ERROR,
        msg="Should reject $nearSphere under $not inside $and",
    ),
    _case(
        "nearSphere_nested_under_logical_or_not_rejected",
        indexes=SPHERE,
        docs=PLACES,
        command=_find({"$or": [{"loc": {"$not": NEAR}}, {"k": 1}]}),
        error_code=BAD_VALUE_ERROR,
        msg="Should reject $nearSphere under $not inside $or",
    ),
    _case(
        "nearSphere_nested_under_logical_nor_not_rejected",
        indexes=SPHERE,
        docs=PLACES,
        command=_find({"$nor": [{"loc": {"$not": NEAR}}, {"k": 1}]}),
        error_code=BAD_VALUE_ERROR,
        msg="Should reject $nearSphere under $not inside $nor",
    ),
    _case(
        "nearSphere_nested_under_logical_nor_or_rejected",
        indexes=SPHERE,
        docs=PLACES,
        command=_find({"$nor": [{"$or": [{"loc": NEAR}, {"k": 1}]}]}),
        error_code=BAD_VALUE_ERROR,
        msg="Should reject $nearSphere under $or inside $nor",
    ),
    _case(
        "nearSphere_nested_under_logical_or_nor_rejected",
        indexes=SPHERE,
        docs=PLACES,
        command=_find({"$or": [{"$nor": [{"loc": NEAR}, {"k": 1}]}]}),
        error_code=BAD_VALUE_ERROR,
        msg="Should reject $nearSphere under $nor inside $or",
    ),
    _case(
        "nearSphere_inside_elemMatch_rejected_field",
        indexes=[IndexModel([("arr.loc", "2dsphere")])],
        docs=[{"_id": 1, "arr": [{"loc": _point(2.1, 3)}]}],
        command=_find({"arr": {"$elemMatch": {"loc": NEAR}}}),
        error_code=BAD_VALUE_ERROR,
        msg="Should reject $nearSphere inside $elemMatch",
    ),
    _case(
        "nearSphere_inside_elemMatch_rejected_value",
        indexes=SPHERE,
        docs=PLACES,
        command=_find({"loc": {"$elemMatch": NEAR}}),
        error_code=BAD_VALUE_ERROR,
        msg="Should reject $nearSphere as a value condition of $elemMatch",
    ),
]


# Property [Argument validation]: malformed near points and misplaced distance operators.
VALIDATION_TESTS: list[CommandTestCase] = [
    _case(
        "geometry_empty_object_rejected",
        indexes=SPHERE,
        docs=PLACES,
        command=_find({"loc": {"$nearSphere": {"$geometry": {}}}}),
        error_code=BAD_VALUE_ERROR,
        msg="Should reject an empty $geometry document",
    ),
    _case(
        "point_with_crs_strict_winding_rejected",
        indexes=SPHERE,
        docs=PLACES,
        command=_find({"loc": {"$nearSphere": {"$geometry": {**BARE, "crs": STRICT_CRS}}}}),
        error_code=BAD_VALUE_ERROR,
        msg="Should reject a near point that carries the strict winding crs",
    ),
    _case(
        "point_with_crs_named_accepted",
        indexes=SPHERE,
        docs=PLACES,
        command=_find({"loc": {"$nearSphere": {"$geometry": {**BARE, "crs": NAMED_CRS}}}}),
        expected=[{"_id": 1}, {"_id": 2}, {"_id": 3}, {"_id": 4}, {"_id": 5}],
        msg="Should accept a near point with the default named crs, nearest first",
    ),
    _case(
        "distance_operator_inside_geometry_before_type_rejected",
        indexes=SPHERE,
        docs=PLACES,
        command=_find({"loc": {"$nearSphere": {"$geometry": {"$minDistance": 10, **BARE}}}}),
        error_code=BAD_VALUE_ERROR,
        msg="Should reject $minDistance as the first key of $geometry",
    ),
    _case(
        "distance_operator_inside_geometry_after_coordinates_ignored",
        indexes=SPHERE,
        docs=PLACES,
        command=_find({"loc": {"$nearSphere": {"$geometry": {**BARE, "$minDistance": 10}}}}),
        expected=[{"_id": 1}, {"_id": 2}, {"_id": 3}, {"_id": 4}, {"_id": 5}],
        msg="Should ignore $minDistance after the coordinates of $geometry, nearest first",
    ),
    _case(
        "geometry_and_bare_point_together_accepted",
        indexes=SPHERE,
        docs=PLACES,
        command=_find({"loc": {"$nearSphere": {"$geometry": _point(*ORIGIN), **BARE}}}),
        expected=[{"_id": 1}, {"_id": 2}, {"_id": 3}, {"_id": 4}, {"_id": 5}],
        msg="Should accept $geometry followed by bare type and coordinates, nearest first",
    ),
    _case(
        "distance_operator_inside_bare_point_before_type_rejected",
        indexes=SPHERE,
        docs=PLACES,
        command=_find({"loc": {"$nearSphere": {"$maxDistance": 10, **BARE}}}),
        error_code=BAD_VALUE_ERROR,
        msg="Should reject $maxDistance as the first key of a bare point",
    ),
    _case(
        "distance_operator_inside_bare_point_after_coordinates_ignored",
        indexes=SPHERE,
        docs=PLACES,
        command=_find({"loc": {"$nearSphere": {**BARE, "$maxDistance": 10}}}),
        expected=[{"_id": 1}, {"_id": 2}, {"_id": 3}, {"_id": 4}, {"_id": 5}],
        msg="Should ignore $maxDistance after the coordinates of a bare point, nearest first",
    ),
    _case(
        "geometry_form_with_sibling_distances_rejected",
        indexes=SPHERE,
        docs=PLACES,
        command=_find({"loc": {**NEAR, "$minDistance": 10, "$maxDistance": 50000}}),
        error_code=BAD_VALUE_ERROR,
        msg="Should reject sibling distance operators next to the $geometry form",
    ),
    _case(
        "distance_operator_outside_near_rejected_before",
        indexes=SPHERE,
        docs=PLACES,
        command=_find({"loc": {"$minDistance": 10, **NEAR}}),
        error_code=BAD_VALUE_ERROR,
        msg="Should reject $minDistance placed before $nearSphere",
    ),
    _case(
        "distance_operator_outside_near_rejected_other_field",
        indexes=SPHERE,
        docs=PLACES,
        command=_find({"k": {"$minDistance": 10}, "loc": NEAR}),
        error_code=BAD_VALUE_ERROR,
        msg="Should reject $minDistance on a field without $nearSphere",
    ),
]


FORM_TESTS: list[CommandTestCase] = [
    _case(
        "plain_distance_key_inside_geometry",
        indexes=SPHERE,
        docs=PLACES,
        command=_find({"loc": {"$nearSphere": {"$geometry": {**BARE, "minDistance": 10}}}}),
        expected=[{"_id": 1}, {"_id": 2}, {"_id": 3}, {"_id": 4}, {"_id": 5}],
        msg="Should ignore a minDistance key without $ inside $geometry",
    ),
    _case(
        "bare_geojson_point_without_geometry_wrapper",
        indexes=SPHERE,
        docs=PLACES,
        command=_find({"loc": {"$nearSphere": BARE}}),
        expected=[{"_id": 1}, {"_id": 2}, {"_id": 3}, {"_id": 4}, {"_id": 5}],
        msg="Should return every point nearest first for a bare GeoJSON point",
    ),
    _case(
        "bare_geojson_point_without_geometry_wrapper_key_order",
        indexes=SPHERE,
        docs=PLACES,
        command=_find({"loc": {"$nearSphere": {"coordinates": ORIGIN, "type": "Point"}}}),
        expected=[{"_id": 1}, {"_id": 2}, {"_id": 3}, {"_id": 4}, {"_id": 5}],
        msg="Should accept the bare point with coordinates before type",
    ),
    _case(
        "plain_distance_key_inside_bare_point",
        indexes=SPHERE,
        docs=PLACES,
        command=_find({"loc": {"$nearSphere": {**BARE, "maxDistance": 10}}}),
        expected=[{"_id": 1}, {"_id": 2}, {"_id": 3}, {"_id": 4}, {"_id": 5}],
        msg="Should ignore a maxDistance key without $ inside a bare point",
    ),
    _case(
        "bare_point_with_sibling_distances",
        indexes=SPHERE,
        docs=PLACES,
        command=_find(ANNULUS),
        expected=[{"_id": 2}, {"_id": 3}, {"_id": 4}],
        msg="Should return the points inside the annulus, nearest first",
    ),
    _case(
        "bare_point_min_greater_than_max_empty",
        indexes=SPHERE,
        docs=PLACES,
        command=_find(
            {"loc": {"$nearSphere": BARE, "$minDistance": 300000, "$maxDistance": 20000}}
        ),
        expected=[],
        msg="Should return nothing when the minimum is above the maximum",
    ),
    _case(
        "annulus_with_sort_skip_limit_sort_skip",
        indexes=SPHERE,
        docs=PLACES,
        command=_find(ANNULUS, sort={"name": -1}, skip=1),
        expected=[{"_id": 3}, {"_id": 2}],
        msg="Should sort the annulus points by name descending and skip the first",
    ),
    _case(
        "annulus_with_sort_skip_limit_sort_limit",
        indexes=SPHERE,
        docs=PLACES,
        command=_find(ANNULUS, sort={"name": -1}, limit=2),
        expected=[{"_id": 4}, {"_id": 3}],
        msg="Should return the first two annulus points by name descending",
    ),
]


# Property [Query combination]: $nearSphere with other predicates.
COMBINATION_TESTS: list[CommandTestCase] = [
    _case(
        "nearSphere_with_in_on_other_field_and_distances",
        indexes=SPHERE,
        docs=PLACES,
        command=_find({"name": {"$in": ["p", "r", "t"]}, "loc": NEAR}),
        expected=[{"_id": 1}, {"_id": 3}, {"_id": 5}],
        msg="Should return the named points nearest first",
    ),
    _case(
        "nearSphere_with_in_on_other_field_and_distances_bounded",
        indexes=SPHERE,
        docs=PLACES,
        command=_find(
            {
                "name": {"$in": ["p", "r", "t"]},
                "loc": {
                    "$nearSphere": {
                        "$geometry": _point(*ORIGIN),
                        "$minDistance": 20000,
                        "$maxDistance": 500000,
                    }
                },
            }
        ),
        expected=[{"_id": 3}],
        msg="Should return the named points between the two distances",
    ),
    _case(
        "nearSphere_and_geoWithin_same_field_in_and_geometry",
        indexes=SPHERE,
        docs=PLACES,
        command=_find({"$and": [{"loc": NEAR}, {"loc": {"$geoWithin": {"$geometry": SQUARE}}}]}),
        expected=[{"_id": 1}, {"_id": 2}],
        msg="Should return the points inside the square nearest first",
    ),
    _case(
        "nearSphere_and_geoWithin_same_field_in_and_bare_point",
        indexes=SPHERE,
        docs=PLACES,
        command=_find(
            {
                "$and": [
                    {"loc": {"$nearSphere": BARE}},
                    {"loc": {"$geoWithin": {"$geometry": SQUARE}}},
                ]
            }
        ),
        expected=[{"_id": 1}, {"_id": 2}],
        msg="Should return the same points for the bare point form",
    ),
    _case(
        "nearSphere_and_geoWithin_same_field_in_and_legacy_pair",
        indexes=SPHERE,
        docs=PLACES,
        command=_find(
            {
                "$and": [
                    {"loc": {"$nearSphere": ORIGIN}},
                    {"loc": {"$geoWithin": {"$geometry": SQUARE}}},
                ]
            }
        ),
        expected=[{"_id": 1}, {"_id": 2}],
        msg="Should return the same points for the legacy pair form",
    ),
    _case(
        "nearSphere_inside_nested_and",
        indexes=SPHERE,
        docs=PLACES,
        command=_find({"$and": [{"$and": [{"loc": NEAR}, {"k": 1}]}]}),
        expected=[{"_id": 1}, {"_id": 3}, {"_id": 5}],
        msg="Should return the k=1 points nearest first through nested $and",
    ),
]


ALL_TESTS = (
    CURSOR_TESTS
    + COMPOUND_TESTS
    + MULTIKEY_TESTS
    + SPARSE_TESTS
    + REJECT_TESTS
    + VALIDATION_TESTS
    + FORM_TESTS
    + COMBINATION_TESTS
)


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_nearSphere_query_forms(database_client, collection, test):
    """Test $nearSphere query forms, restrictions and sparse values."""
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
