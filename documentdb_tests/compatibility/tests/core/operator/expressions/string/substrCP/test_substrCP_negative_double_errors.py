"""
$substrCP errors.

Tests that $substrCP rejects a negative count (34454) and a negative index (34455).
"""

import pytest

from documentdb_tests.compatibility.tests.core.operator.expressions.utils.expression_test_case import (  # noqa: E501
    ExpressionTestCase,
)
from documentdb_tests.compatibility.tests.core.operator.expressions.utils.utils import (
    assert_expression_result,
    execute_expression_with_insert,
)
from documentdb_tests.framework.error_codes import (
    SUBSTRCP_COUNT_NEGATIVE_ERROR,
    SUBSTRCP_INDEX_NEGATIVE_ERROR,
)
from documentdb_tests.framework.parametrize import pytest_params

# Property [Negative Index And Count]: a negative whole-number double index or count is rejected.
SUBSTRCP_NEGATIVE_INDEX_AND_COUNT_ERRORS_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "negative_whole_double_index_field",
        expression={"$substrCP": ["abc", "$i", 1]},
        doc={"i": -1.0},
        error_code=SUBSTRCP_INDEX_NEGATIVE_ERROR,
        msg="Should reject a negative whole-number double index from a field with error 34455",
    ),
    ExpressionTestCase(
        "negative_whole_double_count_field",
        expression={"$substrCP": ["abc", 0, "$n"]},
        doc={"n": -1.0},
        error_code=SUBSTRCP_COUNT_NEGATIVE_ERROR,
        msg="Should reject a negative whole-number double count from a field with error 34454",
    ),
]

SUBSTRCP_ERRORS_TESTS = SUBSTRCP_NEGATIVE_INDEX_AND_COUNT_ERRORS_TESTS


@pytest.mark.parametrize("test", pytest_params(SUBSTRCP_ERRORS_TESTS))
def test_substrCP_errors(collection, test):
    """Test $substrCP errors for literal and field-path arguments."""
    result = execute_expression_with_insert(collection, test.expression, test.doc)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
