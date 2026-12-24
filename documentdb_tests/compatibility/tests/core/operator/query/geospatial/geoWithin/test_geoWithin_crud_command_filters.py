"""Tests for $geoWithin as the filter of write commands and aggregation stages."""

import pytest

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

# Property [Command contexts]: the same $geoWithin filter selects the documents a write command,
# a findAndModify or an aggregation stage acts on.
TESTS_1: list[CommandTestCase] = [
    CommandTestCase(
        "update_many_with_geoWithin_filter",
        docs=[
            {"_id": 1, "loc": {"type": "Point", "coordinates": [1, 1]}, "k": 1},
            {"_id": 2, "loc": {"type": "Point", "coordinates": [2, 2]}, "k": 0},
            {"_id": 3, "loc": {"type": "Point", "coordinates": [3, 3]}, "k": 1},
            {"_id": 4, "loc": {"type": "Point", "coordinates": [4, 4]}, "k": 0},
            {"_id": 5, "loc": {"type": "Point", "coordinates": [5, 5]}, "k": 1},
            {"_id": 6, "loc": {"type": "Point", "coordinates": [6, 6]}, "k": 0},
        ],
        command=lambda ctx: {
            "update": ctx.collection,
            "updates": [
                {
                    "q": {
                        "loc": {
                            "$geoWithin": {
                                "$geometry": {
                                    "type": "Polygon",
                                    "coordinates": [
                                        [[0.5, 0.5], [0.5, 3.5], [3.5, 3.5], [3.5, 0.5], [0.5, 0.5]]
                                    ],
                                }
                            }
                        }
                    },
                    "u": {"$set": {"seen": True}},
                    "multi": True,
                }
            ],
        },
        expected={"n": 3, "nModified": 3},
        msg="Should update the three documents inside the region",
    ),
    CommandTestCase(
        "find_and_modify_with_geoWithin_filter",
        docs=[
            {"_id": 1, "loc": {"type": "Point", "coordinates": [1, 1]}, "k": 1},
            {"_id": 2, "loc": {"type": "Point", "coordinates": [2, 2]}, "k": 0},
            {"_id": 3, "loc": {"type": "Point", "coordinates": [3, 3]}, "k": 1},
            {"_id": 4, "loc": {"type": "Point", "coordinates": [4, 4]}, "k": 0},
            {"_id": 5, "loc": {"type": "Point", "coordinates": [5, 5]}, "k": 1},
            {"_id": 6, "loc": {"type": "Point", "coordinates": [6, 6]}, "k": 0},
        ],
        command=lambda ctx: {
            "findAndModify": ctx.collection,
            "query": {
                "loc": {
                    "$geoWithin": {
                        "$geometry": {
                            "type": "Polygon",
                            "coordinates": [
                                [[0.5, 0.5], [0.5, 3.5], [3.5, 3.5], [3.5, 0.5], [0.5, 0.5]]
                            ],
                        }
                    }
                }
            },
            "sort": {"_id": -1},
            "update": {"$set": {"seen": True}},
            "fields": {"_id": 1},
        },
        expected={"value": {"_id": 3}},
        msg="Should modify and return the last document inside the region",
    ),
    CommandTestCase(
        "delete_many_with_geoWithin_filter",
        docs=[
            {"_id": 1, "loc": {"type": "Point", "coordinates": [1, 1]}, "k": 1},
            {"_id": 2, "loc": {"type": "Point", "coordinates": [2, 2]}, "k": 0},
            {"_id": 3, "loc": {"type": "Point", "coordinates": [3, 3]}, "k": 1},
            {"_id": 4, "loc": {"type": "Point", "coordinates": [4, 4]}, "k": 0},
            {"_id": 5, "loc": {"type": "Point", "coordinates": [5, 5]}, "k": 1},
            {"_id": 6, "loc": {"type": "Point", "coordinates": [6, 6]}, "k": 0},
        ],
        command=lambda ctx: {
            "delete": ctx.collection,
            "deletes": [
                {
                    "q": {
                        "loc": {
                            "$geoWithin": {
                                "$geometry": {
                                    "type": "Polygon",
                                    "coordinates": [
                                        [[0.5, 0.5], [0.5, 3.5], [3.5, 3.5], [3.5, 0.5], [0.5, 0.5]]
                                    ],
                                }
                            }
                        }
                    },
                    "limit": 0,
                }
            ],
        },
        expected={"n": 3},
        msg="Should delete the three documents inside the region",
    ),
    CommandTestCase(
        "aggregate_match_group_with_geoWithin_filter",
        docs=[
            {"_id": 1, "loc": {"type": "Point", "coordinates": [1, 1]}, "k": 1},
            {"_id": 2, "loc": {"type": "Point", "coordinates": [2, 2]}, "k": 0},
            {"_id": 3, "loc": {"type": "Point", "coordinates": [3, 3]}, "k": 1},
            {"_id": 4, "loc": {"type": "Point", "coordinates": [4, 4]}, "k": 0},
            {"_id": 5, "loc": {"type": "Point", "coordinates": [5, 5]}, "k": 1},
            {"_id": 6, "loc": {"type": "Point", "coordinates": [6, 6]}, "k": 0},
        ],
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [
                {
                    "$match": {
                        "loc": {
                            "$geoWithin": {
                                "$geometry": {
                                    "type": "Polygon",
                                    "coordinates": [
                                        [[0.5, 0.5], [0.5, 3.5], [3.5, 3.5], [3.5, 0.5], [0.5, 0.5]]
                                    ],
                                }
                            }
                        }
                    }
                },
                {"$group": {"_id": "$k", "n": {"$sum": 1}}},
                {"$sort": {"_id": 1}},
            ],
            "cursor": {},
        },
        expected=[{"_id": 0, "n": 1}, {"_id": 1, "n": 2}],
        msg="Should group the three documents inside the region by parity",
    ),
]

ALL_TESTS = TESTS_1


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_geoWithin_crud_command_filters(database_client, collection, test):
    """Tests for $geoWithin as the filter of write commands and aggregation stages."""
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
