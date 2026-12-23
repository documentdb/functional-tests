"""
Tests for the documents a $setWindowFields range window delivers before a sortBy type
error, with each window operator kind.

The sortBy type check does not depend on the operator, so an accumulator ($sum) and an
array-output operator ($minN) deliver the same documents before the error. Each case reads
the cursor with batchSize 1 (utils/cursor_batches.py). A null sortBy sorts before the
numbers, so nothing is delivered; a string sorts after them, so the two numeric documents
are delivered with frames that leave the string out.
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

NULL_FIRST = [
    {"_id": 1, "key": None, "value": 0},
    {"_id": 2, "key": 1, "value": 1},
    {"_id": 3, "key": 2, "value": 2},
]
STRING_AFTER = [
    {"_id": 1, "key": 1, "value": 1},
    {"_id": 2, "key": 2, "value": 2},
    {"_id": 3, "key": "x", "value": 0},
]
OPERATORS: dict[str, dict[str, Any]] = {
    "sum": {"$sum": "$value"},
    "minN": {"$minN": {"input": "$value", "n": 2}},
}
# Per frame: the $sum and the $minN of the two numeric documents of STRING_AFTER.
STRING_AFTER_RESULTS: dict[str, tuple[list[Any], dict[str, tuple[Any, Any]]]] = {
    "0_to_0": ([0, 0], {"sum": (1, 2), "minN": ([1], [2])}),
    "unbounded_to_0": (["unbounded", 0], {"sum": (1, 3), "minN": ([1], [1, 2])}),
    "minus1_to_1": ([-1, 1], {"sum": (3, 3), "minN": ([1, 2], [1, 2])}),
    "0_to_unbounded": ([0, "unbounded"], {"sum": (3, 2), "minN": ([1, 2], [2])}),
    "whole": (["unbounded", "unbounded"], {"sum": (3, 3), "minN": ([1, 2], [1, 2])}),
    "1_to_2": ([1, 2], {"sum": (2, 0), "minN": ([2], [])}),
}


@dataclass(frozen=True)
class OperatorKindTest(BaseTestCase):
    """Documents, a window operator and a range window, read at batchSize 1."""

    docs: list = field(default_factory=list)
    operator: dict = field(default_factory=dict)
    bounds: list = field(default_factory=list)


OPERATOR_KIND_TESTS: list[OperatorKindTest] = [
    # Property [Null Sorts First]: the first document fails, so no document is delivered.
    *[
        OperatorKindTest(
            f"{name}_null_first_{frame}",
            docs=NULL_FIRST,
            operator=OPERATORS[name],
            bounds=bounds,
            expected={"rows": [], "error_code": RANGE_SORTBY_NOT_NUMERIC_ERROR},
            msg=f"{name} over a null sortBy that sorts first delivers nothing",
        )
        for frame, (bounds, _) in STRING_AFTER_RESULTS.items()
        for name in OPERATORS
    ],
    # Property [String Sorts Last]: the numeric documents are delivered, then the string fails.
    *[
        OperatorKindTest(
            f"{name}_string_after_{frame}",
            docs=STRING_AFTER,
            operator=OPERATORS[name],
            bounds=bounds,
            expected={
                "rows": [
                    {"_id": 1, "result": results[name][0]},
                    {"_id": 2, "result": results[name][1]},
                ],
                "error_code": RANGE_SORTBY_NOT_NUMERIC_ERROR,
            },
            msg=f"{name} delivers the numeric documents with frames that leave the string out",
        )
        for frame, (bounds, results) in STRING_AFTER_RESULTS.items()
        for name in OPERATORS
    ],
]


@pytest.mark.parametrize("test", pytest_params(OPERATOR_KIND_TESTS))
def test_range_sortby_rows_before_error_per_operator(collection, test):
    """Test each window operator kind delivers the same documents before the sortBy error."""
    collection.insert_many(test.docs)
    output = {"result": {**test.operator, "window": {"range": test.bounds}}}
    pipeline = [
        {"$setWindowFields": {"sortBy": {"key": 1}, "output": output}},
        {"$project": {"result": 1}},
    ]
    reply = execute_command(
        collection,
        {"aggregate": collection.name, "pipeline": pipeline, "cursor": {"batchSize": 1}},
    )
    assertSuccess(read_batches(collection, reply, 1), test.expected, raw_res=True, msg=test.msg)
