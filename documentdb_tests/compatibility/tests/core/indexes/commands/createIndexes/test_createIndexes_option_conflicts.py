"""Tests for createIndexes when an index with the same name or key already exists."""

import pytest
from bson import Decimal128

from documentdb_tests.compatibility.tests.core.indexes.commands.utils.index_test_case import (
    IndexTestCase,
)
from documentdb_tests.framework.assertions import (
    assertFailureCode,
    assertSuccess,
    assertSuccessPartial,
)
from documentdb_tests.framework.error_codes import (
    INDEX_KEY_SPECS_CONFLICT_ERROR,
    INDEX_OPTIONS_CONFLICT_ERROR,
    INVALID_INDEX_SPEC_OPTION_ERROR,
)
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

pytestmark = pytest.mark.index

_FULL = {
    "key": {"f": 1},
    "name": "f_full",
    "unique": True,
    "sparse": True,
    "expireAfterSeconds": 20,
}

# Property [Errors]: an index spec that reuses an existing name with other
# options, or an invalid option on a key, is rejected.
CONFLICT_TESTS: list[IndexTestCase] = [
    IndexTestCase(
        id="plain_then_sparse_same_name",
        setup_indexes=[{"key": {"x": 1}, "name": "x_1"}],
        indexes=({"key": {"x": 1}, "name": "x_1", "sparse": True},),
        error_code=INDEX_KEY_SPECS_CONFLICT_ERROR,
        msg="Adding sparse to an existing plain index of the same name should conflict",
    ),
    IndexTestCase(
        id="plain_then_ttl_same_name",
        setup_indexes=[{"key": {"y": 1}, "name": "y_1"}],
        indexes=({"key": {"y": 1}, "name": "y_1", "expireAfterSeconds": 10},),
        error_code=INDEX_OPTIONS_CONFLICT_ERROR,
        msg="Adding a TTL to an existing plain index of the same name should conflict",
    ),
    IndexTestCase(
        id="ttl_value_change",
        setup_indexes=[{"key": {"t": 1}, "name": "t_1", "expireAfterSeconds": 10}],
        indexes=({"key": {"t": 1}, "name": "t_1", "expireAfterSeconds": 20},),
        error_code=INDEX_OPTIONS_CONFLICT_ERROR,
        msg="Changing the TTL value of an existing index should conflict",
    ),
    IndexTestCase(
        id="plain_then_ttl_as_high_precision_number",
        setup_indexes=[{"key": {"y1": 1}, "name": "y1_1"}],
        indexes=({"key": {"y1": 1}, "name": "y1_1", "expireAfterSeconds": Decimal128("10")},),
        error_code=INDEX_OPTIONS_CONFLICT_ERROR,
        msg="Adding a Decimal128 TTL to an existing plain index should conflict",
    ),
    IndexTestCase(
        id="ttl_value_change_as_high_precision_number",
        setup_indexes=[{"key": {"t1": 1}, "name": "t1_1", "expireAfterSeconds": 10}],
        indexes=({"key": {"t1": 1}, "name": "t1_1", "expireAfterSeconds": Decimal128("20")},),
        error_code=INDEX_OPTIONS_CONFLICT_ERROR,
        msg="Changing the TTL to another Decimal128 value should conflict",
    ),
    IndexTestCase(
        id="unique_sparse_then_ttl_same_name",
        setup_indexes=[{"key": {"u": 1}, "name": "u_1", "unique": True, "sparse": True}],
        indexes=({"key": {"u": 1}, "name": "u_1", "expireAfterSeconds": 10},),
        error_code=INDEX_KEY_SPECS_CONFLICT_ERROR,
        msg="Dropping unique and sparse while adding a TTL should conflict",
    ),
    IndexTestCase(
        id="full_options_with_new_name_rejected",
        setup_indexes=[_FULL],
        indexes=({**_FULL, "name": "f_other"},),
        error_code=INDEX_OPTIONS_CONFLICT_ERROR,
        msg="The same key and options under a new name should conflict",
    ),
    IndexTestCase(
        id="unique_option_on_id_key",
        indexes=({"key": {"_id": 1}, "name": "id_u", "unique": True},),
        error_code=INVALID_INDEX_SPEC_OPTION_ERROR,
        msg="Passing unique on the _id key should be rejected",
    ),
]


