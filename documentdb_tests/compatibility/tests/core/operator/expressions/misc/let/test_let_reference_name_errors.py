"""
Tests for variable references with invalid characters in their names.
"""

from dataclasses import dataclass
from typing import Any, Callable, Optional

import pytest

from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import (
    FAILED_TO_PARSE_ERROR,
)
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_case import BaseTestCase


@dataclass(frozen=True)
class LetReferenceNameErrorsCase(BaseTestCase):
    """Test case: setup documents, setup commands, the command under test, an optional read."""

    docs: Optional[list] = None
    steps: tuple = ()
    command: Optional[Callable[[str], Any]] = None
    check: Optional[Callable[[str], Any]] = None
    raw: bool = False
    post: Optional[Callable[[Any], Any]] = None
    props: bool = False


# Property [Reference Name Errors]: A $let in expression rejects a reference whose name holds a
# character that a variable name cannot hold.
TESTS: list[LetReferenceNameErrorsCase] = [
    LetReferenceNameErrorsCase(
        "reference_starting_with_digit_rejected",
        docs=[{"_id": 1, "a": 3, "b": 4, "n": 5, "text": "x"}],
        command=lambda c: {
            "aggregate": c,
            "pipeline": [{"$project": {"r": {"$let": {"vars": {"a": 1}, "in": "$$9lives"}}}}],
            "cursor": {},
        },
        error_code=FAILED_TO_PARSE_ERROR,
        msg="Should reject a variable reference whose name starts with a digit",
    ),
    LetReferenceNameErrorsCase(
        "reference_starting_with_hyphen_rejected",
        docs=[{"_id": 1, "a": 3, "b": 4, "n": 5, "text": "x"}],
        command=lambda c: {
            "aggregate": c,
            "pipeline": [{"$project": {"r": {"$let": {"vars": {"a": 1}, "in": "$$-x"}}}}],
            "cursor": {},
        },
        error_code=FAILED_TO_PARSE_ERROR,
        msg="Should reject a variable reference whose name starts with a hyphen",
    ),
    LetReferenceNameErrorsCase(
        "reference_starting_with_dollar_rejected",
        docs=[{"_id": 1, "a": 3, "b": 4, "n": 5, "text": "x"}],
        command=lambda c: {
            "aggregate": c,
            "pipeline": [{"$project": {"r": {"$let": {"vars": {"a": 1}, "in": "$$$x"}}}}],
            "cursor": {},
        },
        error_code=FAILED_TO_PARSE_ERROR,
        msg="Should reject a variable reference whose name starts with a dollar",
    ),
    LetReferenceNameErrorsCase(
        "reference_starting_with_dot_rejected",
        docs=[{"_id": 1, "a": 3, "b": 4, "n": 5, "text": "x"}],
        command=lambda c: {
            "aggregate": c,
            "pipeline": [{"$project": {"r": {"$let": {"vars": {"a": 1}, "in": "$$.x"}}}}],
            "cursor": {},
        },
        error_code=FAILED_TO_PARSE_ERROR,
        msg="Should reject a variable reference whose name starts with a dot",
    ),
    LetReferenceNameErrorsCase(
        "reference_with_comma_inside_name_rejected",
        docs=[{"_id": 1, "a": 3, "b": 4, "n": 5, "text": "x"}],
        command=lambda c: {
            "aggregate": c,
            "pipeline": [{"$project": {"r": {"$let": {"vars": {"a": 1}, "in": "$$ab,cd"}}}}],
            "cursor": {},
        },
        error_code=FAILED_TO_PARSE_ERROR,
        msg=("Should reject a variable reference whose name holds a comma after a " "letter"),
    ),
    LetReferenceNameErrorsCase(
        "reference_with_hyphen_inside_name_rejected",
        docs=[{"_id": 1, "a": 3, "b": 4, "n": 5, "text": "x"}],
        command=lambda c: {
            "aggregate": c,
            "pipeline": [{"$project": {"r": {"$let": {"vars": {"a": 1}, "in": "$$ab-cd"}}}}],
            "cursor": {},
        },
        error_code=FAILED_TO_PARSE_ERROR,
        msg=("Should reject a variable reference whose name holds a hyphen after a " "letter"),
    ),
    LetReferenceNameErrorsCase(
        "reference_with_dollar_inside_name_rejected",
        docs=[{"_id": 1, "a": 3, "b": 4, "n": 5, "text": "x"}],
        command=lambda c: {
            "aggregate": c,
            "pipeline": [{"$project": {"r": {"$let": {"vars": {"a": 1}, "in": "$$ab$cd"}}}}],
            "cursor": {},
        },
        error_code=FAILED_TO_PARSE_ERROR,
        msg=("Should reject a variable reference whose name holds a dollar after a " "letter"),
    ),
    LetReferenceNameErrorsCase(
        "reference_with_bang_inside_name_rejected",
        docs=[{"_id": 1, "a": 3, "b": 4, "n": 5, "text": "x"}],
        command=lambda c: {
            "aggregate": c,
            "pipeline": [{"$project": {"r": {"$let": {"vars": {"a": 1}, "in": "$$ab!cd"}}}}],
            "cursor": {},
        },
        error_code=FAILED_TO_PARSE_ERROR,
        msg=("Should reject a variable reference whose name holds a bang after a " "letter"),
    ),
]


@pytest.mark.parametrize("test", pytest_params(TESTS))
def test_let_reference_name_errors(collection, test):
    """
    A $let in expression rejects a reference whose name holds a character that a variable name
    cannot hold.
    """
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
        properties=test.props,
        transform=test.post,
    )
