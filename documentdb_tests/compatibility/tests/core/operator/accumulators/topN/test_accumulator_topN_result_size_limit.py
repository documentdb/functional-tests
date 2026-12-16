"""Tests for $topN and $bottomN results that pass the accumulator memory limit in $group.

The documents are small; a 1 MB constant output built at test time makes the result large.
"""

from __future__ import annotations

import pytest

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import (
    EXCEEDED_MEMORY_LIMIT_ERROR,
)
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

DOCS_300 = [{"_id": i, "v": i} for i in range(300)]

# Property [Result Size Limit]: a result over the memory limit fails, with or without
# allowDiskUse.
RESULT_SIZE_LIMIT_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        "result_size_limit",
        docs=DOCS_300,
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [
                {
                    "$group": {
                        "_id": None,
                        "result": {
                            "$topN": {"n": 300, "output": "x" * (1 << 20), "sortBy": {"v": 1}}
                        },
                    }
                }
            ],
            "cursor": {},
        },
        error_code=EXCEEDED_MEMORY_LIMIT_ERROR,
        msg="$topN whose result passes the memory limit should fail with error 146",
    ),
    CommandTestCase(
        "result_size_limit_disk_use",
        docs=DOCS_300,
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [
                {
                    "$group": {
                        "_id": None,
                        "result": {
                            "$topN": {"n": 300, "output": "x" * (1 << 20), "sortBy": {"v": 1}}
                        },
                    }
                }
            ],
            "cursor": {},
            "allowDiskUse": True,
        },
        error_code=EXCEEDED_MEMORY_LIMIT_ERROR,
        msg=(
            "$topN whose result passes the memory limit should fail with allowDiskUse with "
            "error 146"
        ),
    ),
    CommandTestCase(
        "result_size_limit_bottom",
        docs=DOCS_300,
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [
                {
                    "$group": {
                        "_id": None,
                        "result": {
                            "$bottomN": {"n": 300, "output": "x" * (1 << 20), "sortBy": {"v": 1}}
                        },
                    }
                }
            ],
            "cursor": {},
        },
        error_code=EXCEEDED_MEMORY_LIMIT_ERROR,
        msg="$bottomN whose result passes the memory limit should fail with error 146",
    ),
]

ALL_TESTS = RESULT_SIZE_LIMIT_TESTS


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_accumulator_topN_result_size_limit(database_client, collection, test):
    """$topN and $bottomN fail on a result over the memory limit."""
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
