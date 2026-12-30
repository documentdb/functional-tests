"""Tests for $regexFindAll with a pattern that starts with a match-limit option."""

from __future__ import annotations

import pytest

from documentdb_tests.compatibility.tests.core.operator.expressions.utils import (
    ExpressionTestCase,
)
from documentdb_tests.compatibility.tests.core.operator.expressions.utils.utils import (
    assert_expression_result,
    execute_expression,
    execute_expression_with_insert,
)
from documentdb_tests.framework.error_codes import REGEX_EXECUTION_ERROR
from documentdb_tests.framework.parametrize import pytest_params

# Property [Match Limit Start Option]: a pattern that starts with a match-limit option fails
# at run time when matching needs more work than the limit allows, and matches normally when
# the limit is large enough.
REGEXFINDALL_MATCH_LIMIT_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "limit_match_exceeded_field",
        doc={"s": "abcdef"},
        expression={"$regexFindAll": {"input": "$s", "regex": "(*LIMIT_MATCH=1)cd"}},
        error_code=REGEX_EXECUTION_ERROR,
        msg="$regexFindAll should fail with error 51156 when the match limit is exceeded",
    ),
    ExpressionTestCase(
        "limit_match_exceeded_literal",
        expression={"$regexFindAll": {"input": "abcdef", "regex": "(*LIMIT_MATCH=1)cd"}},
        error_code=REGEX_EXECUTION_ERROR,
        msg="$regexFindAll should fail with error 51156 for a literal input",
    ),
    ExpressionTestCase(
        "limit_recursion_exceeded_field",
        doc={"s": "abcdef"},
        expression={"$regexFindAll": {"input": "$s", "regex": "(*LIMIT_RECURSION=1)(a|b)+"}},
        error_code=REGEX_EXECUTION_ERROR,
        msg="$regexFindAll should fail with error 51156 when the depth limit is exceeded",
    ),
    ExpressionTestCase(
        "limit_match_not_reached",
        doc={"s": "abcdef"},
        expression={"$regexFindAll": {"input": "$s", "regex": "(*LIMIT_MATCH=1000)cd"}},
        expected=[{"match": "cd", "idx": 2, "captures": []}],
        msg="$regexFindAll should return every match when the match limit is large enough",
    ),
]


@pytest.mark.parametrize("test_case", pytest_params(REGEXFINDALL_MATCH_LIMIT_TESTS))
def test_regexFindAll_match_limit(collection, test_case: ExpressionTestCase):
    """Test $regexFindAll with a match-limit start option in the pattern."""
    if test_case.doc is None:
        result = execute_expression(collection, test_case.expression)
    else:
        result = execute_expression_with_insert(collection, test_case.expression, test_case.doc)
    assert_expression_result(
        result, expected=test_case.expected, error_code=test_case.error_code, msg=test_case.msg
    )
