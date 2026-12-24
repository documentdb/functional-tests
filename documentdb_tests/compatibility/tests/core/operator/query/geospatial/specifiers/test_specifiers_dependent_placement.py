"""Tests for where $minDistance and $maxDistance may sit relative to $near and $nearSphere.

Covers distance specifiers placed after a GeoJSON point operand (accepted), before the
operator, on another field, and next to a $geometry operand (rejected).
"""

import pytest
from bson import SON

from documentdb_tests.compatibility.tests.core.operator.query.utils.query_test_case import (
    QueryTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import BAD_VALUE_ERROR
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

ORIGIN = {"type": "Point", "coordinates": [0, 0]}

# Six points on the equator, one degree of longitude (about 111 km) apart.
DOCS = [{"_id": i, "loc": {"type": "Point", "coordinates": [i, 0]}} for i in range(6)]


def _ids(*ids):
    return [DOCS[i] for i in ids]


# Property [Dependent After Parent]: $minDistance and $maxDistance that follow a GeoJSON
# point operand (no $geometry) in the same field document bound the distance in meters,
# and the results come back nearest first.
DEPENDENT_AFTER_PARENT_TESTS: list[QueryTestCase] = (
    [
        QueryTestCase(
            id=f"{op[1:]}_point_max_distance_after",
            filter={"loc": SON([(op, ORIGIN), ("$maxDistance", 250000)])},
            expected=_ids(0, 1, 2),
            msg=f"{op} with a following $maxDistance should return the points within 250 km",
        )
        for op in ("$near", "$nearSphere")
    ]
    + [
        QueryTestCase(
            id=f"{op[1:]}_point_min_distance_after",
            filter={"loc": SON([(op, ORIGIN), ("$minDistance", 250000)])},
            expected=_ids(3, 4, 5),
            msg=f"{op} with a following $minDistance should return the points beyond 250 km",
        )
        for op in ("$near", "$nearSphere")
    ]
    + [
        QueryTestCase(
            id=f"{op[1:]}_point_min_and_max_distance",
            filter={"loc": SON([(op, ORIGIN), ("$minDistance", 150000), ("$maxDistance", 350000)])},
            expected=_ids(2, 3),
            msg=f"{op} with following $minDistance and $maxDistance should return the ring between",
        )
        for op in ("$near", "$nearSphere")
    ]
)

# Property [Dependent Before Parent]: a distance specifier that comes before $near or
# $nearSphere in the field document is an unknown operator.
DEPENDENT_BEFORE_PARENT_TESTS: list[QueryTestCase] = [
    QueryTestCase(
        id=f"{dist[1:].lower().replace('distance', '_distance')}_before_{op[1:]}",
        filter={"loc": SON([(dist, 250000), (op, ORIGIN)])},
        error_code=BAD_VALUE_ERROR,
        msg=f"{dist} before {op} should be rejected with error 2",
    )
    for op in ("$near", "$nearSphere")
    for dist in ("$maxDistance", "$minDistance")
]

# Property [Dependent In Other Field]: a distance specifier on a field that holds no
# $near or $nearSphere is an unknown operator.
DEPENDENT_IN_OTHER_FIELD_TESTS: list[QueryTestCase] = [
    QueryTestCase(
        id=f"{dist[1:].lower().replace('distance', '_distance')}_other_field_{op[1:]}",
        filter=SON([("loc", {op: ORIGIN}), ("x", {dist: 1})]),
        error_code=BAD_VALUE_ERROR,
        msg=f"{dist} on another field than {op} should be rejected with error 2",
    )
    for op in ("$near", "$nearSphere")
    for dist in ("$maxDistance", "$minDistance")
]

# Property [Sibling Of Geometry Form]: when the operand uses $geometry, a sibling distance
# specifier is an extra argument and is rejected.
SIBLING_OF_GEOMETRY_FORM_TESTS: list[QueryTestCase] = [
    QueryTestCase(
        id=f"{op[1:]}_geometry_sibling_{dist[1:].lower().replace('distance', '_distance')}",
        filter={"loc": SON([(op, {"$geometry": ORIGIN}), (dist, 1000)])},
        error_code=BAD_VALUE_ERROR,
        msg=f"{dist} next to a {op} $geometry operand should be rejected with error 2",
    )
    for op in ("$near", "$nearSphere")
    for dist in ("$maxDistance", "$minDistance")
]

ALL_TESTS = (
    DEPENDENT_AFTER_PARENT_TESTS
    + DEPENDENT_BEFORE_PARENT_TESTS
    + DEPENDENT_IN_OTHER_FIELD_TESTS
    + SIBLING_OF_GEOMETRY_FORM_TESTS
)


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_specifiers_dependent_placement(collection, test):
    """Verifies where distance specifiers may sit next to $near and $nearSphere."""
    collection.create_index([("loc", "2dsphere")])
    collection.insert_many(DOCS)
    result = execute_command(collection, {"find": collection.name, "filter": test.filter})
    assertResult(result, expected=test.expected, error_code=test.error_code, msg=test.msg)
