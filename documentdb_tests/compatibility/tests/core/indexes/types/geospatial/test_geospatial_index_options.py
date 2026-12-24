"""Tests for 2dsphere index options and index builds.

Covers compound 2dsphere indexes with descending keys, the index level and version
options, partial 2dsphere indexes, partial indexes whose filter is $geoWithin, index
builds over existing non-point and legacy data, failed builds, and the createIndexes
reply for new and existing 2dsphere indexes.
"""

import pytest
from pymongo import IndexModel

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import (
    CANNOT_CREATE_INDEX_ERROR,
    CANT_EXTRACT_GEO_KEYS_ERROR,
    GEO_COARSEST_ABOVE_FINEST_ERROR,
    GEO_COARSEST_LEVEL_RANGE_ERROR,
    GEO_FINEST_LEVEL_RANGE_ERROR,
    TYPE_MISMATCH_ERROR,
)
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

pytestmark = pytest.mark.index


def _point(x, y):
    return {"type": "Point", "coordinates": [x, y]}


def _square(lo, hi):
    return {
        "type": "Polygon",
        "coordinates": [[[lo, lo], [hi, lo], [hi, hi], [lo, hi], [lo, lo]]],
    }


def _create(key, **options):
    return lambda ctx: {
        "createIndexes": ctx.collection,
        "indexes": [{"key": key, "name": "geo_idx", **options}],
    }


def _create_index(key, **options):
    return lambda coll: coll.create_index(key, name="geo_idx", **options)


def _find(flt):
    return lambda ctx: {
        "find": ctx.collection,
        "filter": flt,
        "projection": {"_id": 1},
        "sort": {"_id": 1},
    }


def _hinted_find(flt, hint):
    return lambda ctx: {
        "find": ctx.collection,
        "filter": flt,
        "hint": hint,
        "projection": {"_id": 1},
        "sort": {"_id": 1},
    }


def _near_find(flt):
    return lambda ctx: {"find": ctx.collection, "filter": flt, "projection": {"_id": 1}}


def _insert(*docs):
    return lambda ctx: {"insert": ctx.collection, "documents": list(docs)}


def _within(lo, hi):
    return {"loc": {"$geoWithin": {"$geometry": _square(lo, hi)}}}


NEAR_ORIGIN = {"$nearSphere": {"$geometry": _point(0, 0)}}
RANKED = [
    {"_id": 1, "k": 3, "loc": _point(0.5, 0)},
    {"_id": 2, "k": 3, "loc": _point(1.5, 0)},
    {"_id": 3, "k": 8, "loc": _point(1, 0)},
    {"_id": 4, "k": 3, "loc": _point(2.5, 0)},
]


def _unset_loc(doc_id):
    return lambda coll: coll.update_one({"_id": doc_id}, {"$unset": {"loc": ""}})


# Property [Compound index]: descending keys next to the 2dsphere key.
DESCENDING_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        id="descending_compound_2dsphere_index_prefix",
        indexes=[IndexModel([("k", -1), ("loc", "2dsphere")])],
        docs=RANKED,
        command=_near_find({"k": 3, "loc": NEAR_ORIGIN}),
        expected=[{"_id": 1}, {"_id": 2}, {"_id": 4}],
        msg="Should return the k=3 documents nearest first through a descending prefix key",
    ),
    CommandTestCase(
        id="descending_compound_2dsphere_index_suffix",
        indexes=[IndexModel([("loc", "2dsphere"), ("k", -1)])],
        docs=RANKED,
        command=_near_find({"k": 8, "loc": NEAR_ORIGIN}),
        expected=[{"_id": 3}],
        msg="Should return the k=8 document through a descending suffix key",
    ),
    CommandTestCase(
        id="descending_compound_2dsphere_index_geo_field_removed",
        indexes=[IndexModel([("k", -1), ("loc", "2dsphere")])],
        docs=RANKED,
        setup=_unset_loc(2),
        command=_near_find({"k": 3, "loc": NEAR_ORIGIN}),
        expected=[{"_id": 1}, {"_id": 4}],
        msg="Should not return the document whose geo field was removed",
    ),
]

