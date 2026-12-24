"""Tests for the value types of the $geoNear spherical option."""

import pytest
from pymongo import IndexModel

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import (
    NO_QUERY_EXECUTION_PLANS_ERROR,
)
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_constants import BSON_TYPE_SAMPLES, BsonType

# Property [spherical Value Types]: the spherical option is read as a truth flag for every BSON
# type when the near point is a legacy pair over a 2dsphere index.
TESTS_1: list[CommandTestCase] = [
    CommandTestCase(
        "spherical_double",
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
                        "near": [0, 0],
                        "spherical": BSON_TYPE_SAMPLES[BsonType.DOUBLE],
                    }
                },
                {"$sort": {"_id": 1}},
                {"$project": {"in_radians": {"$lt": ["$dist", 1]}}},
            ],
            "cursor": {},
        },
        expected=[
            {"_id": 0, "in_radians": True},
            {"_id": 1, "in_radians": True},
            {"_id": 2, "in_radians": True},
        ],
        msg="Should read a double spherical value as a truth flag with a legacy near point",
    ),
    CommandTestCase(
        "spherical_string",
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
                        "near": [0, 0],
                        "spherical": BSON_TYPE_SAMPLES[BsonType.STRING],
                    }
                },
                {"$sort": {"_id": 1}},
                {"$project": {"in_radians": {"$lt": ["$dist", 1]}}},
            ],
            "cursor": {},
        },
        expected=[
            {"_id": 0, "in_radians": True},
            {"_id": 1, "in_radians": True},
            {"_id": 2, "in_radians": True},
        ],
        msg="Should read a string spherical value as a truth flag with a legacy near point",
    ),
    CommandTestCase(
        "spherical_object",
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
                        "near": [0, 0],
                        "spherical": BSON_TYPE_SAMPLES[BsonType.OBJECT],
                    }
                },
                {"$sort": {"_id": 1}},
                {"$project": {"in_radians": {"$lt": ["$dist", 1]}}},
            ],
            "cursor": {},
        },
        expected=[
            {"_id": 0, "in_radians": True},
            {"_id": 1, "in_radians": True},
            {"_id": 2, "in_radians": True},
        ],
        msg="Should read an object spherical value as a truth flag with a legacy near point",
    ),
    CommandTestCase(
        "spherical_array",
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
                        "near": [0, 0],
                        "spherical": BSON_TYPE_SAMPLES[BsonType.ARRAY],
                    }
                },
                {"$sort": {"_id": 1}},
                {"$project": {"in_radians": {"$lt": ["$dist", 1]}}},
            ],
            "cursor": {},
        },
        expected=[
            {"_id": 0, "in_radians": True},
            {"_id": 1, "in_radians": True},
            {"_id": 2, "in_radians": True},
        ],
        msg="Should read an array spherical value as a truth flag with a legacy near point",
    ),
    CommandTestCase(
        "spherical_bin_data",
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
                        "near": [0, 0],
                        "spherical": BSON_TYPE_SAMPLES[BsonType.BIN_DATA],
                    }
                },
                {"$sort": {"_id": 1}},
                {"$project": {"in_radians": {"$lt": ["$dist", 1]}}},
            ],
            "cursor": {},
        },
        expected=[
            {"_id": 0, "in_radians": True},
            {"_id": 1, "in_radians": True},
            {"_id": 2, "in_radians": True},
        ],
        msg="Should read a bin_data spherical value as a truth flag with a legacy near point",
    ),
    CommandTestCase(
        "spherical_object_id",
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
                        "near": [0, 0],
                        "spherical": BSON_TYPE_SAMPLES[BsonType.OBJECT_ID],
                    }
                },
                {"$sort": {"_id": 1}},
                {"$project": {"in_radians": {"$lt": ["$dist", 1]}}},
            ],
            "cursor": {},
        },
        expected=[
            {"_id": 0, "in_radians": True},
            {"_id": 1, "in_radians": True},
            {"_id": 2, "in_radians": True},
        ],
        msg=("Should read an object_id spherical value as a truth flag with a legacy near point"),
    ),
    CommandTestCase(
        "spherical_bool",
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
                        "near": [0, 0],
                        "spherical": BSON_TYPE_SAMPLES[BsonType.BOOL],
                    }
                },
                {"$sort": {"_id": 1}},
                {"$project": {"in_radians": {"$lt": ["$dist", 1]}}},
            ],
            "cursor": {},
        },
        expected=[
            {"_id": 0, "in_radians": True},
            {"_id": 1, "in_radians": True},
            {"_id": 2, "in_radians": True},
        ],
        msg="Should read a bool spherical value as a truth flag with a legacy near point",
    ),
    CommandTestCase(
        "spherical_date",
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
                        "near": [0, 0],
                        "spherical": BSON_TYPE_SAMPLES[BsonType.DATE],
                    }
                },
                {"$sort": {"_id": 1}},
                {"$project": {"in_radians": {"$lt": ["$dist", 1]}}},
            ],
            "cursor": {},
        },
        expected=[
            {"_id": 0, "in_radians": True},
            {"_id": 1, "in_radians": True},
            {"_id": 2, "in_radians": True},
        ],
        msg="Should read a date spherical value as a truth flag with a legacy near point",
    ),
    CommandTestCase(
        "spherical_null",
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
                        "near": [0, 0],
                        "spherical": BSON_TYPE_SAMPLES[BsonType.NULL],
                    }
                },
                {"$sort": {"_id": 1}},
                {"$project": {"in_radians": {"$lt": ["$dist", 1]}}},
            ],
            "cursor": {},
        },
        error_code=NO_QUERY_EXECUTION_PLANS_ERROR,
        msg="Should read a null spherical value as a truth flag with a legacy near point",
    ),
    CommandTestCase(
        "spherical_regex",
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
                        "near": [0, 0],
                        "spherical": BSON_TYPE_SAMPLES[BsonType.REGEX],
                    }
                },
                {"$sort": {"_id": 1}},
                {"$project": {"in_radians": {"$lt": ["$dist", 1]}}},
            ],
            "cursor": {},
        },
        expected=[
            {"_id": 0, "in_radians": True},
            {"_id": 1, "in_radians": True},
            {"_id": 2, "in_radians": True},
        ],
        msg="Should read a regex spherical value as a truth flag with a legacy near point",
    ),
    CommandTestCase(
        "spherical_javascript",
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
                        "near": [0, 0],
                        "spherical": BSON_TYPE_SAMPLES[BsonType.JAVASCRIPT],
                    }
                },
                {"$sort": {"_id": 1}},
                {"$project": {"in_radians": {"$lt": ["$dist", 1]}}},
            ],
            "cursor": {},
        },
        expected=[
            {"_id": 0, "in_radians": True},
            {"_id": 1, "in_radians": True},
            {"_id": 2, "in_radians": True},
        ],
        msg=("Should read a javascript spherical value as a truth flag with a legacy near point"),
    ),
    CommandTestCase(
        "spherical_int",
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
                        "near": [0, 0],
                        "spherical": BSON_TYPE_SAMPLES[BsonType.INT],
                    }
                },
                {"$sort": {"_id": 1}},
                {"$project": {"in_radians": {"$lt": ["$dist", 1]}}},
            ],
            "cursor": {},
        },
        expected=[
            {"_id": 0, "in_radians": True},
            {"_id": 1, "in_radians": True},
            {"_id": 2, "in_radians": True},
        ],
        msg="Should read an int spherical value as a truth flag with a legacy near point",
    ),
    CommandTestCase(
        "spherical_timestamp",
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
                        "near": [0, 0],
                        "spherical": BSON_TYPE_SAMPLES[BsonType.TIMESTAMP],
                    }
                },
                {"$sort": {"_id": 1}},
                {"$project": {"in_radians": {"$lt": ["$dist", 1]}}},
            ],
            "cursor": {},
        },
        expected=[
            {"_id": 0, "in_radians": True},
            {"_id": 1, "in_radians": True},
            {"_id": 2, "in_radians": True},
        ],
        msg="Should read a timestamp spherical value as a truth flag with a legacy near point",
    ),
    CommandTestCase(
        "spherical_long",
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
                        "near": [0, 0],
                        "spherical": BSON_TYPE_SAMPLES[BsonType.LONG],
                    }
                },
                {"$sort": {"_id": 1}},
                {"$project": {"in_radians": {"$lt": ["$dist", 1]}}},
            ],
            "cursor": {},
        },
        expected=[
            {"_id": 0, "in_radians": True},
            {"_id": 1, "in_radians": True},
            {"_id": 2, "in_radians": True},
        ],
        msg="Should read a long spherical value as a truth flag with a legacy near point",
    ),
    CommandTestCase(
        "spherical_decimal",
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
                        "near": [0, 0],
                        "spherical": BSON_TYPE_SAMPLES[BsonType.DECIMAL],
                    }
                },
                {"$sort": {"_id": 1}},
                {"$project": {"in_radians": {"$lt": ["$dist", 1]}}},
            ],
            "cursor": {},
        },
        expected=[
            {"_id": 0, "in_radians": True},
            {"_id": 1, "in_radians": True},
            {"_id": 2, "in_radians": True},
        ],
        msg="Should read a decimal spherical value as a truth flag with a legacy near point",
    ),
    CommandTestCase(
        "spherical_min_key",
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
                        "near": [0, 0],
                        "spherical": BSON_TYPE_SAMPLES[BsonType.MIN_KEY],
                    }
                },
                {"$sort": {"_id": 1}},
                {"$project": {"in_radians": {"$lt": ["$dist", 1]}}},
            ],
            "cursor": {},
        },
        expected=[
            {"_id": 0, "in_radians": True},
            {"_id": 1, "in_radians": True},
            {"_id": 2, "in_radians": True},
        ],
        msg="Should read a min_key spherical value as a truth flag with a legacy near point",
    ),
    CommandTestCase(
        "spherical_max_key",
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
                        "near": [0, 0],
                        "spherical": BSON_TYPE_SAMPLES[BsonType.MAX_KEY],
                    }
                },
                {"$sort": {"_id": 1}},
                {"$project": {"in_radians": {"$lt": ["$dist", 1]}}},
            ],
            "cursor": {},
        },
        expected=[
            {"_id": 0, "in_radians": True},
            {"_id": 1, "in_radians": True},
            {"_id": 2, "in_radians": True},
        ],
        msg="Should read a max_key spherical value as a truth flag with a legacy near point",
    ),
]

ALL_TESTS = TESTS_1


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_geoNear_spherical_value_types(database_client, collection, test):
    """Tests for the value types of the $geoNear spherical option."""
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
