"""Tests for collation options reported by listCollections.

Each collection is created with one collation option set away from its
default; listCollections reports that option and the default of every other
option.
"""

from __future__ import annotations

from typing import Any

import pytest

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.property_checks import Eq
from documentdb_tests.framework.target_collection import CustomCollection

# The options an "en" collation reports when none is given.
EN_DEFAULTS: dict[str, Any] = {
    "locale": "en",
    "caseLevel": False,
    "caseFirst": "off",
    "strength": 3,
    "numericOrdering": False,
    "alternate": "non-ignorable",
    "maxVariable": "punct",
    "normalization": False,
    "backwards": False,
}


def _case(case_id: str, options: dict[str, Any], msg: str) -> CommandTestCase:
    collation = {"locale": "en", **options}
    reported = {**EN_DEFAULTS, **options}
    return CommandTestCase(
        case_id,
        target_collection=CustomCollection(options={"collation": collation}),
        docs=[],
        command=lambda ctx: {"listCollections": 1, "filter": {"name": ctx.collection}},
        expected={
            "cursor.firstBatch.0": {
                f"options.collation.{key}": Eq(value) for key, value in reported.items()
            },
        },
        msg=msg,
    )


# Property [ListCollections Reports Full Collation]: listCollections reports
# each collation option the collection was created with, and the default of
# every option it was not.
COLLATION_LIST_COLLECTIONS_OPTION_TESTS: list[CommandTestCase] = [
    _case(
        "list_collections_strength_quaternary",
        {"strength": 4},
        "listCollections should report strength 4 and the other defaults",
    ),
    _case(
        "list_collections_strength_identical",
        {"strength": 5},
        "listCollections should report strength 5 and the other defaults",
    ),
    _case(
        "list_collections_casefirst_lower",
        {"caseFirst": "lower"},
        "listCollections should report caseFirst lower and the other defaults",
    ),
    _case(
        "list_collections_alternate_shifted",
        {"alternate": "shifted"},
        "listCollections should report alternate shifted and the other defaults",
    ),
    _case(
        "list_collections_maxvariable_space",
        {"alternate": "shifted", "maxVariable": "space"},
        "listCollections should report maxVariable space with alternate shifted",
    ),
    _case(
        "list_collections_backwards",
        {"backwards": True},
        "listCollections should report backwards true and the other defaults",
    ),
    _case(
        "list_collections_normalization",
        {"normalization": True},
        "listCollections should report normalization true and the other defaults",
    ),
]


@pytest.mark.parametrize("test", pytest_params(COLLATION_LIST_COLLECTIONS_OPTION_TESTS))
def test_collation_metadata_options(database_client, collection, test):
    """Test that listCollections reports every collation option of a collection."""
    collection = test.prepare(database_client, collection)
    ctx = CommandContext.from_collection(collection)
    result = execute_command(collection, test.build_command(ctx))
    assertResult(
        result,
        expected=test.build_expected(ctx),
        error_code=test.error_code,
        msg=test.msg,
        raw_res=True,
    )
