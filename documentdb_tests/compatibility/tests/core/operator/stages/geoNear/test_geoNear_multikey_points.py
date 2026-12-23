"""Tests for the $geoNear stage over an array of points."""

import pytest
from pymongo import IndexModel

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

ORIGIN = [2, 3]


def _case(case_id, **fields):
    return CommandTestCase(id=case_id, **fields)


def _point(x, y):
    return {"type": "Point", "coordinates": [x, y]}


# Property [Multikey]: a nested geo path reached through an array of documents.
MULTI_DOCS = [
    {"_id": 1, "k": 1, "a": [{"loc": _point(9, 9)}, {"loc": _point(2.2, 3)}]},
    {"_id": 2, "k": 2, "a": [{"loc": _point(2.4, 3)}, {"loc": _point(2.1, 3.1)}]},
    {"_id": 3, "k": 1, "a": [{"loc": _point(5, 5)}]},
]


MULTIKEY_TESTS: list[CommandTestCase] = [
    _case(
        "nearSphere_over_array_of_points_geoNear_stage",
        indexes=[IndexModel([("a.loc", "2dsphere")])],
        docs=MULTI_DOCS,
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [
                {"$geoNear": {"near": _point(*ORIGIN), "distanceField": "d", "key": "a.loc"}},
                {"$project": {"_id": 1}},
            ],
            "cursor": {},
        },
        expected=[{"_id": 2}, {"_id": 1}, {"_id": 3}],
        msg="Should return each document once through the $geoNear stage",
    ),
]


ALL_TESTS = MULTIKEY_TESTS


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_geoNear_multikey_points(database_client, collection, test):
    """Test the $geoNear stage returns each document once over an array of points."""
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
