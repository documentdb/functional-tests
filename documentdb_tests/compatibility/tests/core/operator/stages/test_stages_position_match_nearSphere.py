"""Tests for the placement and nesting of $nearSphere in a $match stage."""

import pytest
from pymongo import IndexModel

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import (
    NEAR_NOT_ALLOWED_ERROR,
)
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

# Property [Pipeline Position]: $nearSphere is rejected in $match when nested in an $and and
# when the stage follows another stage.
TESTS_1: list[CommandTestCase] = [
    CommandTestCase(
        "nearSphere_in_and_in_match",
        indexes=[IndexModel([("loc", "2dsphere")])],
        docs=[
            {"_id": 1, "loc": {"type": "Point", "coordinates": [1, 1]}},
            {"_id": 2, "loc": {"type": "Point", "coordinates": [2, 2]}},
        ],
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [
                {
                    "$match": {
                        "$and": [
                            {
                                "loc": {
                                    "$nearSphere": {
                                        "$geometry": {"type": "Point", "coordinates": [0, 0]}
                                    }
                                }
                            },
                            {"_id": {"$gt": 0}},
                        ]
                    }
                }
            ],
            "cursor": {},
        },
        error_code=NEAR_NOT_ALLOWED_ERROR,
        msg="Should reject $nearSphere nested in an $and inside $match",
    ),
    CommandTestCase(
        "nearSphere_in_match_after_skip",
        indexes=[IndexModel([("loc", "2dsphere")])],
        docs=[
            {"_id": 1, "loc": {"type": "Point", "coordinates": [1, 1]}},
            {"_id": 2, "loc": {"type": "Point", "coordinates": [2, 2]}},
        ],
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [
                {"$skip": 0},
                {
                    "$match": {
                        "loc": {
                            "$nearSphere": {"$geometry": {"type": "Point", "coordinates": [0, 0]}}
                        }
                    }
                },
            ],
            "cursor": {},
        },
        error_code=NEAR_NOT_ALLOWED_ERROR,
        msg="Should reject $nearSphere in a $match stage that follows a $skip stage",
    ),
]

ALL_TESTS = TESTS_1


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_stages_position_match_nearSphere(database_client, collection, test):
    """Tests for the placement and nesting of $nearSphere in a $match stage."""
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
