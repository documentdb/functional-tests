"""Tests for several predicates on one indexed field."""

from __future__ import annotations

from typing import Any

import pytest

from documentdb_tests.compatibility.tests.core.indexes.utils.index_access_case import (
    IndexAccessCase,
)
from documentdb_tests.framework.assertions import assertSuccess
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

_RX_DOCS: list[dict[str, Any]] = [
    {"_id": 1, "s": "apple"},
    {"_id": 2, "s": "apricot"},
    {"_id": 3, "s": "banana"},
    {"_id": 4, "s": "applesauce"},
    {"_id": 5, "s": "grape"},
    {"_id": 6},
    {"_id": 7, "s": "ample"},
]

# Property [Index-choice independence: several clauses on one indexed field]: several predicates
# on one indexed field ($regex, $ne, $type) all apply.
SEVERAL_CLAUSES_ON_ONE_INDEXED_FIELD_TESTS: list[IndexAccessCase] = [
    IndexAccessCase(
        "two_regex_on_indexed_field",
        docs=_RX_DOCS,
        indexes=[{"key": {"s": 1}, "name": "s"}],
        command_name="find",
        args={
            "filter": {"$and": [{"s": {"$regex": "^ap"}}, {"s": {"$regex": "le"}}]},
            "sort": {"_id": 1},
        },
        expected=[{"_id": 1, "s": "apple"}, {"_id": 4, "s": "applesauce"}],
        msg=(
            "Should return the collection-scan result for two $regex clauses on one"
            " indexed field: both apply"
        ),
    ),
    IndexAccessCase(
        "ne_then_regex_on_indexed_field",
        docs=_RX_DOCS,
        indexes=[{"key": {"s": 1}, "name": "s"}],
        command_name="find",
        args={
            "filter": {"$and": [{"s": {"$ne": "apple"}}, {"s": {"$regex": "^ap"}}]},
            "sort": {"_id": 1},
        },
        expected=[{"_id": 2, "s": "apricot"}, {"_id": 4, "s": "applesauce"}],
        msg=(
            "Should return the collection-scan result for $ne then $regex on one "
            "indexed field: both apply"
        ),
    ),
    IndexAccessCase(
        "type_string_then_regex_smoke_on_indexed_field",
        docs=_RX_DOCS,
        indexes=[{"key": {"s": 1}, "name": "s"}],
        command_name="find",
        args={
            "filter": {"$and": [{"s": {"$type": "string"}}, {"s": {"$regex": "an"}}]},
            "sort": {"_id": 1},
        },
        expected=[{"_id": 3, "s": "banana"}],
        msg=(
            "Should return the collection-scan result for $type then $regex on one "
            "indexed field: both apply"
        ),
    ),
]

SINGLE_REGEX_CLAUSE_COMBINATIONS_ALL_TESTS = SEVERAL_CLAUSES_ON_ONE_INDEXED_FIELD_TESTS


@pytest.mark.parametrize("test", pytest_params(SINGLE_REGEX_CLAUSE_COMBINATIONS_ALL_TESTS))
def test_single_regex_clause_combinations(collection, test):
    """Test several predicates on one indexed field."""
    collection.insert_many(test.docs)
    if test.indexes:
        execute_command(collection, {"createIndexes": collection.name, "indexes": test.indexes})
    result = execute_command(collection, {test.command_name: collection.name, **test.args})
    assertSuccess(result, test.expected, msg=test.msg)
