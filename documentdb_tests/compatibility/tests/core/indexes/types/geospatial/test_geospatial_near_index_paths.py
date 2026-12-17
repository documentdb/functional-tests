"""Tests for geo queries on 2dsphere and 2d indexes with other predicates."""

from __future__ import annotations

from typing import Any

import pytest

from documentdb_tests.compatibility.tests.core.indexes.utils.index_access_case import (
    IndexAccessCase,
)
from documentdb_tests.framework.assertions import assertSuccess
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_constants import DOUBLE_ZERO

_GEO_DOCS_2: list[dict[str, Any]] = [
    {"_id": 1, "loc": {"type": "Point", "coordinates": [0.05, DOUBLE_ZERO]}, "tag": "red"},
    {"_id": 2, "loc": {"type": "Point", "coordinates": [0.1, DOUBLE_ZERO]}, "tag": "rose"},
    {"_id": 3, "loc": {"type": "Point", "coordinates": [0.15, DOUBLE_ZERO]}, "tag": "blue"},
    {"_id": 4, "loc": {"type": "Point", "coordinates": [0.2, DOUBLE_ZERO]}, "tag": "ruby"},
    {"_id": 5, "loc": {"type": "Point", "coordinates": [0.25, DOUBLE_ZERO]}, "tag": "green"},
]

_GEO2D_DOCS: list[dict[str, Any]] = [
    {"_id": 1, "p": [1.0, DOUBLE_ZERO]},
    {"_id": 2, "p": [2.0, DOUBLE_ZERO]},
    {"_id": 3, "p": [3.0, DOUBLE_ZERO]},
    {"_id": 4, "p": [4.0, DOUBLE_ZERO]},
    {"_id": 5, "p": [5.0, DOUBLE_ZERO]},
    {"_id": 6, "p": [6.0, DOUBLE_ZERO]},
]

_GEO_DOCS: list[dict[str, Any]] = [
    {"_id": 1, "loc": {"type": "Point", "coordinates": [0.05, DOUBLE_ZERO]}, "t": 1},
    {"_id": 2, "loc": {"type": "Point", "coordinates": [0.1, DOUBLE_ZERO]}, "t": 2},
    {"_id": 3, "loc": {"type": "Point", "coordinates": [0.15, DOUBLE_ZERO]}, "t": 0},
    {"_id": 4, "loc": {"type": "Point", "coordinates": [0.2, DOUBLE_ZERO]}, "t": 1},
    {"_id": 5, "loc": {"type": "Point", "coordinates": [0.25, DOUBLE_ZERO]}, "t": 2},
    {"_id": 6, "loc": {"type": "Point", "coordinates": [0.3, DOUBLE_ZERO]}, "t": 0},
    {"_id": 7, "loc": {"type": "Point", "coordinates": [0.35, DOUBLE_ZERO]}, "t": 1},
    {"_id": 8, "loc": {"type": "Point", "coordinates": [0.4, DOUBLE_ZERO]}, "t": 2},
]

