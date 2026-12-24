"""Tests for text index weights given as Int64 values."""

import pytest
from bson import Int64

from documentdb_tests.framework.assertions import assertFailureCode, assertResult
from documentdb_tests.framework.error_codes import CANNOT_CREATE_INDEX_ERROR
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.property_checks import Eq

pytestmark = pytest.mark.index

TEXT_KEY = {"title": "text", "body": "text"}


# Property [Int64 Weights]: an Int64 weight inside the allowed range is
# accepted and listed as its numeric value.
def test_text_weights_int64_listed(collection):
    """Test an Int64 text weight is accepted and listed as its value."""
    execute_command(
        collection,
        {
            "createIndexes": collection.name,
            "indexes": [
                {
                    "key": TEXT_KEY,
                    "name": "title_body_text",
                    "weights": {"title": Int64(5), "body": 1},
                }
            ],
        },
    )
    result = execute_command(collection, {"listIndexes": collection.name})
    assertResult(
        result,
        expected={
            "cursor.firstBatch.1.name": Eq("title_body_text"),
            "cursor.firstBatch.1.weights": Eq({"body": 1, "title": 5}),
        },
        raw_res=True,
        msg="listIndexes should list the Int64 weight as the int value 5",
    )


# Property [Int64 Weights]: an Int64 weight at the exclusive upper bound is
# rejected like the same int or double weight.
def test_text_weights_int64_upper_bound_rejected(collection):
    """Test an Int64 text weight of 100000 is rejected."""
    result = execute_command(
        collection,
        {
            "createIndexes": collection.name,
            "indexes": [
                {"key": TEXT_KEY, "name": "title_body_text", "weights": {"title": Int64(100000)}}
            ],
        },
    )
    assertFailureCode(
        result,
        CANNOT_CREATE_INDEX_ERROR,
        msg="Should reject an Int64 weight of 100000 with error 67",
    )
