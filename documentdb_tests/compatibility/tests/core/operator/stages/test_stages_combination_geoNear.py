"""Tests for $lookup after $geoNear."""

import pytest
from pymongo import IndexModel

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

# Property [Stage combination]: $lookup after $geoNear joins each nearby document with its
# related documents.
TESTS_1: list[CommandTestCase] = [
    CommandTestCase(
        "lookup_after_geoNear_joins_on_field",
        indexes=[IndexModel([("loc", "2dsphere")])],
        docs=[
            {"_id": 1, "loc": {"type": "Point", "coordinates": [1, 1]}, "grp": "a"},
            {"_id": 2, "loc": {"type": "Point", "coordinates": [2, 2]}, "grp": "b"},
            {"_id": 3, "loc": {"type": "Point", "coordinates": [3, 3]}, "grp": "a"},
        ],
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [
                {
                    "$geoNear": {
                        "distanceField": "dist",
                        "near": {"type": "Point", "coordinates": [0, 0]},
                        "spherical": True,
                    }
                },
                {
                    "$lookup": {
                        "from": ctx.collection,
                        "localField": "grp",
                        "foreignField": "grp",
                        "pipeline": [{"$sort": {"_id": 1}}, {"$project": {"_id": 1}}],
                        "as": "peers",
                    }
                },
                {"$project": {"_id": 1, "peers": 1}},
            ],
            "cursor": {},
        },
        expected=[
            {"_id": 1, "peers": [{"_id": 1}, {"_id": 3}]},
            {"_id": 2, "peers": [{"_id": 2}]},
            {"_id": 3, "peers": [{"_id": 1}, {"_id": 3}]},
        ],
        msg=("Should join each document returned by $geoNear with the documents sharing its group"),
    ),
]

ALL_TESTS = TESTS_1


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_stages_combination_geoNear(database_client, collection, test):
    """Tests for $lookup after $geoNear."""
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
