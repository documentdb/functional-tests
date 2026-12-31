"""Tests for createIndexes against indexes that already exist.

Validates conflicts when a second spec repeats a key or a name with other
options, specs that differ only by name, no-op responses, the _id index
rules, an unknown command field, and index counts in the response.
"""

import pytest
from bson import Decimal128

from documentdb_tests.compatibility.tests.core.indexes.commands.utils.index_test_case import (
    IndexTestCase,
    index_created_response,
)
from documentdb_tests.framework.assertions import (
    assertFailureCode,
    assertResult,
    assertSuccessPartial,
)
from documentdb_tests.framework.error_codes import (
    BAD_VALUE_ERROR,
    INDEX_KEY_SPECS_CONFLICT_ERROR,
    INDEX_OPTIONS_CONFLICT_ERROR,
    INVALID_INDEX_SPEC_OPTION_ERROR,
    UNRECOGNIZED_COMMAND_FIELD_ERROR,
)
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.property_checks import Eq, Gte, Lte, NotExists

pytestmark = pytest.mark.index

PLAIN_Y = [{"key": {"y": 1}, "name": "y_1"}]
TTL_Y = [{"key": {"y": 1}, "name": "y_1", "expireAfterSeconds": 10}]
COMPLEX_Y = {
    "key": {"y": 1},
    "name": "complex_y",
    "unique": True,
    "sparse": True,
    "expireAfterSeconds": 20,
}
ALREADY_EXIST = {"note": "all indexes already exist"}

# Property [Option conflict]: repeating a key or name with different options
# is rejected; the same options under another name are accepted or rejected
# by what differs.
CONFLICT_TESTS: list[IndexTestCase] = [
    IndexTestCase(
        id="sparse_added_same_name_fails",
        setup_indexes=PLAIN_Y,
        indexes=({"key": {"y": 1}, "name": "y_1", "sparse": True},),
        error_code=INDEX_KEY_SPECS_CONFLICT_ERROR,
        msg="Adding sparse to an existing index of the same name should fail",
    ),
    IndexTestCase(
        id="ttl_added_same_name_fails",
        setup_indexes=PLAIN_Y,
        indexes=({"key": {"y": 1}, "name": "y_1", "expireAfterSeconds": 10},),
        error_code=INDEX_OPTIONS_CONFLICT_ERROR,
        msg="Adding a TTL to an existing index of the same name should fail",
    ),
    IndexTestCase(
        id="ttl_value_changed_fails",
        setup_indexes=TTL_Y,
        indexes=({"key": {"y": 1}, "name": "y_1", "expireAfterSeconds": 20},),
        error_code=INDEX_OPTIONS_CONFLICT_ERROR,
        msg="Changing the TTL value of an existing index should fail",
    ),
    IndexTestCase(
        id="ttl_decimal_added_fails",
        setup_indexes=PLAIN_Y,
        indexes=({"key": {"y": 1}, "name": "y_1", "expireAfterSeconds": Decimal128("10")},),
        error_code=INDEX_OPTIONS_CONFLICT_ERROR,
        msg="Adding a Decimal128 TTL to an existing index of the same name should fail",
    ),
    IndexTestCase(
        id="ttl_decimal_value_changed_fails",
        setup_indexes=TTL_Y,
        indexes=({"key": {"y": 1}, "name": "y_1", "expireAfterSeconds": Decimal128("20")},),
        error_code=INDEX_OPTIONS_CONFLICT_ERROR,
        msg="Changing the TTL to another Decimal128 value should fail",
    ),
    IndexTestCase(
        id="ttl_added_to_unique_sparse_fails",
        setup_indexes=[{"key": {"y": 1}, "name": "y_1", "unique": True, "sparse": True}],
        indexes=({"key": {"y": 1}, "name": "y_1", "expireAfterSeconds": 10},),
        error_code=INDEX_KEY_SPECS_CONFLICT_ERROR,
        msg="Adding a TTL to a unique sparse index of the same name should fail",
    ),
    IndexTestCase(
        id="identical_options_other_name_fails",
        setup_indexes=[COMPLEX_Y],
        indexes=({**COMPLEX_Y, "name": "complex_y_copy"},),
        error_code=INDEX_OPTIONS_CONFLICT_ERROR,
        msg="The same key and options under another name should fail",
    ),
    IndexTestCase(
        id="id_key_unique_true_fails",
        setup_indexes=PLAIN_Y,
        indexes=({"key": {"_id": 1}, "name": "id_unique", "unique": True},),
        error_code=INVALID_INDEX_SPEC_OPTION_ERROR,
        msg="Passing unique true for the _id key should fail",
    ),
    IndexTestCase(
        id="id_descending_in_batch_fails",
        indexes=(
            {"key": {"_id": -1}, "name": "id_desc"},
            {"key": {"a": 1}, "name": "a_1"},
        ),
        error_code=BAD_VALUE_ERROR,
        msg="A descending _id key in the first spec of a batch should fail the command",
    ),
    IndexTestCase(
        id="unrecognized_top_level_field_fails",
        indexes=({"key": {"a": 1}, "name": "a_1"},),
        command_options={"unknownCommandField": 1},
        error_code=UNRECOGNIZED_COMMAND_FIELD_ERROR,
        msg="An unknown field on the command should fail",
    ),
]