# Property [Index options]: the level and version options of a 2dsphere index.
OPTION_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        id="index_level_and_version_options_finest_level_valid",
        docs=[{"_id": 1}],
        command=_create({"loc": "2dsphere"}, finestIndexedLevel=24),
        expected={
            "numIndexesBefore": 1,
            "numIndexesAfter": 2,
            "createdCollectionAutomatically": False,
        },
        msg="Should build a 2dsphere index with finestIndexedLevel 24",
    ),
    CommandTestCase(
        id="index_level_and_version_options_finest_level_out_of_range",
        docs=[{"_id": 1}],
        command=_create({"loc": "2dsphere"}, finestIndexedLevel=31),
        error_code=GEO_FINEST_LEVEL_RANGE_ERROR,
        msg="Should reject finestIndexedLevel 31",
    ),
    CommandTestCase(
        id="index_level_and_version_options_coarsest_level_valid",
        docs=[{"_id": 1}],
        command=_create({"loc": "2dsphere"}, coarsestIndexedLevel=2),
        expected={
            "numIndexesBefore": 1,
            "numIndexesAfter": 2,
            "createdCollectionAutomatically": False,
        },
        msg="Should build a 2dsphere index with coarsestIndexedLevel 2",
    ),
    CommandTestCase(
        id="index_level_and_version_options_coarsest_level_negative",
        docs=[{"_id": 1}],
        command=_create({"loc": "2dsphere"}, coarsestIndexedLevel=-1),
        error_code=GEO_COARSEST_LEVEL_RANGE_ERROR,
        msg="Should reject a negative coarsestIndexedLevel",
    ),
    CommandTestCase(
        id="index_level_and_version_options_coarsest_level_string",
        docs=[{"_id": 1}],
        command=_create({"loc": "2dsphere"}, coarsestIndexedLevel="three"),
        error_code=TYPE_MISMATCH_ERROR,
        msg="Should reject a string coarsestIndexedLevel",
    ),
    CommandTestCase(
        id="index_level_and_version_options_coarsest_above_finest",
        docs=[{"_id": 1}],
        command=_create({"loc": "2dsphere"}, coarsestIndexedLevel=20, finestIndexedLevel=10),
        error_code=GEO_COARSEST_ABOVE_FINEST_ERROR,
        msg="Should reject a coarsest level above the finest level",
    ),
    CommandTestCase(
        id="index_level_and_version_options_version_2",
        docs=[{"_id": 1}],
        command=_create({"loc": "2dsphere"}, **{"2dsphereIndexVersion": 2}),
        expected={
            "numIndexesBefore": 1,
            "numIndexesAfter": 2,
            "createdCollectionAutomatically": False,
        },
        msg="Should build a version 2 2dsphere index",
    ),
    CommandTestCase(
        id="index_level_and_version_options_version_3",
        docs=[{"_id": 1}],
        command=_create({"loc": "2dsphere"}, **{"2dsphereIndexVersion": 3}),
        expected={
            "numIndexesBefore": 1,
            "numIndexesAfter": 2,
            "createdCollectionAutomatically": False,
        },
        msg="Should build a version 3 2dsphere index",
    ),
    CommandTestCase(
        id="index_level_and_version_options_version_unknown",
        docs=[{"_id": 1}],
        command=_create({"loc": "2dsphere"}, **{"2dsphereIndexVersion": 9}),
        error_code=CANNOT_CREATE_INDEX_ERROR,
        msg="Should reject an unknown 2dsphere index version",
    ),
    CommandTestCase(
        id="index_level_and_version_options_custom_levels_query",
        docs=[{"_id": 1, "loc": _point(3.25, 4.75)}, {"_id": 2, "loc": _point(30, 40)}],
        setup=_create_index([("loc", "2dsphere")], finestIndexedLevel=20, coarsestIndexedLevel=5),
        command=_find(_within(0, 10)),
        expected=[{"_id": 1}],
        msg="Should return the point inside the square through an index with custom levels",
    ),
]

