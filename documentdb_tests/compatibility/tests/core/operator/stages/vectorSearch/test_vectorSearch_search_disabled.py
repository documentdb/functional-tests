"""Tests for $vectorSearch on a server with no search process.

Covers the error the stage returns when the server has no search process configured.
"""

from __future__ import annotations

import pytest
from pymongo.collection import Collection
from pymongo.database import Database

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import SEARCH_NOT_ENABLED_ERROR
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

pytestmark = pytest.mark.requires(search=False)

DOCS = [{"_id": 1, "word": "lantern"}]

# Property [Search Not Enabled]: without a search process the stage is rejected before it runs.
SEARCH_DISABLED_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        "full_spec_without_search",
        docs=DOCS,
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [
                {
                    "$vectorSearch": {
                        "index": "vix",
                        "path": "emb",
                        "queryVector": [0.25, 0.75],
                        "numCandidates": 4,
                        "limit": 2,
                    }
                }
            ],
            "cursor": {},
        },
        error_code=SEARCH_NOT_ENABLED_ERROR,
        msg="$vectorSearch should be rejected with 31082 without a search process",
    ),
]


@pytest.mark.aggregate
@pytest.mark.parametrize("test", pytest_params(SEARCH_DISABLED_TESTS))
def test_vectorSearch_search_disabled(
    database_client: Database, collection: Collection, test: CommandTestCase
):
    """Test $vectorSearch on a server with no search process."""
    target = test.prepare(database_client, collection)
    ctx = CommandContext.from_collection(target)
    result = execute_command(target, test.build_command(ctx))
    assertResult(
        result,
        expected=test.build_expected(ctx),
        error_code=test.error_code,
        msg=test.msg,
        raw_res=True,
    )
