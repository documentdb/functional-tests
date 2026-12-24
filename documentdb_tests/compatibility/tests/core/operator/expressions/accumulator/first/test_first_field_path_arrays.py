"""
Tests for $first of a field path that runs through an array of documents.

Covers a path whose resolved value is the array of each element's field
value, of which $first returns the first one.
"""

from __future__ import annotations

import pytest

from documentdb_tests.compatibility.tests.core.operator.expressions.accumulator.first.utils.first_common import (  # noqa: E501
    FirstTest,
)
from documentdb_tests.compatibility.tests.core.operator.expressions.utils.utils import (
    assert_expression_result,
    execute_expression_with_insert,
)
from documentdb_tests.framework.parametrize import pytest_params

# Property [Field Paths]: a path through an array of documents resolves to the
# array of the elements' field values, and $first returns its first element.
FIRST_FIELD_PATH_TESTS: list[FirstTest] = [
    FirstTest(
        "first_of_path_through_array_of_documents",
        value="$items.v",
        document={"items": [{"v": "x"}, {"v": 7}, {"v": [{"w": 9}]}]},
        expected="x",
        msg="$first should return the first element's field value of a path through an array",
    ),
]


@pytest.mark.parametrize("test_case", pytest_params(FIRST_FIELD_PATH_TESTS))
def test_first_field_path_arrays(collection, test_case: FirstTest):
    """Test $first of a field path through an array of documents."""
    result = execute_expression_with_insert(
        collection, {"$first": test_case.value}, test_case.document
    )
    assert_expression_result(
        result,
        expected=test_case.expected,
        error_code=test_case.error_code,
        msg=test_case.msg,
    )
