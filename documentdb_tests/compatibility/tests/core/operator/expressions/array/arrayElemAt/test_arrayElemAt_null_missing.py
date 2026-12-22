"""
Null and missing field behavior tests for $arrayElemAt expression.

Tests null propagation and missing field handling for array and index arguments.
"""

import pytest

from documentdb_tests.compatibility.tests.core.operator.expressions.utils.expression_test_case import (  # noqa: E501
    ExpressionTestCase,
)
from documentdb_tests.compatibility.tests.core.operator.expressions.utils.utils import (
    assert_expression_result,
    execute_expression,
    execute_expression_with_insert,
)
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_constants import MISSING

# Property [Null Propagation]: $arrayElemAt returns null when the array or index argument is null.
NULL_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        id="null_array",
        doc={"arr": None, "idx": 0},
        expression={"$arrayElemAt": ["$arr", "$idx"]},
        expected=None,
        msg="$arrayElemAt should return null for null array",
    ),
    ExpressionTestCase(
        id="null_array_neg_idx",
        doc={"arr": None, "idx": -1},
        expression={"$arrayElemAt": ["$arr", "$idx"]},
        expected=None,
        msg="$arrayElemAt should return null for null array with negative index",
    ),
    ExpressionTestCase(
        id="null_index",
        doc={"arr": [1, 2], "idx": None},
        expression={"$arrayElemAt": ["$arr", "$idx"]},
        expected=None,
        msg="$arrayElemAt should return null for null index",
    ),
    ExpressionTestCase(
        id="both_null",
        doc={"arr": None, "idx": None},
        expression={"$arrayElemAt": ["$arr", "$idx"]},
        expected=None,
        msg="$arrayElemAt should return null when both null",
    ),
]

# Property [Missing Propagation]: $arrayElemAt returns null when the array or index is missing.
LITERAL_ONLY_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        id="missing_array",
        doc={"arr": MISSING, "idx": 0},
        expression={"$arrayElemAt": ["$arr", "$idx"]},
        expected=None,
        msg="$arrayElemAt should return null for missing array",
    ),
    ExpressionTestCase(
        id="missing_index",
        doc={"arr": [1, 2, 3], "idx": MISSING},
        expression={"$arrayElemAt": ["$arr", "$idx"]},
        expected=None,
        msg="$arrayElemAt should return null for missing index",
    ),
]


@pytest.mark.parametrize("test", pytest_params(NULL_TESTS))
def test_arrayElemAt_null(collection, test):
    """Test $arrayElemAt returns null for null array or index fields."""
    result = execute_expression_with_insert(collection, test.expression, test.doc)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )


@pytest.mark.parametrize("test", pytest_params(LITERAL_ONLY_TESTS))
def test_arrayElemAt_missing(collection, test):
    """Test $arrayElemAt returns null when the array or index resolves to a missing field."""
    expression = {"$arrayElemAt": [test.doc["arr"], test.doc["idx"]]}
    result = execute_expression(collection, expression)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