@pytest.mark.parametrize("test", pytest_params(CONFLICT_TESTS))
def test_createIndexes_option_conflicts(database_client, collection, test):
    """Test createIndexes against an existing index with other options."""
    database_client.create_collection(collection.name)
    if test.setup_indexes:
        execute_command(
            collection,
            {"createIndexes": collection.name, "indexes": test.setup_indexes},
        )
    result = execute_command(
        collection, {"createIndexes": collection.name, "indexes": list(test.indexes)}
    )
    assertFailureCode(result, test.error_code, msg=test.msg)


# Property [Core]: a new name, or a repeat of every option, is accepted.
ACCEPTED_TESTS: list[IndexTestCase] = [
    IndexTestCase(
        id="sparse_form_with_new_name",
        setup_indexes=[{"key": {"w": 1}, "name": "w_plain"}],
        indexes=({"key": {"w": 1}, "name": "w_sparse", "sparse": True},),
        expected={"numIndexesBefore": 2, "numIndexesAfter": 3},
        msg="A sparse variant of an existing key under a new name should be created",
    ),
    IndexTestCase(
        id="unique_form_of_existing_key_with_new_name",
        setup_indexes=[{"key": {"v": 1}, "name": "v_plain"}],
        indexes=({"key": {"v": 1}, "name": "v_unique", "unique": True},),
        expected={"numIndexesBefore": 2, "numIndexesAfter": 3},
        msg="A unique variant of an existing key under a new name should be created",
    ),
    IndexTestCase(
        id="full_options_repeated_is_noop",
        setup_indexes=[_FULL],
        indexes=(_FULL,),
        expected={
            "numIndexesBefore": 2,
            "numIndexesAfter": 2,
            "note": "all indexes already exist",
        },
        msg="Repeating an index spec with every option should change nothing",
    ),
]


@pytest.mark.parametrize("test", pytest_params(ACCEPTED_TESTS))
def test_createIndexes_option_variants_accepted(database_client, collection, test):
    """Test createIndexes with a new name or a full repeat of an existing spec."""
    database_client.create_collection(collection.name)
    execute_command(collection, {"createIndexes": collection.name, "indexes": test.setup_indexes})
    result = execute_command(
        collection, {"createIndexes": collection.name, "indexes": list(test.indexes)}
    )
    assertSuccessPartial(result, test.expected, msg=test.msg)


_BATCH = [
    {"key": {"x": 1, "q": 1}, "name": "x_1"},
    {"key": {"newf": 1}, "name": "newf_1"},
]


def test_createIndexes_batch_with_one_name_conflict(database_client, collection):
    """Test that a batch holding one name conflict is rejected."""
    database_client.create_collection(collection.name)
    execute_command(
        collection,
        {"createIndexes": collection.name, "indexes": [{"key": {"x": 1}, "name": "x_1"}]},
    )
    result = execute_command(collection, {"createIndexes": collection.name, "indexes": _BATCH})
    assertFailureCode(
        result,
        INDEX_KEY_SPECS_CONFLICT_ERROR,
        msg="A batch with one conflicting name should be rejected",
    )


def test_createIndexes_batch_with_one_name_conflict_creates_none(database_client, collection):
    """Test that a rejected batch creates none of its indexes."""
    database_client.create_collection(collection.name)
    execute_command(
        collection,
        {"createIndexes": collection.name, "indexes": [{"key": {"x": 1}, "name": "x_1"}]},
    )
    execute_command(collection, {"createIndexes": collection.name, "indexes": _BATCH})
    result = execute_command(collection, {"listIndexes": collection.name})
    assertSuccess(
        result,
        ["_id_", "x_1"],
        transform=lambda docs: sorted(d["name"] for d in docs),
        msg="Only the original indexes should exist after a rejected batch",
    )
