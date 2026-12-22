"""Tests for queries on a compound 2dsphere index with scalar keys before the geo key.

Covers $geoWithin, $geoIntersects, $near and $nearSphere with equality and
range predicates on the leading keys, and a query on the leading key alone.
"""

import pytest

from documentdb_tests.compatibility.tests.core.indexes.commands.utils.index_test_case import (
    IndexQueryTestCase,
)
from documentdb_tests.framework.assertions import assertSuccess
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

pytestmark = pytest.mark.index

# Property [Compound Geospatial Index]
COMPOUND_GEO_TESTS: list[IndexQueryTestCase] = [
    IndexQueryTestCase(
        id="prefix_eq_geowithin",
        indexes=({"key": {"zone": 1, "pos": "2dsphere"}, "name": "geo_index"},),
        doc=(
            {"_id": 0, "zone": 0, "lvl": 0, "pos": {"type": "Point", "coordinates": [0.5, 0.5]}},
            {"_id": 1, "zone": 1, "lvl": 1, "pos": {"type": "Point", "coordinates": [0.9, 0.5]}},
            {"_id": 2, "zone": 2, "lvl": 0, "pos": {"type": "Point", "coordinates": [1.3, 0.5]}},
            {
                "_id": 3,
                "zone": 0,
                "lvl": 1,
                "pos": {"type": "Point", "coordinates": [1.7000000000000002, 0.5]},
            },
            {"_id": 4, "zone": 1, "lvl": 0, "pos": {"type": "Point", "coordinates": [2.1, 0.5]}},
            {"_id": 5, "zone": 2, "lvl": 1, "pos": {"type": "Point", "coordinates": [0.5, 0.9]}},
            {"_id": 6, "zone": 0, "lvl": 0, "pos": {"type": "Point", "coordinates": [0.9, 0.9]}},
            {"_id": 7, "zone": 1, "lvl": 1, "pos": {"type": "Point", "coordinates": [1.3, 0.9]}},
            {
                "_id": 8,
                "zone": 2,
                "lvl": 0,
                "pos": {"type": "Point", "coordinates": [1.7000000000000002, 0.9]},
            },
            {"_id": 9, "zone": 0, "lvl": 1, "pos": {"type": "Point", "coordinates": [2.1, 0.9]}},
            {"_id": 10, "zone": 1, "lvl": 0, "pos": {"type": "Point", "coordinates": [0.5, 1.3]}},
            {"_id": 11, "zone": 2, "lvl": 1, "pos": {"type": "Point", "coordinates": [0.9, 1.3]}},
            {"_id": 12, "zone": 0, "lvl": 0, "pos": {"type": "Point", "coordinates": [1.3, 1.3]}},
            {
                "_id": 13,
                "zone": 1,
                "lvl": 1,
                "pos": {"type": "Point", "coordinates": [1.7000000000000002, 1.3]},
            },
            {"_id": 14, "zone": 2, "lvl": 0, "pos": {"type": "Point", "coordinates": [2.1, 1.3]}},
        ),
        filter={
            "zone": 1,
            "pos": {
                "$geoWithin": {
                    "$geometry": {
                        "type": "Polygon",
                        "coordinates": [[[0, 0], [0, 1.5], [1.5, 1.5], [1.5, 0], [0, 0]]],
                    }
                }
            },
        },
        sort={"_id": 1},
        expected=[
            {"_id": 1, "zone": 1, "lvl": 1, "pos": {"type": "Point", "coordinates": [0.9, 0.5]}},
            {"_id": 7, "zone": 1, "lvl": 1, "pos": {"type": "Point", "coordinates": [1.3, 0.9]}},
            {"_id": 10, "zone": 1, "lvl": 0, "pos": {"type": "Point", "coordinates": [0.5, 1.3]}},
        ],
        msg="Should match points of the zone inside the polygon",
    ),
    IndexQueryTestCase(
        id="prefix_eq_geointersects",
        indexes=({"key": {"zone": 1, "pos": "2dsphere"}, "name": "geo_index"},),
        doc=(
            {"_id": 0, "zone": 0, "lvl": 0, "pos": {"type": "Point", "coordinates": [0.5, 0.5]}},
            {"_id": 1, "zone": 1, "lvl": 1, "pos": {"type": "Point", "coordinates": [0.9, 0.5]}},
            {"_id": 2, "zone": 2, "lvl": 0, "pos": {"type": "Point", "coordinates": [1.3, 0.5]}},
            {
                "_id": 3,
                "zone": 0,
                "lvl": 1,
                "pos": {"type": "Point", "coordinates": [1.7000000000000002, 0.5]},
            },
            {"_id": 4, "zone": 1, "lvl": 0, "pos": {"type": "Point", "coordinates": [2.1, 0.5]}},
            {"_id": 5, "zone": 2, "lvl": 1, "pos": {"type": "Point", "coordinates": [0.5, 0.9]}},
            {"_id": 6, "zone": 0, "lvl": 0, "pos": {"type": "Point", "coordinates": [0.9, 0.9]}},
            {"_id": 7, "zone": 1, "lvl": 1, "pos": {"type": "Point", "coordinates": [1.3, 0.9]}},
            {
                "_id": 8,
                "zone": 2,
                "lvl": 0,
                "pos": {"type": "Point", "coordinates": [1.7000000000000002, 0.9]},
            },
            {"_id": 9, "zone": 0, "lvl": 1, "pos": {"type": "Point", "coordinates": [2.1, 0.9]}},
            {"_id": 10, "zone": 1, "lvl": 0, "pos": {"type": "Point", "coordinates": [0.5, 1.3]}},
            {"_id": 11, "zone": 2, "lvl": 1, "pos": {"type": "Point", "coordinates": [0.9, 1.3]}},
            {"_id": 12, "zone": 0, "lvl": 0, "pos": {"type": "Point", "coordinates": [1.3, 1.3]}},
            {
                "_id": 13,
                "zone": 1,
                "lvl": 1,
                "pos": {"type": "Point", "coordinates": [1.7000000000000002, 1.3]},
            },
            {"_id": 14, "zone": 2, "lvl": 0, "pos": {"type": "Point", "coordinates": [2.1, 1.3]}},
        ),
        filter={
            "zone": 2,
            "pos": {
                "$geoIntersects": {
                    "$geometry": {
                        "type": "Polygon",
                        "coordinates": [[[0, 0], [0, 1.5], [1.5, 1.5], [1.5, 0], [0, 0]]],
                    }
                }
            },
        },
        sort={"_id": 1},
        expected=[
            {"_id": 2, "zone": 2, "lvl": 0, "pos": {"type": "Point", "coordinates": [1.3, 0.5]}},
            {"_id": 5, "zone": 2, "lvl": 1, "pos": {"type": "Point", "coordinates": [0.5, 0.9]}},
            {"_id": 11, "zone": 2, "lvl": 1, "pos": {"type": "Point", "coordinates": [0.9, 1.3]}},
        ],
        msg="Should match points of the zone that intersect the polygon",
    ),
    IndexQueryTestCase(
        id="prefix_eq_near",
        indexes=({"key": {"zone": 1, "pos": "2dsphere"}, "name": "geo_index"},),
        doc=(
            {"_id": 0, "zone": 0, "lvl": 0, "pos": {"type": "Point", "coordinates": [0.5, 0.5]}},
            {"_id": 1, "zone": 1, "lvl": 1, "pos": {"type": "Point", "coordinates": [0.9, 0.5]}},
            {"_id": 2, "zone": 2, "lvl": 0, "pos": {"type": "Point", "coordinates": [1.3, 0.5]}},
            {
                "_id": 3,
                "zone": 0,
                "lvl": 1,
                "pos": {"type": "Point", "coordinates": [1.7000000000000002, 0.5]},
            },
            {"_id": 4, "zone": 1, "lvl": 0, "pos": {"type": "Point", "coordinates": [2.1, 0.5]}},
            {"_id": 5, "zone": 2, "lvl": 1, "pos": {"type": "Point", "coordinates": [0.5, 0.9]}},
            {"_id": 6, "zone": 0, "lvl": 0, "pos": {"type": "Point", "coordinates": [0.9, 0.9]}},
            {"_id": 7, "zone": 1, "lvl": 1, "pos": {"type": "Point", "coordinates": [1.3, 0.9]}},
            {
                "_id": 8,
                "zone": 2,
                "lvl": 0,
                "pos": {"type": "Point", "coordinates": [1.7000000000000002, 0.9]},
            },
            {"_id": 9, "zone": 0, "lvl": 1, "pos": {"type": "Point", "coordinates": [2.1, 0.9]}},
            {"_id": 10, "zone": 1, "lvl": 0, "pos": {"type": "Point", "coordinates": [0.5, 1.3]}},
            {"_id": 11, "zone": 2, "lvl": 1, "pos": {"type": "Point", "coordinates": [0.9, 1.3]}},
            {"_id": 12, "zone": 0, "lvl": 0, "pos": {"type": "Point", "coordinates": [1.3, 1.3]}},
            {
                "_id": 13,
                "zone": 1,
                "lvl": 1,
                "pos": {"type": "Point", "coordinates": [1.7000000000000002, 1.3]},
            },
            {"_id": 14, "zone": 2, "lvl": 0, "pos": {"type": "Point", "coordinates": [2.1, 1.3]}},
        ),
        filter={
            "zone": 0,
            "pos": {
                "$near": {
                    "$geometry": {"type": "Point", "coordinates": [0.5, 0.5]},
                    "$maxDistance": 80000,
                }
            },
        },
        sort=None,
        expected=[
            {"_id": 0, "zone": 0, "lvl": 0, "pos": {"type": "Point", "coordinates": [0.5, 0.5]}},
            {"_id": 6, "zone": 0, "lvl": 0, "pos": {"type": "Point", "coordinates": [0.9, 0.9]}},
        ],
        msg="Should return the zone's points within the distance, nearest first",
    ),
    IndexQueryTestCase(
        id="prefix_eq_nearsphere",
        indexes=({"key": {"zone": 1, "pos": "2dsphere"}, "name": "geo_index"},),
        doc=(
            {"_id": 0, "zone": 0, "lvl": 0, "pos": {"type": "Point", "coordinates": [0.5, 0.5]}},
            {"_id": 1, "zone": 1, "lvl": 1, "pos": {"type": "Point", "coordinates": [0.9, 0.5]}},
            {"_id": 2, "zone": 2, "lvl": 0, "pos": {"type": "Point", "coordinates": [1.3, 0.5]}},
            {
                "_id": 3,
                "zone": 0,
                "lvl": 1,
                "pos": {"type": "Point", "coordinates": [1.7000000000000002, 0.5]},
            },
            {"_id": 4, "zone": 1, "lvl": 0, "pos": {"type": "Point", "coordinates": [2.1, 0.5]}},
            {"_id": 5, "zone": 2, "lvl": 1, "pos": {"type": "Point", "coordinates": [0.5, 0.9]}},
            {"_id": 6, "zone": 0, "lvl": 0, "pos": {"type": "Point", "coordinates": [0.9, 0.9]}},
            {"_id": 7, "zone": 1, "lvl": 1, "pos": {"type": "Point", "coordinates": [1.3, 0.9]}},
            {
                "_id": 8,
                "zone": 2,
                "lvl": 0,
                "pos": {"type": "Point", "coordinates": [1.7000000000000002, 0.9]},
            },
            {"_id": 9, "zone": 0, "lvl": 1, "pos": {"type": "Point", "coordinates": [2.1, 0.9]}},
            {"_id": 10, "zone": 1, "lvl": 0, "pos": {"type": "Point", "coordinates": [0.5, 1.3]}},
            {"_id": 11, "zone": 2, "lvl": 1, "pos": {"type": "Point", "coordinates": [0.9, 1.3]}},
            {"_id": 12, "zone": 0, "lvl": 0, "pos": {"type": "Point", "coordinates": [1.3, 1.3]}},
            {
                "_id": 13,
                "zone": 1,
                "lvl": 1,
                "pos": {"type": "Point", "coordinates": [1.7000000000000002, 1.3]},
            },
            {"_id": 14, "zone": 2, "lvl": 0, "pos": {"type": "Point", "coordinates": [2.1, 1.3]}},
        ),
        filter={
            "zone": 1,
            "pos": {
                "$nearSphere": {
                    "$geometry": {"type": "Point", "coordinates": [0.5, 0.5]},
                    "$maxDistance": 80000,
                }
            },
        },
        sort=None,
        expected=[
            {"_id": 1, "zone": 1, "lvl": 1, "pos": {"type": "Point", "coordinates": [0.9, 0.5]}}
        ],
        msg="Should return the zone's points within the distance, nearest first",
    ),
    IndexQueryTestCase(
        id="prefix_range_geowithin",
        indexes=({"key": {"zone": 1, "pos": "2dsphere"}, "name": "geo_index"},),
        doc=(
            {"_id": 0, "zone": 0, "lvl": 0, "pos": {"type": "Point", "coordinates": [0.5, 0.5]}},
            {"_id": 1, "zone": 1, "lvl": 1, "pos": {"type": "Point", "coordinates": [0.9, 0.5]}},
            {"_id": 2, "zone": 2, "lvl": 0, "pos": {"type": "Point", "coordinates": [1.3, 0.5]}},
            {
                "_id": 3,
                "zone": 0,
                "lvl": 1,
                "pos": {"type": "Point", "coordinates": [1.7000000000000002, 0.5]},
            },
            {"_id": 4, "zone": 1, "lvl": 0, "pos": {"type": "Point", "coordinates": [2.1, 0.5]}},
            {"_id": 5, "zone": 2, "lvl": 1, "pos": {"type": "Point", "coordinates": [0.5, 0.9]}},
            {"_id": 6, "zone": 0, "lvl": 0, "pos": {"type": "Point", "coordinates": [0.9, 0.9]}},
            {"_id": 7, "zone": 1, "lvl": 1, "pos": {"type": "Point", "coordinates": [1.3, 0.9]}},
            {
                "_id": 8,
                "zone": 2,
                "lvl": 0,
                "pos": {"type": "Point", "coordinates": [1.7000000000000002, 0.9]},
            },
            {"_id": 9, "zone": 0, "lvl": 1, "pos": {"type": "Point", "coordinates": [2.1, 0.9]}},
            {"_id": 10, "zone": 1, "lvl": 0, "pos": {"type": "Point", "coordinates": [0.5, 1.3]}},
            {"_id": 11, "zone": 2, "lvl": 1, "pos": {"type": "Point", "coordinates": [0.9, 1.3]}},
            {"_id": 12, "zone": 0, "lvl": 0, "pos": {"type": "Point", "coordinates": [1.3, 1.3]}},
            {
                "_id": 13,
                "zone": 1,
                "lvl": 1,
                "pos": {"type": "Point", "coordinates": [1.7000000000000002, 1.3]},
            },
            {"_id": 14, "zone": 2, "lvl": 0, "pos": {"type": "Point", "coordinates": [2.1, 1.3]}},
        ),
        filter={
            "zone": {"$gte": 1},
            "pos": {
                "$geoWithin": {
                    "$geometry": {
                        "type": "Polygon",
                        "coordinates": [[[0, 0], [0, 1.5], [1.5, 1.5], [1.5, 0], [0, 0]]],
                    }
                }
            },
        },
        sort={"_id": 1},
        expected=[
            {"_id": 1, "zone": 1, "lvl": 1, "pos": {"type": "Point", "coordinates": [0.9, 0.5]}},
            {"_id": 2, "zone": 2, "lvl": 0, "pos": {"type": "Point", "coordinates": [1.3, 0.5]}},
            {"_id": 5, "zone": 2, "lvl": 1, "pos": {"type": "Point", "coordinates": [0.5, 0.9]}},
            {"_id": 7, "zone": 1, "lvl": 1, "pos": {"type": "Point", "coordinates": [1.3, 0.9]}},
            {"_id": 10, "zone": 1, "lvl": 0, "pos": {"type": "Point", "coordinates": [0.5, 1.3]}},
            {"_id": 11, "zone": 2, "lvl": 1, "pos": {"type": "Point", "coordinates": [0.9, 1.3]}},
        ],
        msg="Should match points of the zone range inside the polygon",
    ),
    IndexQueryTestCase(
        id="two_prefix_keys_geowithin",
        indexes=({"key": {"zone": 1, "lvl": 1, "pos": "2dsphere"}, "name": "geo_index"},),
        doc=(
            {"_id": 0, "zone": 0, "lvl": 0, "pos": {"type": "Point", "coordinates": [0.5, 0.5]}},
            {"_id": 1, "zone": 1, "lvl": 1, "pos": {"type": "Point", "coordinates": [0.9, 0.5]}},
            {"_id": 2, "zone": 2, "lvl": 0, "pos": {"type": "Point", "coordinates": [1.3, 0.5]}},
            {
                "_id": 3,
                "zone": 0,
                "lvl": 1,
                "pos": {"type": "Point", "coordinates": [1.7000000000000002, 0.5]},
            },
            {"_id": 4, "zone": 1, "lvl": 0, "pos": {"type": "Point", "coordinates": [2.1, 0.5]}},
            {"_id": 5, "zone": 2, "lvl": 1, "pos": {"type": "Point", "coordinates": [0.5, 0.9]}},
            {"_id": 6, "zone": 0, "lvl": 0, "pos": {"type": "Point", "coordinates": [0.9, 0.9]}},
            {"_id": 7, "zone": 1, "lvl": 1, "pos": {"type": "Point", "coordinates": [1.3, 0.9]}},
            {
                "_id": 8,
                "zone": 2,
                "lvl": 0,
                "pos": {"type": "Point", "coordinates": [1.7000000000000002, 0.9]},
            },
            {"_id": 9, "zone": 0, "lvl": 1, "pos": {"type": "Point", "coordinates": [2.1, 0.9]}},
            {"_id": 10, "zone": 1, "lvl": 0, "pos": {"type": "Point", "coordinates": [0.5, 1.3]}},
            {"_id": 11, "zone": 2, "lvl": 1, "pos": {"type": "Point", "coordinates": [0.9, 1.3]}},
            {"_id": 12, "zone": 0, "lvl": 0, "pos": {"type": "Point", "coordinates": [1.3, 1.3]}},
            {
                "_id": 13,
                "zone": 1,
                "lvl": 1,
                "pos": {"type": "Point", "coordinates": [1.7000000000000002, 1.3]},
            },
            {"_id": 14, "zone": 2, "lvl": 0, "pos": {"type": "Point", "coordinates": [2.1, 1.3]}},
        ),
        filter={
            "zone": 0,
            "lvl": 0,
            "pos": {
                "$geoWithin": {
                    "$geometry": {
                        "type": "Polygon",
                        "coordinates": [[[0, 0], [0, 1.5], [1.5, 1.5], [1.5, 0], [0, 0]]],
                    }
                }
            },
        },
        sort={"_id": 1},
        expected=[
            {"_id": 0, "zone": 0, "lvl": 0, "pos": {"type": "Point", "coordinates": [0.5, 0.5]}},
            {"_id": 6, "zone": 0, "lvl": 0, "pos": {"type": "Point", "coordinates": [0.9, 0.9]}},
            {"_id": 12, "zone": 0, "lvl": 0, "pos": {"type": "Point", "coordinates": [1.3, 1.3]}},
        ],
        msg="Should match points of the zone and level inside the polygon",
    ),
    IndexQueryTestCase(
        id="two_prefix_keys_near",
        indexes=({"key": {"zone": 1, "lvl": 1, "pos": "2dsphere"}, "name": "geo_index"},),
        doc=(
            {"_id": 0, "zone": 0, "lvl": 0, "pos": {"type": "Point", "coordinates": [0.5, 0.5]}},
            {"_id": 1, "zone": 1, "lvl": 1, "pos": {"type": "Point", "coordinates": [0.9, 0.5]}},
            {"_id": 2, "zone": 2, "lvl": 0, "pos": {"type": "Point", "coordinates": [1.3, 0.5]}},
            {
                "_id": 3,
                "zone": 0,
                "lvl": 1,
                "pos": {"type": "Point", "coordinates": [1.7000000000000002, 0.5]},
            },
            {"_id": 4, "zone": 1, "lvl": 0, "pos": {"type": "Point", "coordinates": [2.1, 0.5]}},
            {"_id": 5, "zone": 2, "lvl": 1, "pos": {"type": "Point", "coordinates": [0.5, 0.9]}},
            {"_id": 6, "zone": 0, "lvl": 0, "pos": {"type": "Point", "coordinates": [0.9, 0.9]}},
            {"_id": 7, "zone": 1, "lvl": 1, "pos": {"type": "Point", "coordinates": [1.3, 0.9]}},
            {
                "_id": 8,
                "zone": 2,
                "lvl": 0,
                "pos": {"type": "Point", "coordinates": [1.7000000000000002, 0.9]},
            },
            {"_id": 9, "zone": 0, "lvl": 1, "pos": {"type": "Point", "coordinates": [2.1, 0.9]}},
            {"_id": 10, "zone": 1, "lvl": 0, "pos": {"type": "Point", "coordinates": [0.5, 1.3]}},
            {"_id": 11, "zone": 2, "lvl": 1, "pos": {"type": "Point", "coordinates": [0.9, 1.3]}},
            {"_id": 12, "zone": 0, "lvl": 0, "pos": {"type": "Point", "coordinates": [1.3, 1.3]}},
            {
                "_id": 13,
                "zone": 1,
                "lvl": 1,
                "pos": {"type": "Point", "coordinates": [1.7000000000000002, 1.3]},
            },
            {"_id": 14, "zone": 2, "lvl": 0, "pos": {"type": "Point", "coordinates": [2.1, 1.3]}},
        ),
        filter={
            "zone": 0,
            "lvl": 0,
            "pos": {
                "$near": {
                    "$geometry": {"type": "Point", "coordinates": [0.5, 0.5]},
                    "$maxDistance": 80000,
                }
            },
        },
        sort=None,
        expected=[
            {"_id": 0, "zone": 0, "lvl": 0, "pos": {"type": "Point", "coordinates": [0.5, 0.5]}},
            {"_id": 6, "zone": 0, "lvl": 0, "pos": {"type": "Point", "coordinates": [0.9, 0.9]}},
        ],
        msg="Should return the zone and level points within the distance, nearest first",
    ),
    IndexQueryTestCase(
        id="prefix_only_no_geo_predicate",
        indexes=({"key": {"zone": 1, "pos": "2dsphere"}, "name": "geo_index"},),
        doc=(
            {"_id": 0, "zone": 0, "lvl": 0, "pos": {"type": "Point", "coordinates": [0.5, 0.5]}},
            {"_id": 1, "zone": 1, "lvl": 1, "pos": {"type": "Point", "coordinates": [0.9, 0.5]}},
            {"_id": 2, "zone": 2, "lvl": 0, "pos": {"type": "Point", "coordinates": [1.3, 0.5]}},
            {
                "_id": 3,
                "zone": 0,
                "lvl": 1,
                "pos": {"type": "Point", "coordinates": [1.7000000000000002, 0.5]},
            },
            {"_id": 4, "zone": 1, "lvl": 0, "pos": {"type": "Point", "coordinates": [2.1, 0.5]}},
            {"_id": 5, "zone": 2, "lvl": 1, "pos": {"type": "Point", "coordinates": [0.5, 0.9]}},
            {"_id": 6, "zone": 0, "lvl": 0, "pos": {"type": "Point", "coordinates": [0.9, 0.9]}},
            {"_id": 7, "zone": 1, "lvl": 1, "pos": {"type": "Point", "coordinates": [1.3, 0.9]}},
            {
                "_id": 8,
                "zone": 2,
                "lvl": 0,
                "pos": {"type": "Point", "coordinates": [1.7000000000000002, 0.9]},
            },
            {"_id": 9, "zone": 0, "lvl": 1, "pos": {"type": "Point", "coordinates": [2.1, 0.9]}},
            {"_id": 10, "zone": 1, "lvl": 0, "pos": {"type": "Point", "coordinates": [0.5, 1.3]}},
            {"_id": 11, "zone": 2, "lvl": 1, "pos": {"type": "Point", "coordinates": [0.9, 1.3]}},
            {"_id": 12, "zone": 0, "lvl": 0, "pos": {"type": "Point", "coordinates": [1.3, 1.3]}},
            {
                "_id": 13,
                "zone": 1,
                "lvl": 1,
                "pos": {"type": "Point", "coordinates": [1.7000000000000002, 1.3]},
            },
            {"_id": 14, "zone": 2, "lvl": 0, "pos": {"type": "Point", "coordinates": [2.1, 1.3]}},
        ),
        filter={"zone": 2},
        sort={"_id": 1},
        expected=[
            {"_id": 2, "zone": 2, "lvl": 0, "pos": {"type": "Point", "coordinates": [1.3, 0.5]}},
            {"_id": 5, "zone": 2, "lvl": 1, "pos": {"type": "Point", "coordinates": [0.5, 0.9]}},
            {
                "_id": 8,
                "zone": 2,
                "lvl": 0,
                "pos": {"type": "Point", "coordinates": [1.7000000000000002, 0.9]},
            },
            {"_id": 11, "zone": 2, "lvl": 1, "pos": {"type": "Point", "coordinates": [0.9, 1.3]}},
            {"_id": 14, "zone": 2, "lvl": 0, "pos": {"type": "Point", "coordinates": [2.1, 1.3]}},
        ],
        msg="Should match the zone through the compound index without a geo predicate",
    ),
]


@pytest.mark.parametrize("test", pytest_params(COMPOUND_GEO_TESTS))
def test_geospatial_compound_queries(collection, test):
    """Verify geospatial queries through a compound 2dsphere index with leading scalar keys."""
    execute_command(collection, {"createIndexes": collection.name, "indexes": list(test.indexes)})
    collection.insert_many(list(test.doc))
    command = {"find": collection.name, "filter": test.filter}
    if test.sort is not None:
        command["sort"] = test.sort
    result = execute_command(collection, command)
    assertSuccess(result, test.expected, msg=test.msg)
