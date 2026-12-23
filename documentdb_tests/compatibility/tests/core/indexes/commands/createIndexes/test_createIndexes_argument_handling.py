"""Tests for createIndexes command-level argument handling.

Validates the createIndexes field (collection name), indexes field,
comment field, and valid argument patterns.
"""

import pytest

from documentdb_tests.compatibility.tests.core.indexes.commands.utils.index_test_case import (
    IndexTestCase,
    index_created_response,
)
from documentdb_tests.framework.assertions import assertFailureCode, assertSuccessPartial
from documentdb_tests.framework.error_codes import (
    INVALID_INDEX_SPEC_OPTION_ERROR,
    UNRECOGNIZED_COMMAND_FIELD_ERROR,
)
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

pytestmark = pytest.mark.index

ARGUMENT_HANDLING_TESTS: list[IndexTestCase] = [
    IndexTestCase(
        id="nonexistent_collection_auto_creates",
        indexes=({"key": {"a": 1}, "name": "a_1"},),
        msg="Should auto-create collection",
    ),
    IndexTestCase(
        id="string_comment",
        indexes=({"key": {"a": 1}, "name": "a_1"},),
        comment="test comment",
        msg="String comment should succeed",
    ),
    IndexTestCase(
        id="object_comment",
        indexes=({"key": {"a": 1}, "name": "a_1"},),
        comment={"key": "value"},
        msg="Object comment should succeed",
    ),
    IndexTestCase(
        id="write_concern_w1_accepted",
        indexes=({"key": {"a": 1}, "name": "a_1"},),
        write_concern={"w": 1},
        msg="Write concern with w 1 should succeed",
    ),
    IndexTestCase(
        id="ignore_unknown_options_true_unknown_option_accepted",
        indexes=({"key": {"a": 1}, "name": "a_1", "futureOption": 1},),
        command_options={"ignoreUnknownIndexOptions": True},
        msg="Unknown index option should be ignored when ignoreUnknownIndexOptions is true",
    ),
]


@pytest.mark.parametrize("test", pytest_params(ARGUMENT_HANDLING_TESTS))
def test_createIndexes_argument_handling(collection, test):
    """Test createIndexes argument handling patterns."""
    cmd = {
        "createIndexes": collection.name,
        "indexes": list(test.indexes),
    }
    if test.comment is not None:
        cmd["comment"] = test.comment
    if test.write_concern is not None:
        cmd["writeConcern"] = test.write_concern
    if test.command_options:
        cmd.update(test.command_options)
    result = execute_command(collection, cmd)
    assertSuccessPartial(result, index_created_response(), test.msg)


ARGUMENT_ERROR_TESTS: list[IndexTestCase] = [
    IndexTestCase(
        id="unknown_command_field_rejected",
        indexes=({"key": {"a": 1}, "name": "a_1"},),
        command_options={"unknownCommandField": 1},
        error_code=UNRECOGNIZED_COMMAND_FIELD_ERROR,
        msg="Unknown command field should fail with 40415",
    ),
    IndexTestCase(
        id="ignore_unknown_options_false_unknown_option_rejected",
        indexes=({"key": {"a": 1}, "name": "a_1", "futureOption": 1},),
        command_options={"ignoreUnknownIndexOptions": False},
        error_code=INVALID_INDEX_SPEC_OPTION_ERROR,
        msg="Unknown index option should fail when ignoreUnknownIndexOptions is false",
    ),
]


@pytest.mark.parametrize("test", pytest_params(ARGUMENT_ERROR_TESTS))
def test_createIndexes_argument_errors(collection, test):
    """Test createIndexes rejects invalid command-level arguments."""
    cmd = {"createIndexes": collection.name, "indexes": list(test.indexes)}
    cmd.update(test.command_options)
    result = execute_command(collection, cmd)
    assertFailureCode(result, test.error_code, test.msg)


INDEX_NS_TESTS: list[IndexTestCase] = [
    IndexTestCase(
        id="index_ns_matching_namespace_accepted",
        input="{db}.{coll}",
        msg="Index ns naming the target namespace should be accepted",
    ),
    IndexTestCase(
        id="index_ns_other_database_accepted",
        input="otherdb.{coll}",
        msg="Index ns naming another database should be accepted",
    ),
    IndexTestCase(
        id="index_ns_without_dot_accepted",
        input="nodot",
        msg="Index ns without a dot should be accepted",
    ),
]


@pytest.mark.parametrize("test", pytest_params(INDEX_NS_TESTS))
def test_createIndexes_index_ns(collection, test):
    """Test createIndexes accepts an ns field in the index spec."""
    ns = test.input.format(db=collection.database.name, coll=collection.name)
    result = execute_command(
        collection,
        {
            "createIndexes": collection.name,
            "indexes": [{"key": {"a": 1}, "name": "a_1", "ns": ns}],
        },
    )
    assertSuccessPartial(result, index_created_response(), test.msg)


def test_createIndexes_multiple_indexes(collection):
    """Test createIndexes with multiple index specs succeeds."""
    result = execute_command(
        collection,
        {
            "createIndexes": collection.name,
            "indexes": [
                {"key": {"a": 1}, "name": "a_1"},
                {"key": {"b": 1}, "name": "b_1"},
            ],
        },
    )
    assertSuccessPartial(
        result, index_created_response(num_indexes_after=3), "Multiple indexes should succeed"
    )


def test_createIndexes_same_key_diff_directions_in_batch(database_client):
    """Test same key but different directions in same request succeeds."""
    coll = database_client["diff_dir_batch"]
    coll.drop()
    result = execute_command(
        coll,
        {
            "createIndexes": coll.name,
            "indexes": [
                {"key": {"a": 1}, "name": "a_asc"},
                {"key": {"a": -1}, "name": "a_desc"},
            ],
        },
    )
    assertSuccessPartial(
        result,
        index_created_response(num_indexes_after=3),
        "Same key different directions should succeed",
    )
    coll.drop()


def test_createIndexes_max_64_indexes_succeeds(database_client):
    """Test creating 63 indexes (plus _id = 64 total) succeeds."""
    coll = database_client["max_idx_limit_test"]
    coll.drop()
    indexes = [{"key": {f"f{i}": 1}, "name": f"f{i}_1"} for i in range(63)]
    result = execute_command(
        coll,
        {
            "createIndexes": coll.name,
            "indexes": indexes,
        },
    )
    assertSuccessPartial(
        result, index_created_response(num_indexes_after=64), "63 indexes + _id = 64 should succeed"
    )
    coll.drop()