# Property [Response counts]: index counts and notes reflect the indexes
# that existed before and after the command.
RESPONSE_TESTS: list[IndexTestCase] = [
    IndexTestCase(
        id="sparse_other_name_succeeds",
        setup_indexes=PLAIN_Y,
        indexes=({"key": {"y": 1}, "name": "y_sparse", "sparse": True},),
        expected=index_created_response(2, 3),
        msg="A sparse index on the same key under another name should be created",
    ),
    IndexTestCase(
        id="unique_other_name_succeeds",
        setup_indexes=PLAIN_Y,
        indexes=({"key": {"y": 1}, "name": "y_unique", "unique": True},),
        expected=index_created_response(2, 3),
        msg="A unique index on the same key under another name should be created",
    ),
    IndexTestCase(
        id="identical_complex_spec_noop",
        setup_indexes=[COMPLEX_Y],
        indexes=(COMPLEX_Y,),
        expected={"numIndexesBefore": 2, "numIndexesAfter": 2, **ALREADY_EXIST},
        msg="Repeating an identical spec should be a no-op",
    ),
    IndexTestCase(
        id="id_key_other_name_noop",
        setup_indexes=PLAIN_Y,
        indexes=({"key": {"_id": 1}, "name": "id_other"},),
        expected={"numIndexesBefore": 2, "numIndexesAfter": 2, **ALREADY_EXIST},
        msg="An ascending _id key under another name should be a no-op",
    ),
    IndexTestCase(
        id="compound_all_descending_creates",
        indexes=({"key": {"a": -1, "b": -1}, "name": "ab_desc"},),
        expected=index_created_response(),
        msg="A compound index with all descending keys should be created",
    ),
    IndexTestCase(
        id="compound_sparse_creates",
        indexes=({"key": {"a": 1, "b": -1}, "name": "ab_sparse", "sparse": True},),
        expected=index_created_response(),
        msg="A sparse compound index should be created",
    ),
    IndexTestCase(
        id="single_key_custom_name_creates",
        setup_indexes=PLAIN_Y,
        indexes=({"key": {"a": 1}, "name": "custom_a"},),
        expected=index_created_response(2, 3),
        msg="A single-key index with a custom name should be created",
    ),
    IndexTestCase(
        id="compound_dotted_path_creates",
        setup_indexes=[
            {"key": {"x": 1}, "name": "x_1"},
            {"key": {"y": 1}, "name": "y_1"},
            {"key": {"z": 1}, "name": "z_1"},
        ],
        indexes=({"key": {"a.b": 1, "b": 1}, "name": "ab_dotted"},),
        expected=index_created_response(4, 5),
        msg="A compound index with a dotted path should be created",
    ),
]


def _run(collection, test):
    if test.setup_indexes:
        execute_command(
            collection,
            {"createIndexes": collection.name, "indexes": list(test.setup_indexes)},
        )
    command = {"createIndexes": collection.name, "indexes": list(test.indexes)}
    command.update(test.command_options or {})
    return execute_command(collection, command)


@pytest.mark.parametrize("test", pytest_params(CONFLICT_TESTS))
def test_createIndexes_existing_index_conflicts(collection, test):
    """Test createIndexes against existing indexes fails with the expected code."""
    assertFailureCode(_run(collection, test), test.error_code, test.msg)


@pytest.mark.parametrize("test", pytest_params(RESPONSE_TESTS))
def test_createIndexes_response_counts(collection, test):
    """Test createIndexes against existing indexes reports the expected counts."""
    assertSuccessPartial(_run(collection, test), test.expected, test.msg)


def test_createIndexes_unique_sparse_ttl_on_new_collection(collection):
    """Test a unique sparse TTL index on a new collection creates the collection."""
    result = execute_command(
        collection,
        {"createIndexes": collection.name, "indexes": [COMPLEX_Y]},
    )
    assertSuccessPartial(
        result,
        {**index_created_response(), "createdCollectionAutomatically": True},
        "A unique sparse TTL index should create the collection",
    )


def test_createIndexes_noop_reply_has_no_created_collection_automatically(collection):
    """Test a repeated createIndexes reply reports counts and a note, not a created collection."""
    collection.insert_one({"_id": 0, "a": 1})
    command = {"createIndexes": collection.name, "indexes": PLAIN_Y}
    execute_command(collection, command)
    result = execute_command(collection, command)
    assertResult(
        result,
        expected={
            "numIndexesBefore": Eq(2),
            "numIndexesAfter": Eq(2),
            "note": Eq("all indexes already exist"),
            "ok": [Gte(1), Lte(1)],
            "createdCollectionAutomatically": NotExists(),
        },
        raw_res=True,
        msg="A repeated createIndexes should reply with counts and a note and no"
        " createdCollectionAutomatically field",
    )
