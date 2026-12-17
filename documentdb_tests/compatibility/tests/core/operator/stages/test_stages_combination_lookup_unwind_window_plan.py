"""Tests for $lookup followed by $unwind with includeArrayIndex: an array local field, a $project
of the index field after the pair, and an empty local collection.
"""

from __future__ import annotations

from typing import Any

import pytest
from bson import Int64

from documentdb_tests.compatibility.tests.core.operator.stages.lookup.utils.lookup_common import (
    FOREIGN,
    LookupTestCase,
    build_lookup_command,
    setup_lookup,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

FOREIGN_DOCS_1: list[dict[str, Any]] = [
    {"_id": 10, "k": "p", "t": 1},
    {"_id": 11, "k": "p", "t": 1},
    {"_id": 12, "k": "q", "t": 2},
    {"_id": 13, "k": None, "t": 3},
]

# Property [Array Index Output]: includeArrayIndex after $lookup numbers every document matched
# through an array local field, a following $project can drop the index, and an empty input yields
# nothing.
LOOKUP_UNWIND_INDEX_TESTS_0: list[LookupTestCase] = [
    LookupTestCase(
        "array_local_field_index",
        docs=[{"_id": 1, "k": ["p", "q"]}],
        foreign_docs=FOREIGN_DOCS_1,
        pipeline=[
            {"$lookup": {"from": FOREIGN, "localField": "k", "foreignField": "k", "as": "j"}},
            {"$unwind": {"path": "$j", "includeArrayIndex": "i"}},
            {"$project": {"i": 1}},
            {"$sort": {"i": 1}},
        ],
        expected=[{"_id": 1, "i": Int64(0)}, {"_id": 1, "i": Int64(1)}, {"_id": 1, "i": Int64(2)}],
        msg="Should number every document matched through an array local field",
    ),
    LookupTestCase(
        "project_index_field_after_pair",
        docs=[
            {"_id": 1, "k": "p", "n": "x"},
            {"_id": 2, "k": "q", "n": "x"},
            {"_id": 3, "k": "r", "n": "x"},
            {"_id": 4, "n": "x"},
        ],
        foreign_docs=FOREIGN_DOCS_1,
        pipeline=[
            {"$lookup": {"from": FOREIGN, "localField": "k", "foreignField": "k", "as": "j"}},
            {"$unwind": {"path": "$j", "includeArrayIndex": "i"}},
            {"$project": {"i": 0}},
            {"$sort": {"_id": 1, "j._id": 1}},
        ],
        expected=[
            {"_id": 1, "k": "p", "n": "x", "j": {"_id": 10, "k": "p", "t": 1}},
            {"_id": 1, "k": "p", "n": "x", "j": {"_id": 11, "k": "p", "t": 1}},
            {"_id": 2, "k": "q", "n": "x", "j": {"_id": 12, "k": "q", "t": 2}},
            {"_id": 4, "n": "x", "j": {"_id": 13, "k": None, "t": 3}},
        ],
        msg="Should drop the index field when a following $project excludes it",
    ),
    LookupTestCase(
        "empty_local_collection",
        docs=[],
        foreign_docs=FOREIGN_DOCS_1,
        pipeline=[
            {"$lookup": {"from": FOREIGN, "localField": "k", "foreignField": "k", "as": "j"}},
            {"$unwind": {"path": "$j", "includeArrayIndex": "i"}},
        ],
        expected=[],
        msg="Should return no documents for an empty local collection",
    ),
]


LOOKUP_UNWIND_INDEX_TESTS = LOOKUP_UNWIND_INDEX_TESTS_0


@pytest.mark.aggregate
@pytest.mark.parametrize("test_case", pytest_params(LOOKUP_UNWIND_INDEX_TESTS))
def test_stages_combination_lookup_unwind_index(collection, test_case: LookupTestCase):
    """Test the array index of $unwind with includeArrayIndex after $lookup."""
    with setup_lookup(collection, test_case) as foreign_name:
        command = build_lookup_command(collection, test_case, foreign_name)
        result = execute_command(collection, command)
        assertResult(
            result,
            expected=test_case.expected,
            error_code=test_case.error_code,
            msg=test_case.msg,
        )
