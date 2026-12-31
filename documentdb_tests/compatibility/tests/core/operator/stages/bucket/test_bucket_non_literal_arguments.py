"""
Tests for $bucket default and boundaries that are not literals.
"""

from dataclasses import dataclass
from typing import Any, Callable, Optional

import pytest

from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import (
    BUCKET_BOUNDARIES_NOT_CONSTANT_ERROR,
    BUCKET_DEFAULT_NOT_CONSTANT_ERROR,
)
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_case import BaseTestCase


@dataclass(frozen=True)
class BucketNonLiteralArgumentsCase(BaseTestCase):
    """Test case: setup documents, setup commands, the command under test, an optional read."""

    docs: Optional[list] = None
    steps: tuple = ()
    command: Optional[Callable[[str], Any]] = None
    check: Optional[Callable[[str], Any]] = None
    raw: bool = False
    post: Optional[Callable[[Any], Any]] = None
    props: bool = False


# Property [Non Literal Arguments]: $bucket default and boundaries must be constants.
TESTS: list[BucketNonLiteralArgumentsCase] = [
    BucketNonLiteralArgumentsCase(
        "default_field_path_rejected",
        docs=[{"_id": 1, "a": 5, "b": 7}],
        command=lambda c: {
            "aggregate": c,
            "pipeline": [{"$bucket": {"groupBy": "$a", "boundaries": [0, 100], "default": "$b"}}],
            "cursor": {},
        },
        error_code=BUCKET_DEFAULT_NOT_CONSTANT_ERROR,
        msg="Should reject a field path as the default bucket",
    ),
    BucketNonLiteralArgumentsCase(
        "default_expression_with_field_rejected",
        docs=[{"_id": 1, "a": 5, "b": 7}],
        command=lambda c: {
            "aggregate": c,
            "pipeline": [
                {
                    "$bucket": {
                        "groupBy": "$a",
                        "boundaries": [0, 100],
                        "default": {"$add": ["$b", 1]},
                    }
                }
            ],
            "cursor": {},
        },
        error_code=BUCKET_DEFAULT_NOT_CONSTANT_ERROR,
        msg="Should reject a default expression that reads a field",
    ),
    BucketNonLiteralArgumentsCase(
        "default_foldable_expression_accepted",
        docs=[{"_id": 1, "a": 500}],
        command=lambda c: {
            "aggregate": c,
            "pipeline": [
                {
                    "$bucket": {
                        "groupBy": "$a",
                        "boundaries": [0, 100],
                        "default": {"$add": [500, 500]},
                    }
                }
            ],
            "cursor": {},
        },
        expected=[{"_id": 1000, "count": 1}],
        msg="Should accept a default expression that folds to a constant",
    ),
    BucketNonLiteralArgumentsCase(
        "boundaries_field_path_element_rejected",
        docs=[{"_id": 1, "a": 5, "b": 7}],
        command=lambda c: {
            "aggregate": c,
            "pipeline": [
                {"$bucket": {"groupBy": "$a", "boundaries": [0, "$b", 100], "default": "other"}}
            ],
            "cursor": {},
        },
        error_code=BUCKET_BOUNDARIES_NOT_CONSTANT_ERROR,
        msg="Should reject a field path among the boundaries",
    ),
    BucketNonLiteralArgumentsCase(
        "boundaries_expression_with_field_rejected",
        docs=[{"_id": 1, "a": 5, "b": 7}],
        command=lambda c: {
            "aggregate": c,
            "pipeline": [
                {
                    "$bucket": {
                        "groupBy": "$a",
                        "boundaries": [0, {"$add": ["$b", 1]}, 100],
                        "default": "other",
                    }
                }
            ],
            "cursor": {},
        },
        error_code=BUCKET_BOUNDARIES_NOT_CONSTANT_ERROR,
        msg="Should reject a boundary expression that reads a field",
    ),
    BucketNonLiteralArgumentsCase(
        "boundaries_foldable_expression_accepted",
        docs=[{"_id": 1, "a": 5, "b": 7}],
        command=lambda c: {
            "aggregate": c,
            "pipeline": [
                {
                    "$bucket": {
                        "groupBy": "$a",
                        "boundaries": [0, {"$add": [5, 5]}, 100],
                        "default": "other",
                    }
                }
            ],
            "cursor": {},
        },
        expected=[{"_id": 0, "count": 1}],
        msg="Should accept a boundary expression that folds to a constant",
    ),
]


@pytest.mark.parametrize("test", pytest_params(TESTS))
def test_bucket_non_literal_arguments(collection, test):
    """$bucket default and boundaries must be constants."""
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
