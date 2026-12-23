"""
Tests for the documents a $setWindowFields range window delivers before a sortBy path
through an array.

A dotted sortBy path through an array gives an array value, which a range window rejects
when processing reaches that document. Each case reads the cursor with batchSize 1 and
getMore until the error (utils/cursor_batches.py), and checks the delivered documents and
the error code together. The delivered "members" list holds the _ids of the document's
frame and "sum" counts them.
"""

from dataclasses import dataclass, field
from typing import Any

import pytest

from documentdb_tests.compatibility.tests.core.operator.stages.setWindowFields.utils.cursor_batches import (  # noqa: E501
    read_batches,
)
from documentdb_tests.framework.assertions import assertSuccess
from documentdb_tests.framework.error_codes import RANGE_SORTBY_NOT_NUMERIC_ERROR
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_case import BaseTestCase

FRAMES: dict[str, list[Any]] = {
    "unbounded_to_0": ["unbounded", 0],
    "0_to_0": [0, 0],
    "minus1_to_1": [-1, 1],
}


@dataclass(frozen=True)
class StreamedPathTest(BaseTestCase):
    """Documents and the range bounds."""

    docs: list = field(default_factory=list)
    bounds: list = field(default_factory=list)


STREAMED_PATH_TESTS: list[StreamedPathTest] = [
    # Property [Dotted Path]: a path through an array gives an array, which fails after document 1.
    *[
        StreamedPathTest(
            f"dotted_path_through_array_{frame}",
            docs=[
                {"_id": 1, "partition": "A", "a": {"b": 1}, "value": 1},
                {"_id": 2, "partition": "A", "a": [{"b": 2}], "value": 1},
                {"_id": 3, "partition": "A", "a": {"b": 3}, "value": 1},
                {"_id": 4, "partition": "A", "a": {"b": 4}, "value": 1},
            ],
            bounds=bounds,
            expected={
                "rows": [{"_id": 1, "sum": 1, "members": [1]}],
                "error_code": RANGE_SORTBY_NOT_NUMERIC_ERROR,
            },
            msg="the first document's frame holds only itself, then the array value fails",
        )
        for frame, bounds in FRAMES.items()
    ],
]


@pytest.mark.parametrize("test", pytest_params(STREAMED_PATH_TESTS))
def test_range_sortby_rows_before_error(collection, test):
    """Test a range window delivers the documents before a dotted path through an array."""
    collection.insert_many(test.docs)
    window = {"range": test.bounds}
    stage = {
        "partitionBy": "$partition",
        "sortBy": {"a.b": 1},
        "output": {
            "sum": {"$sum": "$value", "window": window},
            "members": {"$push": "$_id", "window": window},
        },
    }
    pipeline = [{"$setWindowFields": stage}, {"$project": {"sum": 1, "members": 1}}]
    reply = execute_command(
        collection,
        {"aggregate": collection.name, "pipeline": pipeline, "cursor": {"batchSize": 1}},
    )
    assertSuccess(read_batches(collection, reply, 1), test.expected, raw_res=True, msg=test.msg)
