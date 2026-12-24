"""Tests for $push with $slice on paths through arrays.

Covers: a field name that crosses an array of documents and a path two array levels deep.
"""

import pytest

from documentdb_tests.compatibility.tests.core.operator.update.utils import UpdateTestCase
from documentdb_tests.framework.assertions import assertFailureCode
from documentdb_tests.framework.error_codes import PATH_NOT_VIABLE_ERROR
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

# Property [Path Through Array]: $push with $slice cannot create a field through an array.
SLICE_ARRAY_PATH_ERROR_TESTS: list[UpdateTestCase] = [
    UpdateTestCase(
        "push_slice_field_through_array_of_documents",
        setup_docs=[{"_id": 1, "parts": [{"tags": [1, 2, 3]}, {"tags": [2, 4]}]}],
        query={"_id": 1},
        update={"$push": {"parts.tags": {"$each": [9], "$slice": -2}}},
        error_code=PATH_NOT_VIABLE_ERROR,
        msg=(
            "Should reject $push with $slice on a field name that crosses an array "
            "of documents with error 28"
        ),
    ),
    UpdateTestCase(
        "push_slice_two_levels_through_arrays",
        setup_docs=[{"_id": 1, "parts": [{"tags": [{"k": 1}]}, {"tags": [{"k": 2}]}]}],
        query={"_id": 1},
        update={"$push": {"parts.tags.k": {"$each": [9], "$slice": -2}}},
        error_code=PATH_NOT_VIABLE_ERROR,
        msg=(
            "Should reject $push with $slice on a path that crosses two array "
            "levels with error 28"
        ),
    ),
]


@pytest.mark.parametrize("test", pytest_params(SLICE_ARRAY_PATH_ERROR_TESTS))
def test_update_slice_array_path_errors(collection, test: UpdateTestCase):
    """Test $push with $slice rejects paths that cross an array by field name."""
    collection.insert_many(test.setup_docs)
    result = execute_command(
        collection,
        {"update": collection.name, "updates": [{"q": test.query, "u": test.update}]},
    )
    assertFailureCode(result, test.error_code, msg=test.msg)  # type: ignore[arg-type]
