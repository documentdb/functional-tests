"""Tests for $pull with paths through arrays.

Covers: a field name that crosses an array of documents or of scalars, a path two array
levels deep, and a condition applied to an array holding documents and arrays.
"""

import pytest

from documentdb_tests.compatibility.tests.core.operator.update.utils import UpdateTestCase
from documentdb_tests.framework.assertions import assertFailureCode, assertSuccess
from documentdb_tests.framework.error_codes import PATH_NOT_VIABLE_ERROR
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

# Property [Path Through Array]: a $pull path cannot cross an array by field name.
PULL_ARRAY_PATH_ERROR_TESTS: list[UpdateTestCase] = [
    UpdateTestCase(
        "pull_field_through_array_of_documents",
        setup_docs=[{"_id": 1, "parts": [{"tags": [1, 2, 3]}, {"tags": [2, 4]}]}],
        query={"_id": 1},
        update={"$pull": {"parts.tags": 2}},
        error_code=PATH_NOT_VIABLE_ERROR,
        msg="Should reject a field name that crosses an array of documents with error 28",
    ),
    UpdateTestCase(
        "pull_two_levels_through_arrays",
        setup_docs=[{"_id": 1, "parts": [{"tags": [{"k": 1}]}, {"tags": [{"k": 2}]}]}],
        query={"_id": 1},
        update={"$pull": {"parts.tags.k": 2}},
        error_code=PATH_NOT_VIABLE_ERROR,
        msg="Should reject a path that crosses two array levels by field name with error 28",
    ),
    UpdateTestCase(
        "pull_field_through_array_of_scalars",
        setup_docs=[{"_id": 1, "parts": [6, "x", 2.5]}],
        query={"_id": 1},
        update={"$pull": {"parts.tags": 2}},
        error_code=PATH_NOT_VIABLE_ERROR,
        msg="Should reject a field name that crosses an array of scalars with error 28",
    ),
]


# Property [Condition Over Mixed Elements]: $pull with a condition removes only the
# document elements that match and keeps elements that are arrays.
PULL_MIXED_ELEMENT_TESTS: list[UpdateTestCase] = [
    UpdateTestCase(
        "pull_condition_over_array_holding_documents_and_arrays",
        setup_docs=[{"_id": 1, "slots": [[{"w": 3}], {"w": 3}, [{"w": 4}]]}],
        query={"_id": 1},
        update={"$pull": {"slots": {"w": 3}}},
        expected={"_id": 1, "slots": [[{"w": 3}], [{"w": 4}]]},
        msg="Should remove only the document element that matches and keep the nested arrays",
    ),
]


@pytest.mark.parametrize("test", pytest_params(PULL_ARRAY_PATH_ERROR_TESTS))
def test_pull_array_path_errors(collection, test: UpdateTestCase):
    """Test $pull rejects paths that cross an array by field name."""
    collection.insert_many(test.setup_docs)
    result = execute_command(
        collection,
        {"update": collection.name, "updates": [{"q": test.query, "u": test.update}]},
    )
    assertFailureCode(result, test.error_code, msg=test.msg)  # type: ignore[arg-type]


@pytest.mark.parametrize("test", pytest_params(PULL_MIXED_ELEMENT_TESTS))
def test_pull_mixed_elements(collection, test: UpdateTestCase):
    """Test $pull with a condition over an array holding documents and arrays."""
    collection.insert_many(test.setup_docs)
    execute_command(
        collection,
        {"update": collection.name, "updates": [{"q": test.query, "u": test.update}]},
    )
    result = execute_command(
        collection, {"find": collection.name, "filter": {"_id": test.expected["_id"]}}
    )
    assertSuccess(result, [test.expected], msg=test.msg)
