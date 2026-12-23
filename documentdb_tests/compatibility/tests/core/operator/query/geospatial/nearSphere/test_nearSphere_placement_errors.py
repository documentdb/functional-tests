"""Tests for $nearSphere in placements that are rejected.

Covers $nearSphere under $not, $elemMatch and nested logical operators, and $nearSphere
mixed with other operators on its own field.
"""

import pytest
from bson import SON

from documentdb_tests.compatibility.tests.core.operator.query.utils.query_test_case import (
    QueryTestCase,
)
from documentdb_tests.framework.assertions import assertFailureCode
from documentdb_tests.framework.error_codes import (
    BAD_VALUE_ERROR,
    CANNOT_MIX_GEO_WITH_OTHER_OP_ERROR,
)
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

ORIGIN = {"type": "Point", "coordinates": [0, 0]}
NEAR_SPHERE = {"$nearSphere": {"$geometry": ORIGIN}}
DOCS = [
    {
        "_id": 0,
        "x": {"type": "Point", "coordinates": [1, 1]},
        "y": 1,
        "arr": [{"x": {"type": "Point", "coordinates": [1, 1]}}],
    },
    {"_id": 1, "x": {"type": "Point", "coordinates": [2, 2]}, "y": 2},
]

# Property [Rejected Placements]: $nearSphere under $not or $elemMatch, or inside an $or
# nested in $nor or a $nor nested in $or, is rejected.
REJECTED_PLACEMENT_TESTS: list[QueryTestCase] = [
    QueryTestCase(
        id="not_nearSphere",
        filter={"x": {"$not": NEAR_SPHERE}},
        error_code=BAD_VALUE_ERROR,
        msg="$nearSphere under $not should be rejected with error 2",
    ),
    QueryTestCase(
        id="and_holding_not_nearSphere",
        filter={"$and": [{"x": {"$not": NEAR_SPHERE}}, {"y": 1}]},
        error_code=BAD_VALUE_ERROR,
        msg="$nearSphere under $not inside $and should be rejected with error 2",
    ),
    QueryTestCase(
        id="or_holding_not_nearSphere",
        filter={"$or": [{"x": {"$not": NEAR_SPHERE}}, {"y": 1}]},
        error_code=BAD_VALUE_ERROR,
        msg="$nearSphere under $not inside $or should be rejected with error 2",
    ),
    QueryTestCase(
        id="nor_holding_not_nearSphere",
        filter={"$nor": [{"x": {"$not": NEAR_SPHERE}}, {"y": 1}]},
        error_code=BAD_VALUE_ERROR,
        msg="$nearSphere under $not inside $nor should be rejected with error 2",
    ),
    QueryTestCase(
        id="nor_holding_or_nearSphere",
        filter={"$nor": [{"$or": [{"x": NEAR_SPHERE}, {"y": 1}]}, {"y": 1}]},
        error_code=BAD_VALUE_ERROR,
        msg="$nearSphere in an $or inside $nor should be rejected with error 2",
    ),
    QueryTestCase(
        id="or_holding_nor_nearSphere",
        filter={"$or": [{"$nor": [{"x": NEAR_SPHERE}, {"y": 1}]}, {"y": 1}]},
        error_code=BAD_VALUE_ERROR,
        msg="$nearSphere in a $nor inside $or should be rejected with error 2",
    ),
    QueryTestCase(
        id="elemMatch_nearSphere_geometry",
        filter={"arr": {"$elemMatch": {"x": NEAR_SPHERE}}},
        error_code=BAD_VALUE_ERROR,
        msg="$nearSphere with $geometry inside $elemMatch should be rejected with error 2",
    ),
    QueryTestCase(
        id="elemMatch_nearSphere_point",
        filter={"arr": {"$elemMatch": {"x": {"$nearSphere": ORIGIN}}}},
        error_code=BAD_VALUE_ERROR,
        msg="$nearSphere with a GeoJSON point inside $elemMatch should be rejected with error 2",
    ),
    QueryTestCase(
        id="nested_elemMatch_nearSphere_point",
        filter={"arr": {"$elemMatch": {"x": {"$elemMatch": {"f": {"$nearSphere": ORIGIN}}}}}},
        error_code=BAD_VALUE_ERROR,
        msg="$nearSphere inside a nested $elemMatch should be rejected with error 2",
    ),
]

# Property [Same Field Operators]: $nearSphere cannot share its field document with
# another operator; an operator before it is rejected with error 2, and one after it
# (after any distance specifiers) with error 34413.
SAME_FIELD_OPERATOR_TESTS: list[QueryTestCase] = [
    QueryTestCase(
        id="eq_before_nearSphere",
        filter={"x": SON([("$eq", ORIGIN), ("$nearSphere", ORIGIN)])},
        error_code=BAD_VALUE_ERROR,
        msg="$eq before $nearSphere on one field should be rejected with error 2",
    ),
    QueryTestCase(
        id="nearSphere_then_eq",
        filter={"x": SON([("$nearSphere", ORIGIN), ("$eq", ORIGIN)])},
        error_code=CANNOT_MIX_GEO_WITH_OTHER_OP_ERROR,
        msg="$eq after $nearSphere on one field should be rejected with error 34413",
    ),
    QueryTestCase(
        id="nearSphere_distances_then_eq",
        filter={
            "x": SON(
                [
                    ("$nearSphere", ORIGIN),
                    ("$minDistance", 1),
                    ("$maxDistance", 5),
                    ("$eq", ORIGIN),
                ]
            )
        },
        error_code=CANNOT_MIX_GEO_WITH_OTHER_OP_ERROR,
        msg="$eq after $nearSphere and its distances should be rejected with error 34413",
    ),
    QueryTestCase(
        id="nearSphere_then_geoWithin",
        filter={
            "x": SON(
                [
                    ("$nearSphere", ORIGIN),
                    (
                        "$geoWithin",
                        {
                            "$geometry": {
                                "type": "Polygon",
                                "coordinates": [[[1, 1], [5, 1], [1, 5], [1, 1]]],
                            }
                        },
                    ),
                ]
            )
        },
        error_code=CANNOT_MIX_GEO_WITH_OTHER_OP_ERROR,
        msg="$geoWithin after $nearSphere on one field should be rejected with error 34413",
    ),
]

ALL_TESTS = REJECTED_PLACEMENT_TESTS + SAME_FIELD_OPERATOR_TESTS


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_nearSphere_placement_errors(collection, test):
    """Verifies $nearSphere is rejected in placements other than the top level."""
    collection.create_index([("x", "2dsphere")])
    collection.insert_many(DOCS)
    result = execute_command(collection, {"find": collection.name, "filter": test.filter})
    assertFailureCode(result, test.error_code, msg=test.msg)
