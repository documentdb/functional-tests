"""
Tests $elemMatch projection with logical operators whose clauses hold no field path.

Covers $and, $or and $nor whose only clause is $comment.
"""

from __future__ import annotations

import pytest

from documentdb_tests.compatibility.tests.core.operator.projection.utils.projection_test_case import (  # noqa: E501
    ProjectionTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

# Property [Logical Conditions Without Field Paths]: a $comment-only clause holds
# no predicate and is true, so $and and $or select the first document element and
# $nor selects none; scalar and array elements are never selected.
ELEMMATCH_LOGICAL_WITHOUT_PATH_TESTS: list[ProjectionTestCase] = [
    ProjectionTestCase(
        "and_clause_without_field_path",
        doc=[{"_id": 1, "vals": [4, {"n": 8}, [6], {}]}],
        projection={"vals": {"$elemMatch": {"$and": [{"$comment": "c"}]}}},
        expected=[{"_id": 1, "vals": [{"n": 8}]}],
        msg="$elemMatch with a $comment-only $and should return the first document element",
    ),
    ProjectionTestCase(
        "or_clause_without_field_path",
        doc=[{"_id": 1, "vals": [4, {"n": 8}, [6], {}]}],
        projection={"vals": {"$elemMatch": {"$or": [{"$comment": "c"}]}}},
        expected=[{"_id": 1, "vals": [{"n": 8}]}],
        msg="$elemMatch with a $comment-only $or should return the first document element",
    ),
    ProjectionTestCase(
        "nor_clause_without_field_path",
        doc=[{"_id": 1, "vals": [4, {"n": 8}, [6], {}]}],
        projection={"vals": {"$elemMatch": {"$nor": [{"$comment": "c"}]}}},
        expected=[{"_id": 1}],
        msg="$elemMatch with a $comment-only $nor should omit the field",
    ),
]


@pytest.mark.parametrize("test", pytest_params(ELEMMATCH_LOGICAL_WITHOUT_PATH_TESTS))
def test_elemMatch_logical_without_field_path(collection, test):
    """Test $elemMatch projection with logical clauses that hold no field path."""
    collection.insert_many(test.doc)
    result = execute_command(collection, {"find": collection.name, "projection": test.projection})
    assertResult(result, expected=test.expected, msg=test.msg)
