"""
Tests for $text used where only a $match query is allowed.
"""

from dataclasses import dataclass
from typing import Any, Callable, Optional

import pytest

from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import (
    PROJECT_UNKNOWN_EXPRESSION_ERROR,
)
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_case import BaseTestCase


@dataclass(frozen=True)
class TextExpressionContextErrorsCase(BaseTestCase):
    """Test case: setup documents, setup commands, the command under test, an optional read."""

    docs: Optional[list] = None
    steps: tuple = ()
    command: Optional[Callable[[str], Any]] = None
    check: Optional[Callable[[str], Any]] = None
    raw: bool = False


# Property [Text Outside Match]: $text is rejected as an expression.
TESTS: list[TextExpressionContextErrorsCase] = [
    TextExpressionContextErrorsCase(
        "text_as_project_expression_rejected",
        docs=[{"_id": 1, "t": "apple"}],
        steps=(
            lambda c: {"createIndexes": c, "indexes": [{"key": {"t": "text"}, "name": "t_text"}]},
        ),
        command=lambda c: {
            "aggregate": c,
            "pipeline": [{"$project": {"r": {"$text": {"$search": "apple"}}}}],
            "cursor": {},
        },
        error_code=PROJECT_UNKNOWN_EXPRESSION_ERROR,
        msg="Should reject $text used as an expression in $project",
    ),
]


@pytest.mark.parametrize("test", pytest_params(TESTS))
def test_text_expression_context_errors(collection, test):
    """$text is rejected as an expression."""
    if test.docs:
        collection.insert_many(test.docs)
    for step in test.steps:
        execute_command(collection, step(collection.name))
    result = execute_command(collection, test.command(collection.name))
    if test.check and test.error_code is None:
        result = execute_command(collection, test.check(collection.name))
    assertResult(
        result,
        expected=test.expected,
        error_code=test.error_code,
        msg=test.msg,
        raw_res=test.raw,
        properties=False,
    )
