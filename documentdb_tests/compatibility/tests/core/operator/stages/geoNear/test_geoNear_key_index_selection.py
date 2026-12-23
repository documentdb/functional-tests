"""Tests for $geoNear index selection through the key option.

Covers collections with no geo index and with several geo indexes, a key naming a path
without a geo index, and a key that selects a 2d or a 2dsphere index for legacy and GeoJSON
near points, with and without spherical.
"""

import pytest
from pymongo import IndexModel

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import (
    INDEX_NOT_FOUND_ERROR,
    NO_QUERY_EXECUTION_PLANS_ERROR,
)
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

TWO_INDEXES = [IndexModel([("flat", "2d")]), IndexModel([("round", "2dsphere")])]
DOCS = [
    {"_id": 1, "flat": [2, 2], "round": {"type": "Point", "coordinates": [7, 7]}},
    {"_id": 2, "flat": [6, 6], "round": {"type": "Point", "coordinates": [1, 1]}},
    {"_id": 3, "flat": [4, 4], "round": {"type": "Point", "coordinates": [4, 4]}},
]
LEGACY_ORIGIN = [0, 0]
GEOJSON_ORIGIN = {"type": "Point", "coordinates": [0, 0]}


def _geo_near(with_distance=False, **spec):
    projection = {"_id": 1}
    if with_distance:
        projection["dist"] = {"$round": ["$dist", 4]}
    return lambda ctx: {
        "aggregate": ctx.collection,
        "pipeline": [
            {"$geoNear": {"distanceField": "dist", **spec}},
            {"$project": projection},
        ],
        "cursor": {},
    }


# Property [Index selection]: which geo index the key option selects.
KEY_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        id="geoNear_key_selects_geo_index_no_geo_index",
        docs=DOCS,
        command=_geo_near(near=LEGACY_ORIGIN),
        error_code=INDEX_NOT_FOUND_ERROR,
        msg="Should fail with IndexNotFound when the collection has no geo index",
    ),
    CommandTestCase(
        id="geoNear_key_selects_geo_index_several_without_key",
        indexes=[IndexModel([("round", "2dsphere")]), IndexModel([("other", "2dsphere")])],
        docs=DOCS,
        command=_geo_near(near=GEOJSON_ORIGIN),
        error_code=INDEX_NOT_FOUND_ERROR,
        msg="Should fail with IndexNotFound for several 2dsphere indexes and no key",
    ),
    CommandTestCase(
        id="geoNear_key_selects_geo_index_key_without_index",
        indexes=TWO_INDEXES,
        docs=DOCS,
        command=_geo_near(near=GEOJSON_ORIGIN, key="missing"),
        error_code=NO_QUERY_EXECUTION_PLANS_ERROR,
        msg="Should fail with no query plan when the key names a path with no geo index",
    ),
    CommandTestCase(
        id="geoNear_key_selects_geo_index_2d_legacy_point",
        indexes=TWO_INDEXES,
        docs=DOCS,
        command=_geo_near(with_distance=True, near=LEGACY_ORIGIN, key="flat"),
        expected=[
            {"_id": 1, "dist": 2.8284},
            {"_id": 3, "dist": 5.6569},
            {"_id": 2, "dist": 8.4853},
        ],
        msg="Should order by the 2d field with planar distances when the key selects the 2d index",
    ),
    CommandTestCase(
        id="geoNear_key_selects_geo_index_2d_legacy_point_spherical",
        indexes=TWO_INDEXES,
        docs=DOCS,
        command=_geo_near(with_distance=True, near=LEGACY_ORIGIN, key="flat", spherical=True),
        expected=[
            {"_id": 1, "dist": 0.0494},
            {"_id": 3, "dist": 0.0987},
            {"_id": 2, "dist": 0.148},
        ],
        msg="Should return radian distances instead of planar ones when spherical is set",
    ),
    CommandTestCase(
        id="geoNear_key_selects_geo_index_2dsphere_geojson_point",
        indexes=TWO_INDEXES,
        docs=DOCS,
        command=_geo_near(near=GEOJSON_ORIGIN, key="round", spherical=True),
        expected=[{"_id": 2}, {"_id": 3}, {"_id": 1}],
        msg="Should order by the 2dsphere field when the key selects the 2dsphere index",
    ),
    CommandTestCase(
        id="geoNear_key_selects_geo_index_2dsphere_legacy_point_spherical",
        indexes=TWO_INDEXES,
        docs=DOCS,
        command=_geo_near(near=LEGACY_ORIGIN, key="round", spherical=True),
        expected=[{"_id": 2}, {"_id": 3}, {"_id": 1}],
        msg="Should order by the 2dsphere field for a legacy point with spherical",
    ),
    CommandTestCase(
        id="geoNear_key_selects_geo_index_2dsphere_legacy_point_not_spherical",
        indexes=TWO_INDEXES,
        docs=DOCS,
        command=_geo_near(near=LEGACY_ORIGIN, key="round"),
        error_code=NO_QUERY_EXECUTION_PLANS_ERROR,
        msg="Should fail with no query plan for a non-spherical legacy point on a 2dsphere key",
    ),
    CommandTestCase(
        id="geoNear_key_selects_geo_index_2d_geojson_point",
        indexes=TWO_INDEXES,
        docs=DOCS,
        command=_geo_near(near=GEOJSON_ORIGIN, key="flat"),
        error_code=NO_QUERY_EXECUTION_PLANS_ERROR,
        msg="Should fail with no query plan for a GeoJSON point on the 2d key",
    ),
]


@pytest.mark.parametrize("test", pytest_params(KEY_TESTS))
def test_geoNear_key_index_selection(database_client, collection, test):
    """Test $geoNear index selection through key."""
    target = test.prepare(database_client, collection)
    result = execute_command(target, test.build_command(CommandContext.from_collection(target)))
    assertResult(result, expected=test.expected, error_code=test.error_code, msg=test.msg)
