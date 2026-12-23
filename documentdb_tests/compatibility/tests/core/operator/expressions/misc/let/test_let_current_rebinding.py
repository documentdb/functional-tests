"""
Tests for $let vars that rebind CURRENT.

Bare field paths in 'in' read from the new CURRENT, while $$ROOT still reads
the input document.
"""

import pytest

from documentdb_tests.compatibility.tests.core.operator.expressions.utils.expression_test_case import (  # noqa: E501
    ExpressionTestCase,
)
from documentdb_tests.compatibility.tests.core.operator.expressions.utils.utils import (  # noqa: E501
    assert_expression_result,
    execute_expression_with_insert,
)
from documentdb_tests.framework.parametrize import pytest_params

DOC = {"factor": 2, "size": 40, "plain_num": 7, "inner": {"size": 4}}
IN_EXPR = {"$multiply": ["$size", "$$ROOT.factor"]}

# Property [Current Rebinding]: bare field paths follow the rebound CURRENT.
CURRENT_REBINDING_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "current_to_subdocument",
        doc=DOC,
        expression={"$let": {"vars": {"CURRENT": "$$ROOT.inner"}, "in": IN_EXPR}},
        expected=8,
        msg="Bare field paths should read the subdocument CURRENT is bound to",
    ),
    ExpressionTestCase(
        "current_to_literal_object",
        doc=DOC,
        expression={"$let": {"vars": {"CURRENT": {"$literal": {"size": 10}}}, "in": IN_EXPR}},
        expected=20,
        msg="Bare field paths should read the literal object CURRENT is bound to",
    ),
    ExpressionTestCase(
        "current_to_scalar",
        doc=DOC,
        expression={"$let": {"vars": {"CURRENT": "$plain_num"}, "in": IN_EXPR}},
        expected=None,
        msg="Bare field paths should be missing when CURRENT is bound to a number,"
        " so the product is null",
    ),
]


@pytest.mark.parametrize("test", pytest_params(CURRENT_REBINDING_TESTS))
def test_let_current_rebinding(collection, test):
    """Test $let vars that rebind CURRENT."""
    result = execute_expression_with_insert(collection, test.expression, test.doc)
    assert_expression_result(result, expected=test.expected, msg=test.msg)
