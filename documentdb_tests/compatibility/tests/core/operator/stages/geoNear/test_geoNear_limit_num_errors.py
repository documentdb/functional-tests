"""Tests for the removed $geoNear limit and num options."""

import pytest
from pymongo import IndexModel

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import (
    GEO_NEAR_LIMIT_REMOVED_ERROR,
    GEO_NEAR_NUM_REMOVED_ERROR,
)
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_constants import BSON_TYPE_SAMPLES, BsonType

# Property [Removed Arguments]: the limit and num options are rejected for every BSON type.
TESTS_1: list[CommandTestCase] = [
    CommandTestCase(
        "limit_double",
        indexes=[IndexModel([("loc", "2dsphere")])],
        docs=[
            {"_id": 0, "loc": {"type": "Point", "coordinates": [0, 0]}},
            {"_id": 1, "loc": {"type": "Point", "coordinates": [1, 1]}},
            {"_id": 2, "loc": {"type": "Point", "coordinates": [2, 2]}},
        ],
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [
                {
                    "$geoNear": {
                        "distanceField": "dist",
                        "near": {"type": "Point", "coordinates": [0, 0]},
                        "spherical": True,
                        "limit": BSON_TYPE_SAMPLES[BsonType.DOUBLE],
                    }
                }
            ],
            "cursor": {},
        },
        error_code=GEO_NEAR_LIMIT_REMOVED_ERROR,
        msg="Should reject the removed limit option given as a double",
    ),
    CommandTestCase(
        "limit_string",
        indexes=[IndexModel([("loc", "2dsphere")])],
        docs=[
            {"_id": 0, "loc": {"type": "Point", "coordinates": [0, 0]}},
            {"_id": 1, "loc": {"type": "Point", "coordinates": [1, 1]}},
            {"_id": 2, "loc": {"type": "Point", "coordinates": [2, 2]}},
        ],
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [
                {
                    "$geoNear": {
                        "distanceField": "dist",
                        "near": {"type": "Point", "coordinates": [0, 0]},
                        "spherical": True,
                        "limit": BSON_TYPE_SAMPLES[BsonType.STRING],
                    }
                }
            ],
            "cursor": {},
        },
        error_code=GEO_NEAR_LIMIT_REMOVED_ERROR,
        msg="Should reject the removed limit option given as a string",
    ),
    CommandTestCase(
        "limit_object",
        indexes=[IndexModel([("loc", "2dsphere")])],
        docs=[
            {"_id": 0, "loc": {"type": "Point", "coordinates": [0, 0]}},
            {"_id": 1, "loc": {"type": "Point", "coordinates": [1, 1]}},
            {"_id": 2, "loc": {"type": "Point", "coordinates": [2, 2]}},
        ],
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [
                {
                    "$geoNear": {
                        "distanceField": "dist",
                        "near": {"type": "Point", "coordinates": [0, 0]},
                        "spherical": True,
                        "limit": BSON_TYPE_SAMPLES[BsonType.OBJECT],
                    }
                }
            ],
            "cursor": {},
        },
        error_code=GEO_NEAR_LIMIT_REMOVED_ERROR,
        msg="Should reject the removed limit option given as an object",
    ),
    CommandTestCase(
        "limit_array",
        indexes=[IndexModel([("loc", "2dsphere")])],
        docs=[
            {"_id": 0, "loc": {"type": "Point", "coordinates": [0, 0]}},
            {"_id": 1, "loc": {"type": "Point", "coordinates": [1, 1]}},
            {"_id": 2, "loc": {"type": "Point", "coordinates": [2, 2]}},
        ],
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [
                {
                    "$geoNear": {
                        "distanceField": "dist",
                        "near": {"type": "Point", "coordinates": [0, 0]},
                        "spherical": True,
                        "limit": BSON_TYPE_SAMPLES[BsonType.ARRAY],
                    }
                }
            ],
            "cursor": {},
        },
        error_code=GEO_NEAR_LIMIT_REMOVED_ERROR,
        msg="Should reject the removed limit option given as an array",
    ),
    CommandTestCase(
        "limit_bin_data",
        indexes=[IndexModel([("loc", "2dsphere")])],
        docs=[
            {"_id": 0, "loc": {"type": "Point", "coordinates": [0, 0]}},
            {"_id": 1, "loc": {"type": "Point", "coordinates": [1, 1]}},
            {"_id": 2, "loc": {"type": "Point", "coordinates": [2, 2]}},
        ],
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [
                {
                    "$geoNear": {
                        "distanceField": "dist",
                        "near": {"type": "Point", "coordinates": [0, 0]},
                        "spherical": True,
                        "limit": BSON_TYPE_SAMPLES[BsonType.BIN_DATA],
                    }
                }
            ],
            "cursor": {},
        },
        error_code=GEO_NEAR_LIMIT_REMOVED_ERROR,
        msg="Should reject the removed limit option given as a bin_data",
    ),
    CommandTestCase(
        "limit_object_id",
        indexes=[IndexModel([("loc", "2dsphere")])],
        docs=[
            {"_id": 0, "loc": {"type": "Point", "coordinates": [0, 0]}},
            {"_id": 1, "loc": {"type": "Point", "coordinates": [1, 1]}},
            {"_id": 2, "loc": {"type": "Point", "coordinates": [2, 2]}},
        ],
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [
                {
                    "$geoNear": {
                        "distanceField": "dist",
                        "near": {"type": "Point", "coordinates": [0, 0]},
                        "spherical": True,
                        "limit": BSON_TYPE_SAMPLES[BsonType.OBJECT_ID],
                    }
                }
            ],
            "cursor": {},
        },
        error_code=GEO_NEAR_LIMIT_REMOVED_ERROR,
        msg="Should reject the removed limit option given as an object_id",
    ),
    CommandTestCase(
        "limit_bool",
        indexes=[IndexModel([("loc", "2dsphere")])],
        docs=[
            {"_id": 0, "loc": {"type": "Point", "coordinates": [0, 0]}},
            {"_id": 1, "loc": {"type": "Point", "coordinates": [1, 1]}},
            {"_id": 2, "loc": {"type": "Point", "coordinates": [2, 2]}},
        ],
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [
                {
                    "$geoNear": {
                        "distanceField": "dist",
                        "near": {"type": "Point", "coordinates": [0, 0]},
                        "spherical": True,
                        "limit": BSON_TYPE_SAMPLES[BsonType.BOOL],
                    }
                }
            ],
            "cursor": {},
        },
        error_code=GEO_NEAR_LIMIT_REMOVED_ERROR,
        msg="Should reject the removed limit option given as a bool",
    ),
    CommandTestCase(
        "limit_date",
        indexes=[IndexModel([("loc", "2dsphere")])],
        docs=[
            {"_id": 0, "loc": {"type": "Point", "coordinates": [0, 0]}},
            {"_id": 1, "loc": {"type": "Point", "coordinates": [1, 1]}},
            {"_id": 2, "loc": {"type": "Point", "coordinates": [2, 2]}},
        ],
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [
                {
                    "$geoNear": {
                        "distanceField": "dist",
                        "near": {"type": "Point", "coordinates": [0, 0]},
                        "spherical": True,
                        "limit": BSON_TYPE_SAMPLES[BsonType.DATE],
                    }
                }
            ],
            "cursor": {},
        },
        error_code=GEO_NEAR_LIMIT_REMOVED_ERROR,
        msg="Should reject the removed limit option given as a date",
    ),
    CommandTestCase(
        "limit_null",
        indexes=[IndexModel([("loc", "2dsphere")])],
        docs=[
            {"_id": 0, "loc": {"type": "Point", "coordinates": [0, 0]}},
            {"_id": 1, "loc": {"type": "Point", "coordinates": [1, 1]}},
            {"_id": 2, "loc": {"type": "Point", "coordinates": [2, 2]}},
        ],
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [
                {
                    "$geoNear": {
                        "distanceField": "dist",
                        "near": {"type": "Point", "coordinates": [0, 0]},
                        "spherical": True,
                        "limit": BSON_TYPE_SAMPLES[BsonType.NULL],
                    }
                }
            ],
            "cursor": {},
        },
        error_code=GEO_NEAR_LIMIT_REMOVED_ERROR,
        msg="Should reject the removed limit option given as a null",
    ),
    CommandTestCase(
        "limit_regex",
        indexes=[IndexModel([("loc", "2dsphere")])],
        docs=[
            {"_id": 0, "loc": {"type": "Point", "coordinates": [0, 0]}},
            {"_id": 1, "loc": {"type": "Point", "coordinates": [1, 1]}},
            {"_id": 2, "loc": {"type": "Point", "coordinates": [2, 2]}},
        ],
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [
                {
                    "$geoNear": {
                        "distanceField": "dist",
                        "near": {"type": "Point", "coordinates": [0, 0]},
                        "spherical": True,
                        "limit": BSON_TYPE_SAMPLES[BsonType.REGEX],
                    }
                }
            ],
            "cursor": {},
        },
        error_code=GEO_NEAR_LIMIT_REMOVED_ERROR,
        msg="Should reject the removed limit option given as a regex",
    ),
    CommandTestCase(
        "limit_javascript",
        indexes=[IndexModel([("loc", "2dsphere")])],
        docs=[
            {"_id": 0, "loc": {"type": "Point", "coordinates": [0, 0]}},
            {"_id": 1, "loc": {"type": "Point", "coordinates": [1, 1]}},
            {"_id": 2, "loc": {"type": "Point", "coordinates": [2, 2]}},
        ],
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [
                {
                    "$geoNear": {
                        "distanceField": "dist",
                        "near": {"type": "Point", "coordinates": [0, 0]},
                        "spherical": True,
                        "limit": BSON_TYPE_SAMPLES[BsonType.JAVASCRIPT],
                    }
                }
            ],
            "cursor": {},
        },
        error_code=GEO_NEAR_LIMIT_REMOVED_ERROR,
        msg="Should reject the removed limit option given as a javascript",
    ),
    CommandTestCase(
        "limit_int",
        indexes=[IndexModel([("loc", "2dsphere")])],
        docs=[
            {"_id": 0, "loc": {"type": "Point", "coordinates": [0, 0]}},
            {"_id": 1, "loc": {"type": "Point", "coordinates": [1, 1]}},
            {"_id": 2, "loc": {"type": "Point", "coordinates": [2, 2]}},
        ],
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [
                {
                    "$geoNear": {
                        "distanceField": "dist",
                        "near": {"type": "Point", "coordinates": [0, 0]},
                        "spherical": True,
                        "limit": BSON_TYPE_SAMPLES[BsonType.INT],
                    }
                }
            ],
            "cursor": {},
        },
        error_code=GEO_NEAR_LIMIT_REMOVED_ERROR,
        msg="Should reject the removed limit option given as an int",
    ),
    CommandTestCase(
        "limit_timestamp",
        indexes=[IndexModel([("loc", "2dsphere")])],
        docs=[
            {"_id": 0, "loc": {"type": "Point", "coordinates": [0, 0]}},
            {"_id": 1, "loc": {"type": "Point", "coordinates": [1, 1]}},
            {"_id": 2, "loc": {"type": "Point", "coordinates": [2, 2]}},
        ],
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [
                {
                    "$geoNear": {
                        "distanceField": "dist",
                        "near": {"type": "Point", "coordinates": [0, 0]},
                        "spherical": True,
                        "limit": BSON_TYPE_SAMPLES[BsonType.TIMESTAMP],
                    }
                }
            ],
            "cursor": {},
        },
        error_code=GEO_NEAR_LIMIT_REMOVED_ERROR,
        msg="Should reject the removed limit option given as a timestamp",
    ),
    CommandTestCase(
        "limit_long",
        indexes=[IndexModel([("loc", "2dsphere")])],
        docs=[
            {"_id": 0, "loc": {"type": "Point", "coordinates": [0, 0]}},
            {"_id": 1, "loc": {"type": "Point", "coordinates": [1, 1]}},
            {"_id": 2, "loc": {"type": "Point", "coordinates": [2, 2]}},
        ],
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [
                {
                    "$geoNear": {
                        "distanceField": "dist",
                        "near": {"type": "Point", "coordinates": [0, 0]},
                        "spherical": True,
                        "limit": BSON_TYPE_SAMPLES[BsonType.LONG],
                    }
                }
            ],
            "cursor": {},
        },
        error_code=GEO_NEAR_LIMIT_REMOVED_ERROR,
        msg="Should reject the removed limit option given as a long",
    ),
    CommandTestCase(
        "limit_decimal",
        indexes=[IndexModel([("loc", "2dsphere")])],
        docs=[
            {"_id": 0, "loc": {"type": "Point", "coordinates": [0, 0]}},
            {"_id": 1, "loc": {"type": "Point", "coordinates": [1, 1]}},
            {"_id": 2, "loc": {"type": "Point", "coordinates": [2, 2]}},
        ],
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [
                {
                    "$geoNear": {
                        "distanceField": "dist",
                        "near": {"type": "Point", "coordinates": [0, 0]},
                        "spherical": True,
                        "limit": BSON_TYPE_SAMPLES[BsonType.DECIMAL],
                    }
                }
            ],
            "cursor": {},
        },
        error_code=GEO_NEAR_LIMIT_REMOVED_ERROR,
        msg="Should reject the removed limit option given as a decimal",
    ),
    CommandTestCase(
        "limit_min_key",
        indexes=[IndexModel([("loc", "2dsphere")])],
        docs=[
            {"_id": 0, "loc": {"type": "Point", "coordinates": [0, 0]}},
            {"_id": 1, "loc": {"type": "Point", "coordinates": [1, 1]}},
            {"_id": 2, "loc": {"type": "Point", "coordinates": [2, 2]}},
        ],
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [
                {
                    "$geoNear": {
                        "distanceField": "dist",
                        "near": {"type": "Point", "coordinates": [0, 0]},
                        "spherical": True,
                        "limit": BSON_TYPE_SAMPLES[BsonType.MIN_KEY],
                    }
                }
            ],
            "cursor": {},
        },
        error_code=GEO_NEAR_LIMIT_REMOVED_ERROR,
        msg="Should reject the removed limit option given as a min_key",
    ),
    CommandTestCase(
        "limit_max_key",
        indexes=[IndexModel([("loc", "2dsphere")])],
        docs=[
            {"_id": 0, "loc": {"type": "Point", "coordinates": [0, 0]}},
            {"_id": 1, "loc": {"type": "Point", "coordinates": [1, 1]}},
            {"_id": 2, "loc": {"type": "Point", "coordinates": [2, 2]}},
        ],
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [
                {
                    "$geoNear": {
                        "distanceField": "dist",
                        "near": {"type": "Point", "coordinates": [0, 0]},
                        "spherical": True,
                        "limit": BSON_TYPE_SAMPLES[BsonType.MAX_KEY],
                    }
                }
            ],
            "cursor": {},
        },
        error_code=GEO_NEAR_LIMIT_REMOVED_ERROR,
        msg="Should reject the removed limit option given as a max_key",
    ),
    CommandTestCase(
        "num_double",
        indexes=[IndexModel([("loc", "2dsphere")])],
        docs=[
            {"_id": 0, "loc": {"type": "Point", "coordinates": [0, 0]}},
            {"_id": 1, "loc": {"type": "Point", "coordinates": [1, 1]}},
            {"_id": 2, "loc": {"type": "Point", "coordinates": [2, 2]}},
        ],
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [
                {
                    "$geoNear": {
                        "distanceField": "dist",
                        "near": {"type": "Point", "coordinates": [0, 0]},
                        "spherical": True,
                        "num": BSON_TYPE_SAMPLES[BsonType.DOUBLE],
                    }
                }
            ],
            "cursor": {},
        },
        error_code=GEO_NEAR_NUM_REMOVED_ERROR,
        msg="Should reject the removed num option given as a double",
    ),
    CommandTestCase(
        "num_string",
        indexes=[IndexModel([("loc", "2dsphere")])],
        docs=[
            {"_id": 0, "loc": {"type": "Point", "coordinates": [0, 0]}},
            {"_id": 1, "loc": {"type": "Point", "coordinates": [1, 1]}},
            {"_id": 2, "loc": {"type": "Point", "coordinates": [2, 2]}},
        ],
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [
                {
                    "$geoNear": {
                        "distanceField": "dist",
                        "near": {"type": "Point", "coordinates": [0, 0]},
                        "spherical": True,
                        "num": BSON_TYPE_SAMPLES[BsonType.STRING],
                    }
                }
            ],
            "cursor": {},
        },
        error_code=GEO_NEAR_NUM_REMOVED_ERROR,
        msg="Should reject the removed num option given as a string",
    ),
    CommandTestCase(
        "num_object",
        indexes=[IndexModel([("loc", "2dsphere")])],
        docs=[
            {"_id": 0, "loc": {"type": "Point", "coordinates": [0, 0]}},
            {"_id": 1, "loc": {"type": "Point", "coordinates": [1, 1]}},
            {"_id": 2, "loc": {"type": "Point", "coordinates": [2, 2]}},
        ],
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [
                {
                    "$geoNear": {
                        "distanceField": "dist",
                        "near": {"type": "Point", "coordinates": [0, 0]},
                        "spherical": True,
                        "num": BSON_TYPE_SAMPLES[BsonType.OBJECT],
                    }
                }
            ],
            "cursor": {},
        },
        error_code=GEO_NEAR_NUM_REMOVED_ERROR,
        msg="Should reject the removed num option given as an object",
    ),
    CommandTestCase(
        "num_array",
        indexes=[IndexModel([("loc", "2dsphere")])],
        docs=[
            {"_id": 0, "loc": {"type": "Point", "coordinates": [0, 0]}},
            {"_id": 1, "loc": {"type": "Point", "coordinates": [1, 1]}},
            {"_id": 2, "loc": {"type": "Point", "coordinates": [2, 2]}},
        ],
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [
                {
                    "$geoNear": {
                        "distanceField": "dist",
                        "near": {"type": "Point", "coordinates": [0, 0]},
                        "spherical": True,
                        "num": BSON_TYPE_SAMPLES[BsonType.ARRAY],
                    }
                }
            ],
            "cursor": {},
        },
        error_code=GEO_NEAR_NUM_REMOVED_ERROR,
        msg="Should reject the removed num option given as an array",
    ),
    CommandTestCase(
        "num_bin_data",
        indexes=[IndexModel([("loc", "2dsphere")])],
        docs=[
            {"_id": 0, "loc": {"type": "Point", "coordinates": [0, 0]}},
            {"_id": 1, "loc": {"type": "Point", "coordinates": [1, 1]}},
            {"_id": 2, "loc": {"type": "Point", "coordinates": [2, 2]}},
        ],
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [
                {
                    "$geoNear": {
                        "distanceField": "dist",
                        "near": {"type": "Point", "coordinates": [0, 0]},
                        "spherical": True,
                        "num": BSON_TYPE_SAMPLES[BsonType.BIN_DATA],
                    }
                }
            ],
            "cursor": {},
        },
        error_code=GEO_NEAR_NUM_REMOVED_ERROR,
        msg="Should reject the removed num option given as a bin_data",
    ),
    CommandTestCase(
        "num_object_id",
        indexes=[IndexModel([("loc", "2dsphere")])],
        docs=[
            {"_id": 0, "loc": {"type": "Point", "coordinates": [0, 0]}},
            {"_id": 1, "loc": {"type": "Point", "coordinates": [1, 1]}},
            {"_id": 2, "loc": {"type": "Point", "coordinates": [2, 2]}},
        ],
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [
                {
                    "$geoNear": {
                        "distanceField": "dist",
                        "near": {"type": "Point", "coordinates": [0, 0]},
                        "spherical": True,
                        "num": BSON_TYPE_SAMPLES[BsonType.OBJECT_ID],
                    }
                }
            ],
            "cursor": {},
        },
        error_code=GEO_NEAR_NUM_REMOVED_ERROR,
        msg="Should reject the removed num option given as an object_id",
    ),
    CommandTestCase(
        "num_bool",
        indexes=[IndexModel([("loc", "2dsphere")])],
        docs=[
            {"_id": 0, "loc": {"type": "Point", "coordinates": [0, 0]}},
            {"_id": 1, "loc": {"type": "Point", "coordinates": [1, 1]}},
            {"_id": 2, "loc": {"type": "Point", "coordinates": [2, 2]}},
        ],
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [
                {
                    "$geoNear": {
                        "distanceField": "dist",
                        "near": {"type": "Point", "coordinates": [0, 0]},
                        "spherical": True,
                        "num": BSON_TYPE_SAMPLES[BsonType.BOOL],
                    }
                }
            ],
            "cursor": {},
        },
        error_code=GEO_NEAR_NUM_REMOVED_ERROR,
        msg="Should reject the removed num option given as a bool",
    ),
    CommandTestCase(
        "num_date",
        indexes=[IndexModel([("loc", "2dsphere")])],
        docs=[
            {"_id": 0, "loc": {"type": "Point", "coordinates": [0, 0]}},
            {"_id": 1, "loc": {"type": "Point", "coordinates": [1, 1]}},
            {"_id": 2, "loc": {"type": "Point", "coordinates": [2, 2]}},
        ],
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [
                {
                    "$geoNear": {
                        "distanceField": "dist",
                        "near": {"type": "Point", "coordinates": [0, 0]},
                        "spherical": True,
                        "num": BSON_TYPE_SAMPLES[BsonType.DATE],
                    }
                }
            ],
            "cursor": {},
        },
        error_code=GEO_NEAR_NUM_REMOVED_ERROR,
        msg="Should reject the removed num option given as a date",
    ),
    CommandTestCase(
        "num_null",
        indexes=[IndexModel([("loc", "2dsphere")])],
        docs=[
            {"_id": 0, "loc": {"type": "Point", "coordinates": [0, 0]}},
            {"_id": 1, "loc": {"type": "Point", "coordinates": [1, 1]}},
            {"_id": 2, "loc": {"type": "Point", "coordinates": [2, 2]}},
        ],
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [
                {
                    "$geoNear": {
                        "distanceField": "dist",
                        "near": {"type": "Point", "coordinates": [0, 0]},
                        "spherical": True,
                        "num": BSON_TYPE_SAMPLES[BsonType.NULL],
                    }
                }
            ],
            "cursor": {},
        },
        error_code=GEO_NEAR_NUM_REMOVED_ERROR,
        msg="Should reject the removed num option given as a null",
    ),
    CommandTestCase(
        "num_regex",
        indexes=[IndexModel([("loc", "2dsphere")])],
        docs=[
            {"_id": 0, "loc": {"type": "Point", "coordinates": [0, 0]}},
            {"_id": 1, "loc": {"type": "Point", "coordinates": [1, 1]}},
            {"_id": 2, "loc": {"type": "Point", "coordinates": [2, 2]}},
        ],
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [
                {
                    "$geoNear": {
                        "distanceField": "dist",
                        "near": {"type": "Point", "coordinates": [0, 0]},
                        "spherical": True,
                        "num": BSON_TYPE_SAMPLES[BsonType.REGEX],
                    }
                }
            ],
            "cursor": {},
        },
        error_code=GEO_NEAR_NUM_REMOVED_ERROR,
        msg="Should reject the removed num option given as a regex",
    ),
    CommandTestCase(
        "num_javascript",
        indexes=[IndexModel([("loc", "2dsphere")])],
        docs=[
            {"_id": 0, "loc": {"type": "Point", "coordinates": [0, 0]}},
            {"_id": 1, "loc": {"type": "Point", "coordinates": [1, 1]}},
            {"_id": 2, "loc": {"type": "Point", "coordinates": [2, 2]}},
        ],
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [
                {
                    "$geoNear": {
                        "distanceField": "dist",
                        "near": {"type": "Point", "coordinates": [0, 0]},
                        "spherical": True,
                        "num": BSON_TYPE_SAMPLES[BsonType.JAVASCRIPT],
                    }
                }
            ],
            "cursor": {},
        },
        error_code=GEO_NEAR_NUM_REMOVED_ERROR,
        msg="Should reject the removed num option given as a javascript",
    ),
    CommandTestCase(
        "num_int",
        indexes=[IndexModel([("loc", "2dsphere")])],
        docs=[
            {"_id": 0, "loc": {"type": "Point", "coordinates": [0, 0]}},
            {"_id": 1, "loc": {"type": "Point", "coordinates": [1, 1]}},
            {"_id": 2, "loc": {"type": "Point", "coordinates": [2, 2]}},
        ],
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [
                {
                    "$geoNear": {
                        "distanceField": "dist",
                        "near": {"type": "Point", "coordinates": [0, 0]},
                        "spherical": True,
                        "num": BSON_TYPE_SAMPLES[BsonType.INT],
                    }
                }
            ],
            "cursor": {},
        },
        error_code=GEO_NEAR_NUM_REMOVED_ERROR,
        msg="Should reject the removed num option given as an int",
    ),
    CommandTestCase(
        "num_timestamp",
        indexes=[IndexModel([("loc", "2dsphere")])],
        docs=[
            {"_id": 0, "loc": {"type": "Point", "coordinates": [0, 0]}},
            {"_id": 1, "loc": {"type": "Point", "coordinates": [1, 1]}},
            {"_id": 2, "loc": {"type": "Point", "coordinates": [2, 2]}},
        ],
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [
                {
                    "$geoNear": {
                        "distanceField": "dist",
                        "near": {"type": "Point", "coordinates": [0, 0]},
                        "spherical": True,
                        "num": BSON_TYPE_SAMPLES[BsonType.TIMESTAMP],
                    }
                }
            ],
            "cursor": {},
        },
        error_code=GEO_NEAR_NUM_REMOVED_ERROR,
        msg="Should reject the removed num option given as a timestamp",
    ),
    CommandTestCase(
        "num_long",
        indexes=[IndexModel([("loc", "2dsphere")])],
        docs=[
            {"_id": 0, "loc": {"type": "Point", "coordinates": [0, 0]}},
            {"_id": 1, "loc": {"type": "Point", "coordinates": [1, 1]}},
            {"_id": 2, "loc": {"type": "Point", "coordinates": [2, 2]}},
        ],
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [
                {
                    "$geoNear": {
                        "distanceField": "dist",
                        "near": {"type": "Point", "coordinates": [0, 0]},
                        "spherical": True,
                        "num": BSON_TYPE_SAMPLES[BsonType.LONG],
                    }
                }
            ],
            "cursor": {},
        },
        error_code=GEO_NEAR_NUM_REMOVED_ERROR,
        msg="Should reject the removed num option given as a long",
    ),
    CommandTestCase(
        "num_decimal",
        indexes=[IndexModel([("loc", "2dsphere")])],
        docs=[
            {"_id": 0, "loc": {"type": "Point", "coordinates": [0, 0]}},
            {"_id": 1, "loc": {"type": "Point", "coordinates": [1, 1]}},
            {"_id": 2, "loc": {"type": "Point", "coordinates": [2, 2]}},
        ],
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [
                {
                    "$geoNear": {
                        "distanceField": "dist",
                        "near": {"type": "Point", "coordinates": [0, 0]},
                        "spherical": True,
                        "num": BSON_TYPE_SAMPLES[BsonType.DECIMAL],
                    }
                }
            ],
            "cursor": {},
        },
        error_code=GEO_NEAR_NUM_REMOVED_ERROR,
        msg="Should reject the removed num option given as a decimal",
    ),
    CommandTestCase(
        "num_min_key",
        indexes=[IndexModel([("loc", "2dsphere")])],
        docs=[
            {"_id": 0, "loc": {"type": "Point", "coordinates": [0, 0]}},
            {"_id": 1, "loc": {"type": "Point", "coordinates": [1, 1]}},
            {"_id": 2, "loc": {"type": "Point", "coordinates": [2, 2]}},
        ],
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [
                {
                    "$geoNear": {
                        "distanceField": "dist",
                        "near": {"type": "Point", "coordinates": [0, 0]},
                        "spherical": True,
                        "num": BSON_TYPE_SAMPLES[BsonType.MIN_KEY],
                    }
                }
            ],
            "cursor": {},
        },
        error_code=GEO_NEAR_NUM_REMOVED_ERROR,
        msg="Should reject the removed num option given as a min_key",
    ),
    CommandTestCase(
        "num_max_key",
        indexes=[IndexModel([("loc", "2dsphere")])],
        docs=[
            {"_id": 0, "loc": {"type": "Point", "coordinates": [0, 0]}},
            {"_id": 1, "loc": {"type": "Point", "coordinates": [1, 1]}},
            {"_id": 2, "loc": {"type": "Point", "coordinates": [2, 2]}},
        ],
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [
                {
                    "$geoNear": {
                        "distanceField": "dist",
                        "near": {"type": "Point", "coordinates": [0, 0]},
                        "spherical": True,
                        "num": BSON_TYPE_SAMPLES[BsonType.MAX_KEY],
                    }
                }
            ],
            "cursor": {},
        },
        error_code=GEO_NEAR_NUM_REMOVED_ERROR,
        msg="Should reject the removed num option given as a max_key",
    ),
]

ALL_TESTS = TESTS_1


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_geoNear_limit_num_errors(database_client, collection, test):
    """Tests for the removed $geoNear limit and num options."""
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