# Property [Index-choice independence: 2dsphere compound index]: geo queries on 2dsphere and 2d
# indexes return the same documents, nearest first for $near, when other predicates share the
# index.
GEO_2DSPHERE_COMPOUND_INDEX_TESTS: list[IndexAccessCase] = [
    IndexAccessCase(
        "nearsphere_with_equality_on_second_key",
        docs=_GEO_DOCS,
        indexes=[{"key": {"loc": "2dsphere", "t": 1}, "name": "loc_t"}],
        command_name="find",
        args={
            "filter": {
                "loc": {
                    "$nearSphere": {
                        "$geometry": {"type": "Point", "coordinates": [DOUBLE_ZERO, DOUBLE_ZERO]}
                    }
                },
                "t": 1,
            }
        },
        expected=[
            {"_id": 1, "loc": {"type": "Point", "coordinates": [0.05, DOUBLE_ZERO]}, "t": 1},
            {"_id": 4, "loc": {"type": "Point", "coordinates": [0.2, DOUBLE_ZERO]}, "t": 1},
            {"_id": 7, "loc": {"type": "Point", "coordinates": [0.35, DOUBLE_ZERO]}, "t": 1},
        ],
        msg=(
            "Should return the collection-scan result for $nearSphere plus equality"
            " on the non-geo key of a compound 2dsphere index"
        ),
    ),
    IndexAccessCase(
        "near_with_in_on_second_key",
        docs=_GEO_DOCS,
        indexes=[{"key": {"loc": "2dsphere", "t": 1}, "name": "loc_t"}],
        command_name="find",
        args={
            "filter": {
                "loc": {
                    "$near": {
                        "$geometry": {"type": "Point", "coordinates": [DOUBLE_ZERO, DOUBLE_ZERO]},
                        "$maxDistance": 30000,
                    }
                },
                "t": {"$in": [0, 2]},
            }
        },
        expected=[
            {"_id": 2, "loc": {"type": "Point", "coordinates": [0.1, DOUBLE_ZERO]}, "t": 2},
            {"_id": 3, "loc": {"type": "Point", "coordinates": [0.15, DOUBLE_ZERO]}, "t": 0},
            {"_id": 5, "loc": {"type": "Point", "coordinates": [0.25, DOUBLE_ZERO]}, "t": 2},
        ],
        msg=(
            "Should return the collection-scan result for $near with $maxDistance "
            "plus $in on the non-geo key"
        ),
    ),
    IndexAccessCase(
        "near_single_key_2dsphere",
        docs=_GEO_DOCS,
        indexes=[{"key": {"loc": "2dsphere"}, "name": "loc"}],
        command_name="find",
        args={
            "filter": {
                "loc": {
                    "$near": {
                        "$geometry": {"type": "Point", "coordinates": [DOUBLE_ZERO, DOUBLE_ZERO]}
                    }
                }
            },
            "limit": 3,
        },
        expected=[
            {"_id": 1, "loc": {"type": "Point", "coordinates": [0.05, DOUBLE_ZERO]}, "t": 1},
            {"_id": 2, "loc": {"type": "Point", "coordinates": [0.1, DOUBLE_ZERO]}, "t": 2},
            {"_id": 3, "loc": {"type": "Point", "coordinates": [0.15, DOUBLE_ZERO]}, "t": 0},
        ],
        msg=(
            "Should return the collection-scan result for $near on a single-key " "2dsphere index"
        ),
    ),
    IndexAccessCase(
        "near_single_key_2d",
        docs=_GEO2D_DOCS,
        indexes=[{"key": {"p": "2d"}, "name": "p_2d"}],
        command_name="find",
        args={"filter": {"p": {"$near": [DOUBLE_ZERO, DOUBLE_ZERO]}}, "limit": 3},
        expected=[
            {"_id": 1, "p": [1.0, DOUBLE_ZERO]},
            {"_id": 2, "p": [2.0, DOUBLE_ZERO]},
            {"_id": 3, "p": [3.0, DOUBLE_ZERO]},
        ],
        msg=(
            "Should return the collection-scan result for $near on a 2d index with "
            "legacy coordinates"
        ),
    ),
    IndexAccessCase(
        "equality_on_non_geo_key_only",
        docs=_GEO_DOCS,
        indexes=[{"key": {"loc": "2dsphere", "t": 1}, "name": "loc_t"}],
        command_name="find",
        args={"filter": {"t": 2}, "sort": {"_id": 1}},
        expected=[
            {"_id": 2, "loc": {"type": "Point", "coordinates": [0.1, DOUBLE_ZERO]}, "t": 2},
            {"_id": 5, "loc": {"type": "Point", "coordinates": [0.25, DOUBLE_ZERO]}, "t": 2},
            {"_id": 8, "loc": {"type": "Point", "coordinates": [0.4, DOUBLE_ZERO]}, "t": 2},
        ],
        msg=(
            "Should return the collection-scan result for an equality on the non-"
            "geo key of a compound 2dsphere index, with no geo predicate"
        ),
    ),
    IndexAccessCase(
        "nearsphere_min_and_max_distance",
        docs=_GEO_DOCS,
        indexes=[{"key": {"loc": "2dsphere"}, "name": "loc"}],
        command_name="find",
        args={
            "filter": {
                "loc": {
                    "$nearSphere": {
                        "$geometry": {"type": "Point", "coordinates": [DOUBLE_ZERO, DOUBLE_ZERO]},
                        "$minDistance": 10000,
                        "$maxDistance": 30000,
                    }
                }
            }
        },
        expected=[
            {"_id": 2, "loc": {"type": "Point", "coordinates": [0.1, DOUBLE_ZERO]}, "t": 2},
            {"_id": 3, "loc": {"type": "Point", "coordinates": [0.15, DOUBLE_ZERO]}, "t": 0},
            {"_id": 4, "loc": {"type": "Point", "coordinates": [0.2, DOUBLE_ZERO]}, "t": 1},
            {"_id": 5, "loc": {"type": "Point", "coordinates": [0.25, DOUBLE_ZERO]}, "t": 2},
        ],
        msg=(
            "Should return the collection-scan result for $nearSphere with "
            "$minDistance and $maxDistance"
        ),
    ),
    IndexAccessCase(
        "nearsphere_single_key_2dsphere",
        docs=_GEO_DOCS,
        indexes=[{"key": {"loc": "2dsphere"}, "name": "loc"}],
        command_name="find",
        args={
            "filter": {
                "loc": {
                    "$nearSphere": {
                        "$geometry": {"type": "Point", "coordinates": [0.2, DOUBLE_ZERO]}
                    }
                }
            },
            "limit": 4,
        },
        expected=[
            {"_id": 4, "loc": {"type": "Point", "coordinates": [0.2, DOUBLE_ZERO]}, "t": 1},
            {"_id": 3, "loc": {"type": "Point", "coordinates": [0.15, DOUBLE_ZERO]}, "t": 0},
            {"_id": 5, "loc": {"type": "Point", "coordinates": [0.25, DOUBLE_ZERO]}, "t": 2},
            {"_id": 2, "loc": {"type": "Point", "coordinates": [0.1, DOUBLE_ZERO]}, "t": 2},
        ],
        msg=(
            "Should return the collection-scan result for $nearSphere on a single-"
            "key 2dsphere index"
        ),
    ),
    IndexAccessCase(
        "near_and_geowithin_conjunction",
        docs=_GEO_DOCS,
        indexes=[{"key": {"loc": "2dsphere"}, "name": "loc"}],
        command_name="find",
        args={
            "filter": {
                "$and": [
                    {
                        "loc": {
                            "$near": {
                                "$geometry": {
                                    "type": "Point",
                                    "coordinates": [DOUBLE_ZERO, DOUBLE_ZERO],
                                }
                            }
                        }
                    },
                    {
                        "loc": {
                            "$geoWithin": {
                                "$geometry": {
                                    "type": "Polygon",
                                    "coordinates": [
                                        [
                                            [-0.01, -0.01],
                                            [0.21, -0.01],
                                            [0.21, 0.01],
                                            [-0.01, 0.01],
                                            [-0.01, -0.01],
                                        ]
                                    ],
                                }
                            }
                        }
                    },
                ]
            }
        },
        expected=[
            {"_id": 1, "loc": {"type": "Point", "coordinates": [0.05, DOUBLE_ZERO]}, "t": 1},
            {"_id": 2, "loc": {"type": "Point", "coordinates": [0.1, DOUBLE_ZERO]}, "t": 2},
            {"_id": 3, "loc": {"type": "Point", "coordinates": [0.15, DOUBLE_ZERO]}, "t": 0},
            {"_id": 4, "loc": {"type": "Point", "coordinates": [0.2, DOUBLE_ZERO]}, "t": 1},
        ],
        msg=(
            "Should return the collection-scan result for $near and $geoWithin on " "the same field"
        ),
    ),
    IndexAccessCase(
        "geowithin_with_regex_on_non_geo_key",
        docs=_GEO_DOCS_2,
        indexes=[{"key": {"loc": "2dsphere", "tag": 1}, "name": "loc_tag"}],
        command_name="find",
        args={
            "filter": {
                "loc": {
                    "$geoWithin": {
                        "$geometry": {
                            "type": "Polygon",
                            "coordinates": [
                                [
                                    [-0.01, -0.01],
                                    [0.21, -0.01],
                                    [0.21, 0.01],
                                    [-0.01, 0.01],
                                    [-0.01, -0.01],
                                ]
                            ],
                        }
                    }
                },
                "tag": {"$regex": "^r"},
            },
            "sort": {"_id": 1},
        },
        expected=[
            {"_id": 1, "loc": {"type": "Point", "coordinates": [0.05, DOUBLE_ZERO]}, "tag": "red"},
            {"_id": 2, "loc": {"type": "Point", "coordinates": [0.1, DOUBLE_ZERO]}, "tag": "rose"},
            {"_id": 4, "loc": {"type": "Point", "coordinates": [0.2, DOUBLE_ZERO]}, "tag": "ruby"},
        ],
        msg=(
            "Should return the collection-scan result for $geoWithin plus $regex on"
            " the non-geo key of a compound 2dsphere index"
        ),
    ),
]

GEOSPATIAL_NEAR_INDEX_PATHS_ALL_TESTS = GEO_2DSPHERE_COMPOUND_INDEX_TESTS


@pytest.mark.parametrize("test", pytest_params(GEOSPATIAL_NEAR_INDEX_PATHS_ALL_TESTS))
def test_geospatial_near_index_paths(collection, test):
    """Test geo queries on 2dsphere and 2d indexes with other predicates."""
    collection.insert_many(test.docs)
    if test.indexes:
        execute_command(collection, {"createIndexes": collection.name, "indexes": test.indexes})
    result = execute_command(collection, {test.command_name: collection.name, **test.args})
    assertSuccess(result, test.expected, msg=test.msg)
