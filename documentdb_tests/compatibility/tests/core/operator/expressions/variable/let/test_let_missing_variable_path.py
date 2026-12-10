"""
$let variable path results.

Tests that a path below a variable bound to a missing value, $$REMOVE, a scalar, MinKey or
MaxKey omits the field, for variables bound to literals and to document fields.
"""

import pytest
from bson import MaxKey, MinKey

from documentdb_tests.compatibility.tests.core.operator.expressions.utils.expression_test_case import (  # noqa: E501
    ExpressionTestCase,
)
from documentdb_tests.compatibility.tests.core.operator.expressions.utils.utils import (
    execute_expression_with_insert,
)
from documentdb_tests.framework.assertions import assertSuccess
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_constants import MISSING

# Property [Variable Path]: a path below a variable bound to a missing value, $$REMOVE, a
# scalar, MinKey or MaxKey omits the field.
LET_VARIABLE_PATH_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "missing_field_variable_path",
        expression={"$let": {"vars": {"x": MISSING}, "in": "$$x.a"}},
        msg="Should omit the field for a path below a variable bound to a missing field",
    ),
    ExpressionTestCase(
        "remove_variable_path",
        expression={"$let": {"vars": {"x": "$$REMOVE"}, "in": "$$x.a"}},
        msg="Should omit the field for a path below a variable bound to $$REMOVE",
    ),
    ExpressionTestCase(
        "missing_field_variable_deep_path",
        expression={"$let": {"vars": {"x": MISSING}, "in": "$$x.a.b"}},
        msg="Should omit the field for a two-level path below a variable bound to a missing field",
    ),
    ExpressionTestCase(
        "missing_nested_field_variable_path",
        expression={"$let": {"vars": {"x": "$v.w"}, "in": "$$x.a"}},
        doc={"v": {}},
        msg="Should omit the field for a path below a variable bound to a missing nested field",
    ),
    ExpressionTestCase(
        "minkey_variable_path_literal",
        expression={"$let": {"vars": {"x": MinKey()}, "in": "$$x.a"}},
        msg="Should omit the field for a path below a variable bound to a MinKey literal",
    ),
    ExpressionTestCase(
        "minkey_variable_path_field",
        expression={"$let": {"vars": {"x": "$v"}, "in": "$$x.a"}},
        doc={"v": MinKey()},
        msg="Should omit the field for a path below a variable bound to a MinKey field",
    ),
    ExpressionTestCase(
        "maxkey_variable_path_literal",
        expression={"$let": {"vars": {"x": MaxKey()}, "in": "$$x.a"}},
        msg="Should omit the field for a path below a variable bound to a MaxKey literal",
    ),
    ExpressionTestCase(
        "maxkey_variable_path_field",
        expression={"$let": {"vars": {"x": "$v"}, "in": "$$x.a"}},
        doc={"v": MaxKey()},
        msg="Should omit the field for a path below a variable bound to a MaxKey field",
    ),
    ExpressionTestCase(
        "int_variable_path_literal",
        expression={"$let": {"vars": {"x": 1}, "in": "$$x.a"}},
        msg="Should omit the field for a path below a variable bound to an int literal",
    ),
    ExpressionTestCase(
        "int_variable_path_field",
        expression={"$let": {"vars": {"x": "$v"}, "in": "$$x.a"}},
        doc={"v": 1},
        msg="Should omit the field for a path below a variable bound to an int field",
    ),
]


@pytest.mark.parametrize("test", pytest_params(LET_VARIABLE_PATH_TESTS))
def test_let_missing_variable_path(collection, test):
    """Test that $let omits the field for a path below a variable with no such path."""
    result = execute_expression_with_insert(collection, test.expression, test.doc)
    assertSuccess(result, [{}], msg=test.msg)
