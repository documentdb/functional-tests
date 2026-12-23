"""
Tests for $zip with an empty defaults array.

With useLongestLength, an empty defaults array pads the shorter inputs
with null, as if defaults were not given.
"""

import pytest

from documentdb_tests.compatibility.tests.core.operator.expressions.utils.expression_test_case import (  # noqa: E501
    ExpressionTestCase,
)
from documentdb_tests.compatibility.tests.core.operator.expressions.utils.utils import (  # noqa: E501
    assert_expression_result,
    execute_expression,
)
from documentdb_tests.framework.parametrize import pytest_params

# Property [Empty Defaults]: an empty defaults array pads with null like no defaults.
EMPTY_DEFAULTS_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "longest_two_inputs",
        expression={"$zip": {"inputs": [[1, 2], [3]], "useLongestLength": True, "defaults": []}},
        expected=[[1, 3], [2, None]],
        msg="$zip should pad the shorter input with null when defaults is empty",
    ),
]


@pytest.mark.parametrize("test", pytest_params(EMPTY_DEFAULTS_TESTS))
def test_zip_empty_defaults(collection, test):
    """Test $zip with an empty defaults array."""
    result = execute_expression(collection, test.expression)
    assert_expression_result(result, expected=test.expected, msg=test.msg)