# Property [Partial index]: a 2dsphere index with a partialFilterExpression.
PARTIAL = [IndexModel([("loc", "2dsphere")], partialFilterExpression={"a": {"$gt": 0}})]
GEO_FILTER_SQUARE = _square(-3, 3)
GEO_PARTIAL = [
    IndexModel(
        [("k", 1)],
        partialFilterExpression={"loc": {"$geoWithin": {"$geometry": GEO_FILTER_SQUARE}}},
    )
]
GEO_PARTIAL_DOCS = [
    {"_id": 1, "k": 1, "loc": _point(1, 1)},
    {"_id": 2, "k": 1, "loc": _point(5, 5)},
    {"_id": 3, "k": 2, "loc": _point(-2, 2)},
]
GEO_PARTIAL_QUERY = {"k": 1, "loc": {"$geoWithin": {"$geometry": GEO_FILTER_SQUARE}}}

REGION = _square(0, 20)
REGION_DOCS = [
    {"_id": 1, "k": 1, "loc": _point(5, 5)},
    {"_id": 2, "k": 1, "loc": _point(15, 15)},
    {"_id": 3, "k": 1, "loc": _point(40, 40)},
    {"_id": 4, "k": 2, "loc": _point(6, 6)},
]

PARTIAL_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        id="partial_2dsphere_index_invalid_geometry_outside_filter",
        indexes=PARTIAL,
        command=_insert({"_id": 1, "a": -1, "loc": "not a geometry"}),
        expected={"n": 1},
        msg="Should accept an invalid geometry in a document the filter excludes",
    ),
    CommandTestCase(
        id="partial_2dsphere_index_invalid_geometry_inside_filter",
        indexes=PARTIAL,
        command=_insert({"_id": 1, "a": 1, "loc": "not a geometry"}),
        expected={"n": 0, "writeErrors": [{"code": CANT_EXTRACT_GEO_KEYS_ERROR}]},
        msg="Should reject an invalid geometry in a document the filter includes",
    ),
    CommandTestCase(
        id="partial_2dsphere_index_update_into_filter",
        indexes=PARTIAL,
        docs=[{"_id": 1, "a": -1, "loc": "not a geometry"}],
        command=lambda ctx: {
            "update": ctx.collection,
            "updates": [{"q": {"_id": 1}, "u": {"$set": {"a": 5}}}],
        },
        expected={"n": 0, "nModified": 0, "writeErrors": [{"code": CANT_EXTRACT_GEO_KEYS_ERROR}]},
        msg="Should reject an update that moves an invalid geometry into the filter",
    ),
    CommandTestCase(
        id="partial_2dsphere_index_query_filtered_docs",
        indexes=PARTIAL,
        docs=[
            {"_id": 1, "a": 2, "loc": _point(1, 2)},
            {"_id": 2, "a": -2, "loc": _point(1, 2)},
        ],
        command=_find({"a": {"$gt": 0}, **_within(0, 5)}),
        expected=[{"_id": 1}],
        msg="Should return only the document the filter includes",
    ),
    CommandTestCase(
        id="partial_index_with_geoWithin_filter_create",
        docs=GEO_PARTIAL_DOCS,
        command=lambda ctx: {
            "createIndexes": ctx.collection,
            "indexes": [
                {
                    "key": {"k": 1},
                    "name": "k_in_square",
                    "partialFilterExpression": {
                        "loc": {"$geoWithin": {"$geometry": GEO_FILTER_SQUARE}}
                    },
                }
            ],
        },
        expected={
            "numIndexesBefore": 1,
            "numIndexesAfter": 2,
            "createdCollectionAutomatically": False,
        },
        msg="Should build an index whose partial filter is $geoWithin a polygon",
    ),
    CommandTestCase(
        id="partial_index_with_geoWithin_filter_query",
        indexes=GEO_PARTIAL,
        docs=GEO_PARTIAL_DOCS,
        command=_find(GEO_PARTIAL_QUERY),
        expected=[{"_id": 1}],
        msg="Should return only the k=1 document inside the polygon",
    ),
    CommandTestCase(
        id="partial_index_with_geoWithin_filter_after_update_moves_out",
        indexes=GEO_PARTIAL,
        docs=GEO_PARTIAL_DOCS,
        setup=lambda coll: coll.update_one({"_id": 1}, {"$set": {"loc": _point(8, 8)}}),
        command=_find(GEO_PARTIAL_QUERY),
        expected=[],
        msg="Should return nothing after the only matching document moves out of the polygon",
    ),
    CommandTestCase(
        id="partial_index_with_geoWithin_filter_after_update_moves_in",
        indexes=GEO_PARTIAL,
        docs=GEO_PARTIAL_DOCS,
        setup=lambda coll: coll.update_one({"_id": 2}, {"$set": {"loc": _point(0.5, -0.5)}}),
        command=_find(GEO_PARTIAL_QUERY),
        expected=[{"_id": 1}, {"_id": 2}],
        msg="Should return both k=1 documents after one moves into the polygon",
    ),
    CommandTestCase(
        id="partial_geoWithin_scalar_index_hinted_region_docs",
        indexes=[
            IndexModel(
                [("k", 1)],
                name="k_in_region",
                partialFilterExpression={"loc": {"$geoWithin": {"$geometry": REGION}}},
            )
        ],
        docs=REGION_DOCS,
        command=_hinted_find({"k": 1}, "k_in_region"),
        expected=[{"_id": 1}, {"_id": 2}],
        msg="Should return only the k=1 documents inside the region from the hinted partial index",
    ),
    CommandTestCase(
        id="partial_geoWithin_2dsphere_index_hinted_region_docs",
        indexes=[
            IndexModel(
                [("loc", "2dsphere")],
                name="loc_in_region",
                partialFilterExpression={"loc": {"$geoWithin": {"$geometry": REGION}}},
            )
        ],
        docs=REGION_DOCS,
        command=_hinted_find(
            {"loc": {"$geoWithin": {"$geometry": _square(-50, 50)}}}, "loc_in_region"
        ),
        expected=[{"_id": 1}, {"_id": 2}, {"_id": 4}],
        msg="Should leave out the document outside the filter region from the hinted index",
    ),
    CommandTestCase(
        id="partial_centerSphere_filter_hinted_geometry_query",
        indexes=[
            IndexModel(
                [("loc", "2dsphere")],
                name="loc_near_city",
                partialFilterExpression={
                    "loc": {"$geoWithin": {"$centerSphere": [[2.35, 48.85], 5 / 3963.2]}}
                },
            )
        ],
        docs=[
            {"_id": 1, "loc": [2.36, 48.86]},
            {"_id": 2, "loc": [2.9, 49.4]},
            {"_id": 3, "loc": [2.34, 48.84]},
        ],
        command=_hinted_find(
            {
                "loc": {
                    "$geoWithin": {
                        "$geometry": {
                            "type": "Polygon",
                            "coordinates": [[[2, 48], [2, 50], [3, 50], [3, 48], [2, 48]]],
                        }
                    }
                }
            },
            "loc_near_city",
        ),
        expected=[{"_id": 1}, {"_id": 3}],
        msg="Should leave out the point outside the circle filter from a hinted index",
    ),
]

