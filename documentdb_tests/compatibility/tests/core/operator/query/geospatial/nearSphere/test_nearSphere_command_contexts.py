"""Tests for geo filters in commands other than find.

Covers distinct over geometry values and with a $nearSphere query, count with
$nearSphere (alone and next to Decimal128 range predicates), updates, replacements,
deletes and findAndModify whose filter is $nearSphere, and find over a collection
whose documents hold no geometry.
"""

import pytest
from bson import Decimal128
from pymongo import IndexModel

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import NO_QUERY_EXECUTION_PLANS_ERROR
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

SPHERE = [IndexModel([("loc", "2dsphere")])]


def _case(case_id, **fields):
    return CommandTestCase(id=case_id, **fields)


def _point(x, y):
    return {"type": "Point", "coordinates": [x, y]}


def _square(lo, hi):
    return {
        "type": "Polygon",
        "coordinates": [[[lo, lo], [hi, lo], [hi, hi], [lo, hi], [lo, lo]]],
    }


NEAR_SPHERE = {"loc": {"$nearSphere": {"$geometry": _point(0, 0)}}}


NEAR_SPHERE_BOUNDED = {"loc": {"$nearSphere": {"$geometry": _point(0, 0), "$maxDistance": 300000}}}


PLACES = [
    {"_id": 1, "tag": "a", "n": 1, "loc": _point(0.5, 0.5)},
    {"_id": 2, "tag": "b", "n": 2, "loc": _point(2, 2)},
    {"_id": 3, "tag": "a", "n": 3, "loc": _point(-0.25, 0.75)},
    {"_id": 4, "tag": "c", "n": 4, "loc": _point(20, 20)},
]


SPOTS = [{"_id": 1, "spot": _point(0.5, 0.5)}, {"_id": 2, "spot": _point(2, 2)}]


NO_GEOMETRY = [{"_id": 1, "tag": "a"}, {"_id": 2, "tag": "b", "loc": None}, {"_id": 3, "loc": {}}]


def _distinct(key, query=None):
    return lambda ctx: {"distinct": ctx.collection, "key": key, "query": query or {}}


def _count(query):
    return lambda ctx: {"count": ctx.collection, "query": query}


def _update(q, u, multi=False, upsert=False):
    return lambda ctx: {
        "update": ctx.collection,
        "updates": [{"q": q, "u": u, "multi": multi, "upsert": upsert}],
    }


def _delete(q, limit):
    return lambda ctx: {"delete": ctx.collection, "deletes": [{"q": q, "limit": limit}]}


def _fam(query, **spec):
    return lambda ctx: {"findAndModify": ctx.collection, "query": query, **spec}


def _find(flt):
    return lambda ctx: {"find": ctx.collection, "filter": flt, "projection": {"_id": 1}}


# Property [Command contexts]: count with $nearSphere.
DECIMAL_PLACES = [
    {"_id": 1, "w": Decimal128("1.5"), "loc": _point(Decimal128("0.5"), Decimal128("0.5"))},
    {"_id": 2, "w": Decimal128("7.5"), "loc": _point(0.75, 0.25)},
    {"_id": 3, "w": Decimal128("3.5"), "loc": _point(Decimal128("30"), Decimal128("30"))},
]


DECIMAL_NEAR = {
    "loc": {
        "$nearSphere": {
            "$geometry": _point(Decimal128("0"), Decimal128("0")),
            "$maxDistance": 500000,
        }
    }
}


# Property [Command contexts]: a multi update over a polygon in several index cells.
LARGE_POLYGON = [
    {"_id": 1, "c": 0, "loc": _square(-15, 15)},
    {"_id": 2, "c": 0, "loc": _point(40, 40)},
]


# Property [Command contexts]: distinct over geometry values and with a near query.
DISTINCT_TESTS: list[CommandTestCase] = [
    _case(
        "distinct_over_geometry_values_and_near_query_geometry_no_index",
        docs=PLACES[:2],
        command=_distinct("loc"),
        ignore_order_in=["values"],
        expected={
            "values": [
                {"type": "Point", "coordinates": [0.5, 0.5]},
                {"type": "Point", "coordinates": [2, 2]},
            ]
        },
        msg="Should return each stored point as a distinct value",
    ),
    _case(
        "distinct_over_geometry_values_and_near_query_coordinates_2dsphere",
        indexes=[IndexModel([("spot", "2dsphere")])],
        docs=SPOTS,
        command=_distinct("spot.coordinates"),
        ignore_order_in=["values"],
        expected={"values": [0.5, 2]},
        msg="Should return the coordinate values of the stored points",
    ),
    _case(
        "distinct_over_geometry_values_and_near_query_coordinates_2d",
        indexes=[IndexModel([("spot.coordinates", "2d")])],
        docs=SPOTS,
        command=_distinct("spot.coordinates"),
        ignore_order_in=["values"],
        expected={"values": [0.5, 2]},
        msg="Should return the coordinate values through a 2d index",
    ),
    _case(
        "distinct_over_geometry_values_and_near_query_extra_index",
        indexes=SPHERE + [IndexModel([("tag", 1)])],
        docs=PLACES,
        command=_distinct("tag", {"tag": "a", **NEAR_SPHERE_BOUNDED}),
        ignore_order_in=["values"],
        expected={"values": ["a"]},
        msg="Should return the single tag through an extra index on the distinct key",
    ),
    _case(
        "count_and_distinct_with_nearSphere_distinct_unbounded",
        indexes=SPHERE,
        docs=PLACES,
        command=_distinct("n", NEAR_SPHERE),
        ignore_order_in=["values"],
        expected={"values": [1, 2, 3, 4]},
        msg="Should return every value for an unbounded $nearSphere",
    ),
]


