"""
Tests for $rename combined with other update operators, upserts and indexes.

Tests a rename next to a $set or $inc of another field, a missing source field,
an upsert whose source field is missing, a target path through a scalar when the
source is missing, and a rename of an indexed field.
"""

from dataclasses import dataclass
from typing import Any

import pytest

from documentdb_tests.compatibility.tests.core.operator.update.utils import UpdateTestCase
from documentdb_tests.framework.assertions import assertSuccess, assertSuccessPartial
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params


@dataclass(frozen=True)
class RenameCombinedCase(UpdateTestCase):
    """Rename case read back with a find command."""

    index: Any = None
    find_filter: Any = None
    hint: Any = None


# Property [Rename Combined With Other Operators]: a rename and another operator
# on a different field both apply.
COMBINED_TESTS: list[RenameCombinedCase] = [
    RenameCombinedCase(
        "rename_with_set_on_other_field",
        setup_docs=[{"_id": 1, "a": 1, "b": 2}],
        query={"_id": 1},
        update={"$rename": {"a": "c"}, "$set": {"b": 5}},
        find_filter={"_id": 1},
        expected=[{"b": 5, "c": 1}],
        msg="$rename should apply together with a $set of another field",
    ),
    RenameCombinedCase(
        "missing_source_with_set",
        setup_docs=[{"_id": 1, "b": 1}],
        query={"_id": 1},
        update={"$rename": {"a": "b"}, "$set": {"x": 1}},
        find_filter={"_id": 1},
        expected=[{"b": 1, "x": 1}],
        msg="$rename of a missing source should leave the target and still apply $set",
    ),
    RenameCombinedCase(
        "missing_source_with_inc",
        setup_docs=[{"_id": 1, "b": 1}],
        query={"_id": 1},
        update={"$rename": {"a": "b"}, "$inc": {"x": 1}},
        find_filter={"_id": 1},
        expected=[{"b": 1, "x": 1}],
        msg="$rename of a missing source should leave the target and still apply $inc",
    ),
]


@pytest.mark.parametrize("test", pytest_params(COMBINED_TESTS))
def test_rename_combined_updates(collection, test: RenameCombinedCase):
    """Test $rename together with other operators."""
    collection.insert_many(test.setup_docs)
    execute_command(
        collection,
        {"update": collection.name, "updates": [{"q": test.query, "u": test.update}]},
    )
    result = execute_command(
        collection,
        {"find": collection.name, "filter": test.find_filter, "projection": {"_id": 0}},
    )
    assertSuccess(result, test.expected, msg=test.msg)


# Property [Rename Missing Source Upsert]: an upsert whose rename source is missing
# inserts the document built from the query and the other operator.
UPSERT_TESTS: list[RenameCombinedCase] = [
    RenameCombinedCase(
        "missing_source_upsert_with_set",
        query={"b": 1},
        update={"$rename": {"a": "b"}, "$set": {"c": 1}},
        find_filter={"b": 1},
        expected=[{"b": 1, "c": 1}],
        msg="upsert with $rename of a missing source and $set should insert the query field",
    ),
    RenameCombinedCase(
        "missing_source_upsert_with_inc",
        query={"b": 1, "c": 2},
        update={"$rename": {"a": "b"}, "$inc": {"c": 1}},
        find_filter={"b": 1},
        expected=[{"b": 1, "c": 3}],
        msg="upsert with $rename of a missing source and $inc should apply $inc to the query value",
    ),
]


@pytest.mark.parametrize("test", pytest_params(UPSERT_TESTS))
def test_rename_missing_source_upsert(collection, test: RenameCombinedCase):
    """Test $rename with a missing source field in an upsert."""
    execute_command(
        collection,
        {
            "update": collection.name,
            "updates": [{"q": test.query, "u": test.update, "upsert": True}],
        },
    )
    result = execute_command(
        collection,
        {"find": collection.name, "filter": test.find_filter, "projection": {"_id": 0}},
    )
    assertSuccess(result, test.expected, msg=test.msg)


# Property [Rename Missing Source]: a missing source with a target path through a
# scalar is a no-op, not an error.
MISSING_SOURCE_TESTS: list[RenameCombinedCase] = [
    RenameCombinedCase(
        "missing_source_target_traverses_scalar",
        setup_docs=[{"_id": 1, "a": 1, "c": 4}],
        query={"_id": 1},
        update={"$rename": {"b": "c.d"}},
        expected={"n": 1, "nModified": 0},
        msg="$rename of a missing source to a path through a scalar should modify nothing",
    ),
]


@pytest.mark.parametrize("test", pytest_params(MISSING_SOURCE_TESTS))
def test_rename_missing_source(collection, test: RenameCombinedCase):
    """Test $rename with a missing source field and an unusable target path."""
    collection.insert_many(test.setup_docs)
    result = execute_command(
        collection,
        {"update": collection.name, "updates": [{"q": test.query, "u": test.update}]},
    )
    assertSuccessPartial(result, test.expected, msg=test.msg)


# Property [Rename With Index]: an index on the renamed field follows the rename.
INDEX_TESTS: list[RenameCombinedCase] = [
    RenameCombinedCase(
        "index_on_source_field",
        setup_docs=[{"_id": 1, "a": 1}],
        index={"a": 1},
        query={"_id": 1},
        update={"$rename": {"a": "b"}},
        find_filter={"a": None},
        hint={"a": 1},
        expected=[{"b": 1}],
        msg="a query by the old indexed field should find the renamed document as null",
    ),
    RenameCombinedCase(
        "index_on_target_field",
        setup_docs=[{"_id": 1, "b": 1}],
        index={"a": 1},
        query={"_id": 1},
        update={"$rename": {"b": "a"}},
        find_filter={"a": 1},
        hint={"a": 1},
        expected=[{"a": 1}],
        msg="a query by the new indexed field should find the renamed document",
    ),
]


@pytest.mark.parametrize("test", pytest_params(INDEX_TESTS))
def test_rename_with_index(collection, test: RenameCombinedCase):
    """Test $rename of an indexed field."""
    collection.insert_many(test.setup_docs)
    collection.create_index(list(test.index.items()))
    execute_command(
        collection,
        {"update": collection.name, "updates": [{"q": test.query, "u": test.update}]},
    )
    result = execute_command(
        collection,
        {
            "find": collection.name,
            "filter": test.find_filter,
            "hint": test.hint,
            "projection": {"_id": 0},
        },
    )
    assertSuccess(result, test.expected, msg=test.msg)