# Property [Index build on existing data]: building a 2dsphere index over stored values.
EXISTING_DATA = [
    {"_id": 1, "k": 1, "loc": _square(10, 12)},
    {
        "_id": 2,
        "k": 2,
        "loc": {
            **_square(13, 14),
            "crs": {"type": "name", "properties": {"name": "EPSG:4326"}},
        },
    },
    {"_id": 3, "k": 3, "loc": [11, 11]},
    {"_id": 4, "k": [4, 5], "loc": _point(11.5, 10.5)},
]
BAD_DATA = [
    {"_id": 1, "loc": _point(1, 1), "alt": _point(2, 2)},
    {"_id": 2, "loc": "not a geometry", "alt": _point(3, 3)},
]

BUILD_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        id="create_index_over_existing_non_point_or_legacy_data",
        docs=EXISTING_DATA,
        command=lambda ctx: {
            "createIndexes": ctx.collection,
            "indexes": [{"key": {"loc": "2dsphere", "k": 1}, "name": "geo_k"}],
        },
        expected={
            "numIndexesBefore": 1,
            "numIndexesAfter": 2,
            "createdCollectionAutomatically": False,
        },
        msg="Should build a compound 2dsphere index over polygons, legacy pairs and arrays",
    ),
    CommandTestCase(
        id="create_index_over_existing_non_point_or_legacy_data_query",
        docs=EXISTING_DATA,
        setup=_create_index([("loc", "2dsphere"), ("k", 1)]),
        command=_find({"loc": {"$geoIntersects": {"$geometry": _square(9, 15)}}}),
        expected=[{"_id": 1}, {"_id": 2}, {"_id": 3}, {"_id": 4}],
        msg="Should return every stored shape through the new index",
    ),
    CommandTestCase(
        id="failed_geo_index_build_leaves_no_index",
        docs=BAD_DATA,
        command=_create({"loc": "2dsphere"}),
        error_code=CANT_EXTRACT_GEO_KEYS_ERROR,
        msg="Should fail to build a 2dsphere index over an invalid geometry",
    ),
    CommandTestCase(
        id="failed_geo_index_build_leaves_no_index_valid_build",
        docs=BAD_DATA,
        command=_create({"alt": "2dsphere"}),
        expected={
            "numIndexesBefore": 1,
            "numIndexesAfter": 2,
            "createdCollectionAutomatically": False,
        },
        msg="Should build a 2dsphere index on the field whose values are all valid",
    ),
    CommandTestCase(
        id="failed_geo_index_build_leaves_no_index_list",
        docs=BAD_DATA,
        setup=lambda coll: execute_command(
            coll,
            {"createIndexes": coll.name, "indexes": [{"key": {"loc": "2dsphere"}, "name": "bad"}]},
        ),
        command=lambda ctx: {"listIndexes": ctx.collection},
        expected=[{"v": 2, "key": {"_id": 1}, "name": "_id_"}],
        msg="Should list only the _id index after the failed build",
    ),
]

