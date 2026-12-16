"""Tests for $bottomN results that pass the memory limit or the document size limit in a window.

The documents are small; a 1 MB constant built at test time makes the result large.
"""

from __future__ import annotations

import pytest

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import (
    BSON_OBJECT_TOO_LARGE_ERROR,
    EXCEEDED_MEMORY_LIMIT_ERROR,
)
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

DOCS_300 = [{"_id": i, "partition": "A", "v": i} for i in range(300)]

DOCS_20 = [{"_id": i, "partition": "A", "v": i} for i in range(20)]

# Property [Size Limit]: a result too large for memory or for one document fails.
SIZE_LIMIT_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        "size_limit_memory",
        docs=DOCS_300,
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [
                {
                    "$setWindowFields": {
                        "partitionBy": "$partition",
                        "sortBy": {"_id": 1},
                        "output": {
                            "result": {
                                "$bottomN": {
                                    "n": 300,
                                    "output": "x" * (1 << 20),
                                    "sortBy": {"v": 1},
                                },
                                "window": {"documents": ["unbounded", "unbounded"]},
                            }
                        },
                    }
                }
            ],
            "cursor": {},
        },
        error_code=EXCEEDED_MEMORY_LIMIT_ERROR,
        msg="$bottomN whose result passes the memory limit should fail with error 146",
    ),
    CommandTestCase(
        "size_limit_document",
        docs=DOCS_20,
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [
                {
                    "$setWindowFields": {
                        "partitionBy": "$partition",
                        "sortBy": {"_id": 1},
                        "output": {
                            "result": {
                                "$bottomN": {
                                    "n": 20,
                                    "output": "x" * (1 << 20),
                                    "sortBy": {"v": 1},
                                },
                                "window": {"documents": ["unbounded", "unbounded"]},
                            }
                        },
                    }
                },
                {"$limit": 1},
            ],
            "cursor": {},
        },
        error_code=BSON_OBJECT_TOO_LARGE_ERROR,
        msg="$bottomN whose output document passes the size limit should fail with error 10334",
    ),
]

ALL_TESTS = SIZE_LIMIT_TESTS


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_bottomN_size_limit(database_client, collection, test):
    """$bottomN fails on a result that is too large."""
    collection = test.prepare(database_client, collection)
    ctx = CommandContext.from_collection(collection)
    result = execute_command(collection, test.build_command(ctx))
    assertResult(
        result,
        expected=test.build_expected(ctx),
        error_code=test.error_code,
        msg=test.msg,
        ignore_order_in=test.ignore_order_in,
        nan=True,
    )