COUNT_TESTS: list[CommandTestCase] = [
    _case(
        "count_with_nearSphere_and_decimal128_predicates_no_index",
        docs=DECIMAL_PLACES,
        command=_count({**DECIMAL_NEAR, "w": {"$gte": Decimal128("1")}}),
        error_code=NO_QUERY_EXECUTION_PLANS_ERROR,
        msg="Should reject a count with $nearSphere without a geo index",
    ),
    _case(
        "count_with_nearSphere_and_decimal128_predicates_compound_index",
        indexes=[IndexModel([("loc", "2dsphere"), ("w", 1)])],
        docs=DECIMAL_PLACES,
        command=_count({**DECIMAL_NEAR, "w": {"$gte": Decimal128("1"), "$lt": Decimal128("5")}}),
        expected={"n": 1},
        msg="Should count the Decimal128 points within the bound and the weight range",
    ),
    _case(
        "count_with_nearSphere_and_decimal128_predicates_find",
        indexes=[IndexModel([("loc", "2dsphere"), ("w", 1)])],
        docs=DECIMAL_PLACES,
        command=_find({**DECIMAL_NEAR, "w": {"$gte": Decimal128("1")}}),
        expected=[{"_id": 1}, {"_id": 2}],
        msg="Should return the Decimal128 points within the bound, nearest first",
    ),
    _case(
        "count_and_distinct_with_nearSphere_count_unbounded",
        indexes=SPHERE,
        docs=PLACES,
        command=_count(NEAR_SPHERE),
        expected={"n": 4},
        msg="Should count every document for an unbounded $nearSphere",
    ),
    _case(
        "count_and_distinct_with_nearSphere_count_bounded_and_filtered",
        indexes=SPHERE,
        docs=PLACES,
        command=_count({**NEAR_SPHERE_BOUNDED, "tag": "a"}),
        expected={"n": 2},
        msg="Should count the tag a documents within the bound",
    ),
    _case(
        "count_and_distinct_with_nearSphere_count_min_distance",
        indexes=SPHERE,
        docs=PLACES,
        command=_count(
            {"loc": {"$nearSphere": {"$geometry": _point(0, 0), "$minDistance": 200000}}}
        ),
        expected={"n": 2},
        msg="Should count the documents beyond the minimum distance",
    ),
]


MULTI_UPDATE_TESTS: list[CommandTestCase] = [
    _case(
        "multi_update_with_geo_filter_touches_each_doc_once_nearSphere",
        indexes=SPHERE,
        docs=LARGE_POLYGON,
        command=_update(NEAR_SPHERE, {"$inc": {"c": 1}}, True),
        expected={"n": 2, "nModified": 2},
        msg="Should update each document once for a multi update with $nearSphere",
    ),
]


