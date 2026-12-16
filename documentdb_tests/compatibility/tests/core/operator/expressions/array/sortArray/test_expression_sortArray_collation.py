"""
Tests for $sortArray under a command collation.

With numericOrdering, numeric strings sort by their numeric value, both as
whole values and as a sortBy field.
"""

import pytest

from documentdb_tests.compatibility.tests.core.operator.expressions.utils.expression_test_case import (  # noqa: E501
    ExpressionTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

NUMERIC_ORDERING = {"locale": "en", "numericOrdering": True}
DOC = {"_id": 1, "strs": ["10", "2"], "docs": [{"k": "10"}, {"k": "2"}]}

# Property [Sort Collation]: the command collation decides how strings compare.
COLLATION_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "numeric_ordering_strings",
        expression={"$sortArray": {"input": "$strs", "sortBy": 1}},
        expected=["2", "10"],
        msg="$sortArray should order numeric strings by value under numericOrdering",
    ),
    ExpressionTestCase(
        "numeric_ordering_whole_documents",
        expression={"$sortArray": {"input": "$docs", "sortBy": 1}},
        expected=[{"k": "2"}, {"k": "10"}],
        msg="$sortArray should order documents holding numeric strings by value"
        " under numericOrdering",
    ),
    ExpressionTestCase(
        "numeric_ordering_by_field",
        expression={"$sortArray": {"input": "$docs", "sortBy": {"k": 1}}},
        expected=[{"k": "2"}, {"k": "10"}],
        msg="$sortArray should order by a numeric string field by value under numericOrdering",
    ),
]


@pytest.mark.parametrize("test", pytest_params(COLLATION_TESTS))
def test_sortArray_collation(collection, test):
    """Test $sortArray with a numericOrdering collation."""
    collection.insert_one(DOC)
    result = execute_command(
        collection,
        {
            "aggregate": collection.name,
            "pipeline": [{"$project": {"_id": 0, "result": test.expression}}],
            "collation": NUMERIC_ORDERING,
            "cursor": {},
        },
    )
    assertResult(result, expected=[{"result": test.expected}], msg=test.msg)
