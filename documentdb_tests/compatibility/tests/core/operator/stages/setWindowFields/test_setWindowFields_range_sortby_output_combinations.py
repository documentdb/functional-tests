"""
Tests for the sortBy type check of a range window output next to other outputs and partitions.

The check belongs to the range window output and is made for each document the stage
reaches: a wrong-typed document alone in a later partition is checked, and so is one in
a stage where a documents window output is declared before the range output. A second
output that does not check sortBy types (a documents window, $rank) does not make the
stage read further: with $limit 1 the stage stops before the wrong-typed document, which
sorts after the numbers or sits in a later partition, and returns the first document;
without $limit it reaches the document and fails with RANGE_SORTBY_NOT_NUMERIC_ERROR.
"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Any, Optional

import pytest

from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import (
    RANGE_SORTBY_NOT_NUMERIC_ERROR,
    TIME_RANGE_SORTBY_NOT_DATE_ERROR,
)
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_case import BaseTestCase

DATE = datetime(2021, 1, 1, tzinfo=timezone.utc)
DOCUMENTS_SUM = {"$sum": "$value", "window": {"documents": ["unbounded", 0]}}
RANK: dict[str, Any] = {"$rank": {}}
# A number then a string, unpartitioned or in two partitions.
NUMBER_THEN_STRING = [{"_id": 1, "key": 1, "value": 1}, {"_id": 2, "key": "x", "value": 2}]
STRING_IN_LATER_PARTITION = [
    {"_id": 1, "partition": "A", "key": 1, "value": 1},
    {"_id": 2, "partition": "B", "key": "x", "value": 2},
]
FRAMES: dict[str, list[Any]] = {
    "unbounded_to_0": ["unbounded", 0],
    "minus1_to_0": [-1, 0],
    "0_to_0": [0, 0],
}


def _range_sum(bounds: list[Any], unit: Optional[str] = None) -> dict[str, Any]:
    window: dict[str, Any] = {"range": bounds}
    if unit is not None:
        window["unit"] = unit
    return {"$sum": "$value", "window": window}


def _two_and_missing(first: Any, second: Any, partitions: tuple[str, str]) -> list[dict]:
    return [
        {"_id": 1, "partition": partitions[0], "key": first, "value": 1},
        {"_id": 2, "partition": partitions[0], "key": second, "value": 2},
        {"_id": 3, "partition": partitions[1], "value": 4},
    ]


@dataclass(frozen=True)
class OutputCombinationTest(BaseTestCase):
    """Documents, partitionBy, the sortBy path, the outputs in declaration order, a $limit."""

    docs: list = field(default_factory=list)
    partitioned: bool = False
    path: str = "key"
    outputs: dict = field(default_factory=dict)
    limit: Optional[int] = None


OUTPUT_COMBINATION_TESTS: list[OutputCombinationTest] = [
    # Property [Later Partition]: a missing sortBy alone in a later partition is checked.
    OutputCombinationTest(
        "missing_alone_in_later_partition_numeric_unbounded_to_0",
        docs=_two_and_missing(1, 2, ("A", "B")),
        partitioned=True,
        outputs={"range_sum": _range_sum(["unbounded", 0])},
        error_code=RANGE_SORTBY_NOT_NUMERIC_ERROR,
        msg="a missing sortBy alone in a later partition fails a numeric range window",
    ),
    OutputCombinationTest(
        "missing_alone_in_later_partition_time_0_to_0",
        docs=_two_and_missing(DATE, DATE + timedelta(minutes=1), ("A", "B")),
        partitioned=True,
        outputs={"range_sum": _range_sum([0, 0], "minute")},
        error_code=TIME_RANGE_SORTBY_NOT_DATE_ERROR,
        msg="a missing sortBy alone in a later partition fails a time range window",
    ),
    # Property [Documents Output Beside]: the check is made whatever the output order.
    OutputCombinationTest(
        "documents_output_first_missing",
        docs=_two_and_missing(1, 2, ("A", "A")),
        outputs={"documents_sum": DOCUMENTS_SUM, "range_sum": _range_sum(["unbounded", 0])},
        error_code=RANGE_SORTBY_NOT_NUMERIC_ERROR,
        msg="a missing sortBy fails a range output declared after a documents output",
    ),
    OutputCombinationTest(
        "range_output_first_missing",
        docs=_two_and_missing(1, 2, ("A", "A")),
        outputs={"range_sum": _range_sum(["unbounded", 0]), "documents_sum": DOCUMENTS_SUM},
        error_code=RANGE_SORTBY_NOT_NUMERIC_ERROR,
        msg="a missing sortBy fails a range output declared before a documents output",
    ),
    # Property [Limit Before The Bad Document]: a second output does not read further.
    *[
        OutputCombinationTest(
            f"range_before_documents_{frame}_limit_1",
            docs=NUMBER_THEN_STRING,
            outputs={"range_sum": _range_sum(FRAMES[frame]), "documents_sum": DOCUMENTS_SUM},
            limit=1,
            expected=[{"_id": 1, "range_sum": 1, "documents_sum": 1}],
            msg=f"$limit 1 stops before the string next to a documents output, range {frame}",
        )
        for frame in ["unbounded_to_0", "minus1_to_0"]
    ],
    *[
        OutputCombinationTest(
            f"range_with_rank_{frame}_{'limit_1' if limit else 'no_limit'}",
            docs=NUMBER_THEN_STRING,
            outputs={"range_sum": _range_sum(FRAMES[frame]), "rank": RANK},
            limit=limit,
            expected=[{"_id": 1, "range_sum": 1, "rank": 1}] if limit else None,
            error_code=None if limit else RANGE_SORTBY_NOT_NUMERIC_ERROR,
            msg=f"a range output next to $rank over range {frame}, limit {limit}",
        )
        for frame in ["unbounded_to_0", "minus1_to_0"]
        for limit in [1, None]
    ],
    *[
        OutputCombinationTest(
            f"string_in_later_partition_{frame}_{'limit_1' if limit else 'no_limit'}",
            docs=STRING_IN_LATER_PARTITION,
            partitioned=True,
            outputs={"range_sum": _range_sum(FRAMES[frame]), "documents_sum": DOCUMENTS_SUM},
            limit=limit,
            expected=(
                [{"_id": 1, "partition": "A", "range_sum": 1, "documents_sum": 1}]
                if limit
                else None
            ),
            error_code=None if limit else RANGE_SORTBY_NOT_NUMERIC_ERROR,
            msg=f"a string alone in a later partition, range {frame}, limit {limit}",
        )
        for frame in FRAMES
        for limit in [1, None]
    ],
    OutputCombinationTest(
        "dotted_path_array_second_minus1_to_0_limit_1",
        docs=[{"_id": 1, "a": {"b": 0}, "value": 1}, {"_id": 2, "a": [{"b": 1}], "value": 2}],
        path="a.b",
        outputs={"range_sum": _range_sum([-1, 0]), "documents_sum": DOCUMENTS_SUM},
        limit=1,
        expected=[{"_id": 1, "range_sum": 1, "documents_sum": 1}],
        msg="$limit 1 stops before a dotted path through an array, next to a documents output",
    ),
]


@pytest.mark.parametrize("test", pytest_params(OUTPUT_COMBINATION_TESTS))
def test_range_sortby_output_combinations(collection, test):
    """Test the sortBy type check of a range output next to other outputs and partitions."""
    collection.insert_many(test.docs)
    stage = {"sortBy": {test.path: 1}, "output": test.outputs}
    if test.partitioned:
        stage = {"partitionBy": "$partition", **stage}
    pipeline = [{"$setWindowFields": stage}]
    if test.limit is not None:
        pipeline.append({"$limit": test.limit})
    pipeline.append({"$project": {"partition": 1, **{name: 1 for name in test.outputs}}})
    result = execute_command(
        collection, {"aggregate": collection.name, "pipeline": pipeline, "cursor": {}}
    )
    assertResult(result, expected=test.expected, error_code=test.error_code, msg=test.msg)