# Property [Command contexts]: writes and finds whose $nearSphere filter matches no
# document with geometry.
NO_GEOMETRY_TESTS: list[CommandTestCase] = [
    _case(
        "write_filters_with_nearSphere_match_no_geometry_update_one",
        indexes=SPHERE,
        docs=NO_GEOMETRY,
        command=_update(NEAR_SPHERE, {"$set": {"x": 1}}),
        expected={"n": 0, "nModified": 0},
        msg="Should match no document for an update with $nearSphere",
    ),
    _case(
        "write_filters_with_nearSphere_match_no_geometry_replace_one",
        indexes=SPHERE,
        docs=NO_GEOMETRY,
        command=_update(NEAR_SPHERE, {"tag": "z"}),
        expected={"n": 0, "nModified": 0},
        msg="Should match no document for a replacement with $nearSphere",
    ),
    _case(
        "write_filters_with_nearSphere_match_no_geometry_update_many",
        indexes=SPHERE,
        docs=NO_GEOMETRY,
        command=_update(NEAR_SPHERE, {"$set": {"x": 1}}, multi=True),
        expected={"n": 0, "nModified": 0},
        msg="Should match no document for a multi update with $nearSphere",
    ),
    _case(
        "write_filters_with_nearSphere_match_no_geometry_upsert",
        indexes=SPHERE,
        docs=NO_GEOMETRY,
        command=_update(NEAR_SPHERE, {"$set": {"x": 1}}, upsert=True),
        expected={"n": 1, "nModified": 0},
        msg="Should insert one document for an upsert with $nearSphere",
    ),
    _case(
        "write_filters_with_nearSphere_match_no_geometry_delete_one",
        indexes=SPHERE,
        docs=NO_GEOMETRY,
        command=_delete(NEAR_SPHERE, 1),
        expected={"n": 0},
        msg="Should delete no document for a single delete with $nearSphere",
    ),
    _case(
        "write_filters_with_nearSphere_match_no_geometry_delete_many",
        indexes=SPHERE,
        docs=NO_GEOMETRY,
        command=_delete(NEAR_SPHERE, 0),
        expected={"n": 0},
        msg="Should delete no document for a multi delete with $nearSphere",
    ),
    _case(
        "write_filters_with_nearSphere_match_no_geometry_find_and_modify",
        indexes=SPHERE,
        docs=NO_GEOMETRY,
        command=_fam(NEAR_SPHERE, update={"$set": {"x": 1}}),
        expected={"value": None, "lastErrorObject": {"n": 0, "updatedExisting": False}},
        msg="Should return a null value for findAndModify with $nearSphere",
    ),
    _case(
        "write_filters_with_nearSphere_match_no_geometry_find_and_modify_upsert",
        indexes=SPHERE,
        docs=NO_GEOMETRY,
        command=_fam(
            NEAR_SPHERE, update={"$set": {"x": 1}}, upsert=True, new=True, fields={"_id": 0}
        ),
        expected={"value": {"x": 1}, "lastErrorObject": {"n": 1, "updatedExisting": False}},
        msg="Should upsert one document for findAndModify with $nearSphere and upsert",
    ),
    _case(
        "write_filters_with_nearSphere_match_no_geometry_find_and_modify_remove",
        indexes=SPHERE,
        docs=NO_GEOMETRY,
        command=_fam(NEAR_SPHERE, remove=True),
        expected={"value": None, "lastErrorObject": {"n": 0}},
        msg="Should remove nothing for findAndModify remove with $nearSphere",
    ),
    _case(
        "write_filters_with_nearSphere_match_no_geometry_count_after",
        indexes=SPHERE,
        docs=NO_GEOMETRY,
        setup=lambda coll: coll.delete_many(NEAR_SPHERE),
        command=lambda ctx: {"count": ctx.collection},
        expected={"n": 3},
        msg="Should keep every document after a multi delete with $nearSphere",
    ),
    _case(
        "find_with_nearSphere_no_geometry_docs_plain",
        indexes=SPHERE,
        docs=NO_GEOMETRY,
        command=_find(NEAR_SPHERE),
        expected=[],
        msg="Should return no documents when none holds a geometry",
    ),
    _case(
        "find_with_nearSphere_no_geometry_docs_bounded",
        indexes=SPHERE,
        docs=NO_GEOMETRY,
        command=_find(NEAR_SPHERE_BOUNDED),
        expected=[],
        msg="Should return no documents for a bounded $nearSphere",
    ),
]


# Property [Command contexts]: writes and findAndModify with a geo filter.
CRUD_TESTS: list[CommandTestCase] = [
    _case(
        "crud_commands_with_nearSphere_filter_find_and_modify",
        indexes=SPHERE,
        docs=PLACES,
        command=_fam(NEAR_SPHERE_BOUNDED, update={"$set": {"hit": 1}}, fields={"n": 1}),
        expected={
            "value": {"_id": 1, "n": 1},
            "lastErrorObject": {"n": 1, "updatedExisting": True},
        },
        msg="Should modify the nearest document",
    ),
    _case(
        "crud_commands_with_nearSphere_filter_find_and_modify_sort",
        indexes=SPHERE,
        docs=PLACES,
        command=_fam(
            NEAR_SPHERE_BOUNDED, sort={"n": -1}, update={"$set": {"hit": 1}}, fields={"n": 1}
        ),
        expected={
            "value": {"_id": 3, "n": 3},
            "lastErrorObject": {"n": 1, "updatedExisting": True},
        },
        msg="Should modify the document with the highest n within the bound",
    ),
    _case(
        "crud_commands_with_nearSphere_filter_update",
        indexes=SPHERE,
        docs=PLACES,
        command=_update(NEAR_SPHERE_BOUNDED, {"$set": {"hit": 1}}, multi=True),
        expected={"n": 2, "nModified": 2},
        msg="Should modify every document within the bound",
    ),
    _case(
        "crud_commands_with_nearSphere_filter_delete",
        indexes=SPHERE,
        docs=PLACES,
        command=_delete(NEAR_SPHERE_BOUNDED, 1),
        expected={"n": 1},
        msg="Should delete one document within the bound",
    ),
]


ALL_TESTS = DISTINCT_TESTS + COUNT_TESTS + MULTI_UPDATE_TESTS + NO_GEOMETRY_TESTS + CRUD_TESTS


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_nearSphere_command_contexts(database_client, collection, test):
    """Test geo filters in commands other than find."""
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
