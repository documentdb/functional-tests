"""Tests for $geoIntersects filters in commands other than find.

Covers a multi update over a polygon in several index cells, findAndModify, update,
delete, count and distinct.
"""

import pytest
from pymongo import IndexModel

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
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


INTERSECTS = {"loc": {"$geoIntersects": {"$geometry": _square(-1, 1)}}}


PLACES = [
    {"_id": 1, "tag": "a", "n": 1, "loc": _point(0.5, 0.5)},
    {"_id": 2, "tag": "b", "n": 2, "loc": _point(2, 2)},
    {"_id": 3, "tag": "a", "n": 3, "loc": _point(-0.25, 0.75)},
    {"_id": 4, "tag": "c", "n": 4, "loc": _point(20, 20)},
]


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


# Property [Command contexts]: a multi update over a polygon in several index cells.
LARGE_POLYGON = [
    {"_id": 1, "c": 0, "loc": _square(-15, 15)},
    {"_id": 2, "c": 0, "loc": _point(40, 40)},
]


MULTI_UPDATE_TESTS: list[CommandTestCase] = [
    _case(
        "multi_update_with_geo_filter_touches_each_doc_once_geoIntersects",
        indexes=SPHERE,
        docs=LARGE_POLYGON,
        command=_update(
            {"loc": {"$geoIntersects": {"$geometry": _square(-20, 20)}}}, {"$inc": {"c": 1}}, True
        ),
        expected={"n": 1, "nModified": 1},
        msg="Should match and modify the large polygon once",
    ),
    _case(
        "multi_update_with_geo_filter_touches_each_doc_once_counter",
        indexes=SPHERE,
        docs=LARGE_POLYGON,
        setup=lambda coll: coll.update_many(
            {"loc": {"$geoIntersects": {"$geometry": _square(-20, 20)}}}, {"$inc": {"c": 1}}
        ),
        command=lambda ctx: {
            "find": ctx.collection,
            "filter": {},
            "sort": {"_id": 1},
            "projection": {"c": 1},
        },
        expected=[{"_id": 1, "c": 1}, {"_id": 2, "c": 0}],
        msg="Should leave the polygon's counter at 1 and the far point's at 0",
    ),
]


# Property [Command contexts]: writes and findAndModify with a geo filter.
CRUD_TESTS: list[CommandTestCase] = [
    _case(
        "crud_commands_with_geoIntersects_filter_find_and_modify",
        indexes=SPHERE,
        docs=PLACES,
        command=_fam(INTERSECTS, sort={"n": -1}, update={"$set": {"hit": 1}}, fields={"n": 1}),
        expected={
            "value": {"_id": 3, "n": 3},
            "lastErrorObject": {"n": 1, "updatedExisting": True},
        },
        msg="Should modify the matching document with the highest n",
    ),
    _case(
        "crud_commands_with_geoIntersects_filter_find_and_modify_no_sort",
        indexes=SPHERE,
        docs=PLACES[:1] + PLACES[3:],
        command=_fam(INTERSECTS, update={"$set": {"hit": 1}}, new=True),
        expected={
            "value": {
                "_id": 1,
                "tag": "a",
                "n": 1,
                "loc": {"type": "Point", "coordinates": [0.5, 0.5]},
                "hit": 1,
            },
            "lastErrorObject": {"n": 1, "updatedExisting": True},
        },
        msg="Should modify and return the only matching document",
    ),
    _case(
        "crud_commands_with_geoIntersects_filter_update",
        indexes=SPHERE,
        docs=PLACES,
        command=_update(INTERSECTS, {"$set": {"hit": 1}}, multi=True),
        expected={"n": 2, "nModified": 2},
        msg="Should modify both documents inside the square",
    ),
    _case(
        "crud_commands_with_geoIntersects_filter_delete",
        indexes=SPHERE,
        docs=PLACES,
        command=_delete(INTERSECTS, 0),
        expected={"n": 2},
        msg="Should delete both documents inside the square",
    ),
    _case(
        "crud_commands_with_geoIntersects_filter_count",
        indexes=SPHERE,
        docs=PLACES,
        command=_count(INTERSECTS),
        expected={"n": 2},
        msg="Should count both documents inside the square",
    ),
    _case(
        "crud_commands_with_geoIntersects_filter_distinct",
        indexes=SPHERE,
        docs=PLACES,
        command=_distinct("tag", INTERSECTS),
        ignore_order_in=["values"],
        expected={"values": ["a"]},
        msg="Should return the one tag of the documents inside the square",
    ),
]


ALL_TESTS = MULTI_UPDATE_TESTS + CRUD_TESTS


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_geoIntersects_command_contexts(database_client, collection, test):
    """Test $geoIntersects filters in commands other than find."""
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
