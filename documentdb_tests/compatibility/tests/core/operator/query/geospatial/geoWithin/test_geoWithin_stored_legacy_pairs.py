"""Tests for $geoWithin over stored legacy coordinate pairs."""

import pytest
from bson.decimal128 import Decimal128

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

# Property [Stored legacy coordinate pairs]: legacy coordinate pairs stored as doubles or
# Decimal128 numbers are read as points, directly, nested and through arrays of documents.
TESTS_1: list[CommandTestCase] = [
    CommandTestCase(
        "pair_double",
        docs=[{"_id": 1, "a": [1.5, 2.5]}, {"_id": 2, "a": [50.5, 60.5]}],
        command=lambda ctx: {
            "find": ctx.collection,
            "filter": {
                "a": {
                    "$geoWithin": {
                        "$geometry": {
                            "type": "Polygon",
                            "coordinates": [
                                [[-10, -10], [-10, 10], [10, 10], [10, -10], [-10, -10]]
                            ],
                        }
                    }
                }
            },
            "projection": {"_id": 1},
            "sort": {"_id": 1},
        },
        expected=[{"_id": 1}],
        msg=(
            "Should return only the document whose stored legacy "
            "coordinates (two doubles) lie in the region"
        ),
    ),
    CommandTestCase(
        "pair_decimal128",
        docs=[
            {"_id": 1, "a": [Decimal128("1.5"), Decimal128("2.5")]},
            {"_id": 2, "a": [Decimal128("50.5"), Decimal128("60.5")]},
        ],
        command=lambda ctx: {
            "find": ctx.collection,
            "filter": {
                "a": {
                    "$geoWithin": {
                        "$geometry": {
                            "type": "Polygon",
                            "coordinates": [
                                [[-10, -10], [-10, 10], [10, 10], [10, -10], [-10, -10]]
                            ],
                        }
                    }
                }
            },
            "projection": {"_id": 1},
            "sort": {"_id": 1},
        },
        expected=[{"_id": 1}],
        msg=(
            "Should return only the document whose stored legacy "
            "coordinates (two Decimal128 numbers) lie in the region"
        ),
    ),
    CommandTestCase(
        "nested_pair_double",
        docs=[{"_id": 1, "a": [[1.5, 2.5]]}, {"_id": 2, "a": [[50.5, 60.5]]}],
        command=lambda ctx: {
            "find": ctx.collection,
            "filter": {
                "a": {
                    "$geoWithin": {
                        "$geometry": {
                            "type": "Polygon",
                            "coordinates": [
                                [[-10, -10], [-10, 10], [10, 10], [10, -10], [-10, -10]]
                            ],
                        }
                    }
                }
            },
            "projection": {"_id": 1},
            "sort": {"_id": 1},
        },
        expected=[{"_id": 1}],
        msg=(
            "Should return only the document whose stored legacy "
            "coordinates (a pair nested one level) lie in the region"
        ),
    ),
    CommandTestCase(
        "document_array_pair",
        docs=[{"_id": 1, "a": [{"b": [1.5, 2.5]}]}, {"_id": 2, "a": [{"b": [50.5, 60.5]}]}],
        command=lambda ctx: {
            "find": ctx.collection,
            "filter": {
                "a.b": {
                    "$geoWithin": {
                        "$geometry": {
                            "type": "Polygon",
                            "coordinates": [
                                [[-10, -10], [-10, 10], [10, 10], [10, -10], [-10, -10]]
                            ],
                        }
                    }
                }
            },
            "projection": {"_id": 1},
            "sort": {"_id": 1},
        },
        expected=[{"_id": 1}],
        msg=(
            "Should return only the document whose stored legacy "
            "coordinates (a pair under a path through an array of "
            "documents) lie in the region"
        ),
    ),
    CommandTestCase(
        "document_array_nested_pair",
        docs=[{"_id": 1, "a": [{"b": [[1.5, 2.5]]}]}, {"_id": 2, "a": [{"b": [[50.5, 60.5]]}]}],
        command=lambda ctx: {
            "find": ctx.collection,
            "filter": {
                "a.b": {
                    "$geoWithin": {
                        "$geometry": {
                            "type": "Polygon",
                            "coordinates": [
                                [[-10, -10], [-10, 10], [10, 10], [10, -10], [-10, -10]]
                            ],
                        }
                    }
                }
            },
            "projection": {"_id": 1},
            "sort": {"_id": 1},
        },
        expected=[{"_id": 1}],
        msg=(
            "Should return only the document whose stored legacy "
            "coordinates (a nested pair under a path through an array of "
            "documents) lie in the region"
        ),
    ),
    CommandTestCase(
        "two_document_array_levels_pair",
        docs=[
            {"_id": 1, "a": [{"b": [{"c": [1.5, 2.5]}]}]},
            {"_id": 2, "a": [{"b": [{"c": [50.5, 60.5]}]}]},
        ],
        command=lambda ctx: {
            "find": ctx.collection,
            "filter": {
                "a.b.c": {
                    "$geoWithin": {
                        "$geometry": {
                            "type": "Polygon",
                            "coordinates": [
                                [[-10, -10], [-10, 10], [10, 10], [10, -10], [-10, -10]]
                            ],
                        }
                    }
                }
            },
            "projection": {"_id": 1},
            "sort": {"_id": 1},
        },
        expected=[{"_id": 1}],
        msg=(
            "Should return only the document whose stored legacy "
            "coordinates (a pair under a path through two arrays of "
            "documents) lie in the region"
        ),
    ),
    CommandTestCase(
        "two_document_array_levels_nested_pair",
        docs=[
            {"_id": 1, "a": [{"b": [{"c": [[1.5, 2.5]]}]}, {"b": [{"c": [3.5, 4.5]}]}]},
            {"_id": 2, "a": [{"b": [{"c": [[50.5, 60.5]]}]}, {"b": [{"c": [70.5, 80.5]}]}]},
        ],
        command=lambda ctx: {
            "find": ctx.collection,
            "filter": {
                "a.b.c": {
                    "$geoWithin": {
                        "$geometry": {
                            "type": "Polygon",
                            "coordinates": [
                                [[-10, -10], [-10, 10], [10, 10], [10, -10], [-10, -10]]
                            ],
                        }
                    }
                }
            },
            "projection": {"_id": 1},
            "sort": {"_id": 1},
        },
        expected=[{"_id": 1}],
        msg=(
            "Should return only the document whose stored legacy "
            "coordinates (nested pairs and a plain pair under a path "
            "through two arrays of documents) lie in the region"
        ),
    ),
]

ALL_TESTS = TESTS_1


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_geoWithin_stored_legacy_pairs(database_client, collection, test):
    """Tests for $geoWithin over stored legacy coordinate pairs."""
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