# Property [createIndexes reply]: the reply for new and existing 2dsphere indexes.
REPLY_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        id="create_2dsphere_index_reply_fields_single",
        docs=[{"_id": 1}],
        command=_create({"loc": "2dsphere"}),
        expected={
            "numIndexesBefore": 1,
            "numIndexesAfter": 2,
            "createdCollectionAutomatically": False,
        },
        msg="Should report one index before, two after, and an existing collection",
    ),
    CommandTestCase(
        id="create_2dsphere_index_reply_fields_compound_geo_first",
        docs=[{"_id": 1}],
        command=_create({"loc": "2dsphere", "k": 1}),
        expected={
            "numIndexesBefore": 1,
            "numIndexesAfter": 2,
            "createdCollectionAutomatically": False,
        },
        msg="Should report the counts for a compound index with the geo key first",
    ),
    CommandTestCase(
        id="create_2dsphere_index_reply_fields_compound_geo_second",
        docs=[{"_id": 1}],
        command=_create({"k": 1, "loc": "2dsphere"}),
        expected={
            "numIndexesBefore": 1,
            "numIndexesAfter": 2,
            "createdCollectionAutomatically": False,
        },
        msg="Should report the counts for a compound index with the geo key second",
    ),
    CommandTestCase(
        id="create_2dsphere_index_reply_fields_next_to_plain_index",
        docs=[{"_id": 1}],
        setup=_create_index([("loc", "2dsphere")]),
        command=lambda ctx: {
            "createIndexes": ctx.collection,
            "indexes": [{"key": {"k": 1}, "name": "k_plain"}],
        },
        expected={
            "numIndexesBefore": 2,
            "numIndexesAfter": 3,
            "createdCollectionAutomatically": False,
        },
        msg="Should report two indexes before and three after adding a plain index",
    ),
    CommandTestCase(
        id="create_existing_2dsphere_index_reply_single",
        docs=[{"_id": 1}],
        setup=_create_index([("loc", "2dsphere")]),
        command=_create({"loc": "2dsphere"}),
        expected={"numIndexesBefore": 2, "numIndexesAfter": 2, "note": "all indexes already exist"},
        msg="Should report equal counts and that all indexes already exist",
    ),
    CommandTestCase(
        id="create_existing_2dsphere_index_reply_compound",
        docs=[{"_id": 1}],
        setup=_create_index([("k", 1), ("loc", "2dsphere")]),
        command=_create({"k": 1, "loc": "2dsphere"}),
        expected={"numIndexesBefore": 2, "numIndexesAfter": 2, "note": "all indexes already exist"},
        msg="Should report equal counts for an existing compound 2dsphere index",
    ),
]

ALL_TESTS = DESCENDING_TESTS + OPTION_TESTS + PARTIAL_TESTS + BUILD_TESTS + REPLY_TESTS


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_geospatial_index_options(database_client, collection, test):
    """Test 2dsphere index options and builds."""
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
