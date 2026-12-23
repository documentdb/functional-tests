"""
Tests for $last of a field path that runs through nested arrays of documents.

Covers a path through an array of documents whose last element holds another
array of documents, so the resolved value is an array of arrays and $last
returns the inner array.
"""

from __future__ import annotations

import pytest

from documentdb_tests.compatibility.tests.core.operator.expressions.accumulator.last.utils.last_common import (  # noqa: E501
    LastTest,
)
from documentdb_tests.compatibility.tests.core.operator.expressions.utils.utils import (
    assert_expression_result,
    execute_expression_with_insert,
)
from documentdb_tests.framework.parametrize import pytest_params

# Property [Field Paths]: a path through nested arrays of documents resolves to
# an array holding one array per element that has the field, and $last returns
# the last of them without flattening it.
LAST_FIELD_PATH_TESTS: list[LastTest] = [
    LastTest(
        "last_of_path_through_nested_array_of_documents",
        value="$items.v.w",
        document={"items": [{"v": "x"}, {"v": 7}, {"v": [{"w": 9}]}]},
        expected=[9],
        msg="$last should return the inner array resolved from a path through nested arrays",
    ),
]


@pytest.mark.parametrize("test_case", pytest_params(LAST_FIELD_PATH_TESTS))
def test_last_field_path_arrays(collection, test_case: LastTest):
    """Test $last of a field path through nested arrays of documents."""
    result = execute_expression_with_insert(
        collection, {"$last": test_case.value}, test_case.document
    )
    assert_expression_result(
        result,
        expected=test_case.expected,
        error_code=test_case.error_code,
        msg=test_case.msg,
    )
