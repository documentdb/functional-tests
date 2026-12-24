"""Tests for $pull operator error cases.

Covers: operand-shape validation, invalid field paths, unknown query operators,
and distance-sorting operators in the condition.
"""

import pytest

from documentdb_tests.compatibility.tests.core.operator.update.utils import UpdateTestCase
from documentdb_tests.framework.assertions import assertFailureCode
from documentdb_tests.framework.error_codes import (
    BAD_VALUE_ERROR,
    EMPTY_FIELD_NAME_ERROR,
    FAILED_TO_PARSE_ERROR,
    NEAR_NOT_ALLOWED_ERROR,
)
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

PULL_ERROR_TESTS: list[UpdateTestCase] = [
    UpdateTestCase(
        "non_document_operand_integer",
        setup_docs=[{"_id": 1, "arr": [1, 2, 3]}],
        query={"_id": 1},
        update={"$pull": 1},
        error_code=FAILED_TO_PARSE_ERROR,
        msg="Should error when $pull operand is not a document",
    ),
    UpdateTestCase(
        "non_document_operand_array",
        setup_docs=[{"_id": 1, "arr": [1, 2, 3]}],
        query={"_id": 1},
        update={"$pull": []},
        error_code=FAILED_TO_PARSE_ERROR,
        msg="Should error when $pull operand is an array",
    ),
    UpdateTestCase(
        "invalid_dot_path",
        setup_docs=[{"_id": 1, "arr": [1, 2, 3]}],
        query={"_id": 1},
        update={"$pull": {"a..b": 1}},
        error_code=EMPTY_FIELD_NAME_ERROR,
        msg="Should error when $pull field has invalid dot-path",
    ),
    UpdateTestCase(
        "empty_field_name",
        setup_docs=[{"_id": 1, "arr": [1, 2, 3]}],
        query={"_id": 1},
        update={"$pull": {"": 1}},
        error_code=EMPTY_FIELD_NAME_ERROR,
        msg="Should error when $pull field name is empty",
    ),
    UpdateTestCase(
        "unknown_query_operator_in_condition",
        setup_docs=[{"_id": 1, "arr": [1, 2, 3]}],
        query={"_id": 1},
        update={"$pull": {"arr": {"$badop": 1}}},
        error_code=BAD_VALUE_ERROR,
        msg="Should error when $pull condition uses unknown query operator",
    ),
    UpdateTestCase(
        "leading_dot_path",
        setup_docs=[{"_id": 1, "arr": [1, 2, 3]}],
        query={"_id": 1},
        update={"$pull": {".arr": 1}},
        error_code=EMPTY_FIELD_NAME_ERROR,
        msg="Should error when $pull field has leading dot",
    ),
    UpdateTestCase(
        "trailing_dot_path",
        setup_docs=[{"_id": 1, "arr": [1, 2, 3]}],
        query={"_id": 1},
        update={"$pull": {"arr.": 1}},
        error_code=EMPTY_FIELD_NAME_ERROR,
        msg="Should error when $pull field has trailing dot",
    ),
    UpdateTestCase(
        "near_geojson_point_condition",
        setup_docs=[{"_id": 1, "pts": [{"loc": {"type": "Point", "coordinates": [0, 0]}}]}],
        query={"_id": 1},
        update={"$pull": {"pts": {"loc": {"$near": {"type": "Point", "coordinates": [0, 0]}}}}},
        error_code=NEAR_NOT_ALLOWED_ERROR,
        msg="Should error with 5626500 when the $pull condition uses $near",
    ),
    UpdateTestCase(
        "nearSphere_geometry_condition",
        setup_docs=[{"_id": 1, "pts": [{"loc": {"type": "Point", "coordinates": [0, 0]}}]}],
        query={"_id": 1},
        update={
            "$pull": {
                "pts": {
                    "loc": {"$nearSphere": {"$geometry": {"type": "Point", "coordinates": [0, 0]}}}
                }
            }
        },
        error_code=NEAR_NOT_ALLOWED_ERROR,
        msg="Should error with 5626500 when the $pull condition uses $nearSphere",
    ),
]


@pytest.mark.parametrize("test", pytest_params(PULL_ERROR_TESTS))
def test_pull_errors(collection, test: UpdateTestCase):
    """Test $pull operator error cases."""
    collection.insert_many(test.setup_docs)
    result = execute_command(
        collection,
        {"update": collection.name, "updates": [{"q": test.query, "u": test.update}]},
    )
    assertFailureCode(result, test.error_code, msg=test.msg)  # type: ignore[arg-type]
