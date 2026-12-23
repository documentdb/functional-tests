"""
Path rule tests for the $rename update operator.

Tests source and target paths that are nested inside each other, dynamic
(positional) paths, empty path components, and $set paths that collide with the
rename target.
"""

from typing import cast

import pytest

from documentdb_tests.compatibility.tests.core.operator.update.utils import UpdateTestCase
from documentdb_tests.framework.assertions import assertFailureCode
from documentdb_tests.framework.error_codes import (
    BAD_VALUE_ERROR,
    CONFLICTING_UPDATE_OPERATORS_ERROR,
    EMPTY_FIELD_NAME_ERROR,
)
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

# Property [Rename Path Conflicts]: the source and the target may not lie on one path.
NESTED_PATH_TESTS: list[UpdateTestCase] = [
    UpdateTestCase(
        "target_is_child_of_source",
        setup_docs=[{"_id": 1, "a": 2}],
        query={"_id": 1},
        update={"$rename": {"a": "a.b"}},
        error_code=BAD_VALUE_ERROR,
        msg="$rename of a field to a child path of itself should error",
    ),
    UpdateTestCase(
        "source_is_child_of_target",
        setup_docs=[{"_id": 1, "a": {"b": 2}}],
        query={"_id": 1},
        update={"$rename": {"a.b": "a"}},
        error_code=BAD_VALUE_ERROR,
        msg="$rename of a child path to its parent field should error",
    ),
]

# Property [Rename Dynamic Target]: a positional path is not allowed as the target.
DYNAMIC_TARGET_TESTS: list[UpdateTestCase] = [
    UpdateTestCase(
        "target_all_positional",
        setup_docs=[{"_id": 1, "a": 2}],
        query={"_id": 1},
        update={"$rename": {"a": "b.$[]"}},
        error_code=BAD_VALUE_ERROR,
        msg="$rename to an all-positional target should error",
    ),
    UpdateTestCase(
        "target_filtered_positional",
        setup_docs=[{"_id": 1, "a": 2}],
        query={"_id": 1},
        update={"$rename": {"a": "b.$[x]"}},
        error_code=BAD_VALUE_ERROR,
        msg="$rename to a filtered-positional target should error",
    ),
    UpdateTestCase(
        "target_positional",
        setup_docs=[{"_id": 1, "a": 2}],
        query={"_id": 1},
        update={"$rename": {"a": "b.$"}},
        error_code=BAD_VALUE_ERROR,
        msg="$rename to a positional target should error",
    ),
]

# Property [Rename Dynamic Source]: a positional path is not allowed as the source.
DYNAMIC_SOURCE_TESTS: list[UpdateTestCase] = [
    UpdateTestCase(
        "source_positional",
        setup_docs=[{"_id": 1, "a": 2}],
        query={"_id": 1},
        update={"$rename": {"a.$": "b"}},
        error_code=BAD_VALUE_ERROR,
        msg="$rename from a positional source should error",
    ),
]

# Property [Rename Empty Path Component]: a leading or trailing dot leaves an empty
# path component, which is rejected.
EMPTY_COMPONENT_TESTS: list[UpdateTestCase] = [
    UpdateTestCase(
        "source_leading_dot",
        setup_docs=[{"_id": 1, "a": 2}],
        query={"_id": 1},
        update={"$rename": {".a": "b"}},
        error_code=EMPTY_FIELD_NAME_ERROR,
        msg="$rename from a source with a leading dot should error",
    ),
    UpdateTestCase(
        "target_leading_dot",
        setup_docs=[{"_id": 1, "a": 2}],
        query={"_id": 1},
        update={"$rename": {"a": ".b"}},
        error_code=EMPTY_FIELD_NAME_ERROR,
        msg="$rename to a target with a leading dot should error",
    ),
    UpdateTestCase(
        "source_trailing_dot",
        setup_docs=[{"_id": 1, "a": 2}],
        query={"_id": 1},
        update={"$rename": {"a.": "b"}},
        error_code=EMPTY_FIELD_NAME_ERROR,
        msg="$rename from a source with a trailing dot should error",
    ),
]

# Property [Rename Update Conflicts]: a $set path that is a parent or a child of the
# rename target conflicts with it.
UPDATE_CONFLICT_TESTS: list[UpdateTestCase] = [
    UpdateTestCase(
        "set_child_of_rename_target",
        setup_docs=[{"_id": 1, "a": 2}],
        query={"_id": 1},
        update={"$set": {"b.c": 1}, "$rename": {"a": "b"}},
        error_code=CONFLICTING_UPDATE_OPERATORS_ERROR,
        msg="$set of a child of the $rename target should conflict",
    ),
    UpdateTestCase(
        "set_parent_of_rename_target",
        setup_docs=[{"_id": 1, "a": 2}],
        query={"_id": 1},
        update={"$set": {"b": 1}, "$rename": {"a": "b.c"}},
        error_code=CONFLICTING_UPDATE_OPERATORS_ERROR,
        msg="$set of the parent of the $rename target should conflict",
    ),
]

ALL_TESTS = (
    NESTED_PATH_TESTS
    + DYNAMIC_TARGET_TESTS
    + DYNAMIC_SOURCE_TESTS
    + EMPTY_COMPONENT_TESTS
    + UPDATE_CONFLICT_TESTS
)


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_rename_path_conflicts(collection, test: UpdateTestCase):
    """Test $rename path rules."""
    collection.insert_many(test.setup_docs)

    result = execute_command(
        collection,
        {"update": collection.name, "updates": [{"q": test.query, "u": test.update}]},
    )
    assertFailureCode(result, cast(int, test.error_code), msg=test.msg)
