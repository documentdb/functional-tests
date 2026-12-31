"""Tests for the size limit on the array that $graphLookup writes to its output field."""

from dataclasses import dataclass
from typing import Any, Optional

import pytest

from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import GRAPH_LOOKUP_OUTPUT_SIZE_LIMIT_ERROR
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.lazy_payload import lazy, materialize
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_case import BaseTestCase

MIB = 1024 * 1024


@dataclass(frozen=True)
class OutputSizeLimitCase(BaseTestCase):
    """Test case: documents to insert and a stage that gathers them into one array."""

    docs: Optional[Any] = None


def _start_and_seven_large_matches():
    payload = "x" * (15 * MIB - 200)
    return [{"_id": 0, "start": 1}] + [
        {"_id": i, "key": 1, "payload": payload} for i in range(1, 8)
    ]


# Property [Output Size Limit]: the matched documents gathered into one output array must fit in
# the 100 MiB document limit.
TESTS: list[OutputSizeLimitCase] = [
    OutputSizeLimitCase(
        "output_array_over_size_limit_rejected",
        docs=lazy(_start_and_seven_large_matches),
        error_code=GRAPH_LOOKUP_OUTPUT_SIZE_LIMIT_ERROR,
        msg="Should reject a $graphLookup whose output array holds more than 100 MiB",
    ),
]


@pytest.mark.parametrize("test", pytest_params(TESTS))
def test_graphLookup_output_size_limit(collection, test):
    """Test $graphLookup rejects an output array larger than the size limit."""
    collection.insert_many(materialize(test.docs))
    result = execute_command(
        collection,
        {
            "aggregate": collection.name,
            "pipeline": [
                {"$match": {"_id": 0}},
                {
                    "$graphLookup": {
                        "from": collection.name,
                        "startWith": "$start",
                        "connectFromField": "unused",
                        "connectToField": "key",
                        "as": "found",
                    }
                },
            ],
            "cursor": {},
        },
    )
    assertResult(result, expected=test.expected, error_code=test.error_code, msg=test.msg)
