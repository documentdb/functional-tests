"""
Tests for the frames of a $setWindowFields range window next to a wrong-typed sortBy value.

A document whose sortBy value is not of the window's type is in no frame, so a frame
output's argument is never evaluated for it while the stage computes the documents
before it, and a frame ending at "unbounded" stops at the last value of the window's
type. This holds next to a second output of any kind (a range output over the whole
partition, $rank, $denseRank, $documentNumber), declared before or after the frame
output. Each case reads only the first document with $limit 1, so the stage does not
reach the wrong-typed document; without $limit it does, and the stage fails with
RANGE_SORTBY_NOT_NUMERIC_ERROR.

Unless stated, the documents are the numbers 1 and 2 (values 4 and 2) and a string
sortBy (value 0), and the frame output's argument divides one by the value, so it would
fail for the string document: for the first document's frame it is 1 / 4 = 0.25.
"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Any, Optional

import pytest

from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import RANGE_SORTBY_NOT_NUMERIC_ERROR
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_case import BaseTestCase

DOCS = [
    {"_id": 1, "key": 1, "value": 4},
    {"_id": 2, "key": 2, "value": 2},
    {"_id": 3, "key": "x", "value": 0},
]
DIVIDE = {"$divide": [1, "$value"]}
WHOLE = {"range": ["unbounded", "unbounded"]}
# Per frame output: the operator over DIVIDE and its value over the first document alone.
OPERATORS: dict[str, tuple[dict[str, Any], Any]] = {
    "sum": ({"$sum": DIVIDE}, 0.25),
    "avg": ({"$avg": DIVIDE}, 0.25),
    "min": ({"$min": DIVIDE}, 0.25),
    "minN": ({"$minN": {"input": DIVIDE, "n": 2}}, [0.25]),
    "maxN": ({"$maxN": {"input": DIVIDE, "n": 2}}, [0.25]),
    "top": ({"$top": {"sortBy": {"value": 1}, "output": DIVIDE}}, 0.25),
    "push": ({"$push": DIVIDE}, [0.25]),
}
FRAMES: dict[str, list[Any]] = {
    "unbounded_to_0": ["unbounded", 0],
    "0_to_0": [0, 0],
    "minus1_to_0": [-1, 0],
}
# Per second output: its spec and its value for the first document.
SECOND_OUTPUTS: dict[str, tuple[dict[str, Any], int]] = {
    "sum_whole": ({"$sum": "$value", "window": WHOLE}, 6),
    "rank": ({"$rank": {}}, 1),
    "denseRank": ({"$denseRank": {}}, 1),
    "documentNumber": ({"$documentNumber": {}}, 1),
}


def _window(spec: dict[str, Any], bounds: list[Any]) -> dict[str, Any]:
    return {**spec, "window": {"range": bounds}}


@dataclass(frozen=True)
class FrameMembershipTest(BaseTestCase):
    """Documents, the sortBy path, the outputs in declaration order and a $limit."""

    docs: list = field(default_factory=lambda: DOCS)
    path: str = "key"
    outputs: dict = field(default_factory=dict)
    limit: Optional[int] = 1


FRAME_MEMBERSHIP_TESTS: list[FrameMembershipTest] = [
    # Property [Not Evaluated For The Bad Document]: the first document's frame is itself.
    FrameMembershipTest(
        f"{op}_{frame}_with_{second}",
        outputs={
            "result": _window(spec, bounds),
            "other": other_spec,
        },
        expected=[{"_id": 1, "result": value, "other": other_value}],
        msg=f"{op} over range {bounds} next to {second} does not evaluate the string document",
    )
    for op, (spec, value) in OPERATORS.items()
    for frame, bounds in FRAMES.items()
    for second, (other_spec, other_value) in SECOND_OUTPUTS.items()
]

CONTROL_TESTS: list[FrameMembershipTest] = [
    # Property [Frame Ends At The Numbers]: [0, "unbounded"] holds both numbers only.
    *[
        FrameMembershipTest(
            f"sum_0_to_unbounded_with_{second}",
            outputs={
                "result": _window({"$sum": DIVIDE}, [0, "unbounded"]),
                "other": SECOND_OUTPUTS[second][0],
            },
            expected=[{"_id": 1, "result": 0.75, "other": SECOND_OUTPUTS[second][1]}],
            msg=f"a frame ending at unbounded stops before the string (next to {second})",
        )
        for second in ["sum_whole", "rank"]
    ],
    # Property [Declared After The Second Output]: the declaration order does not matter.
    FrameMembershipTest(
        "sum_unbounded_to_0_declared_after_sum_whole",
        outputs={
            "other": SECOND_OUTPUTS["sum_whole"][0],
            "result": _window({"$sum": DIVIDE}, ["unbounded", 0]),
        },
        expected=[{"_id": 1, "other": 6, "result": 0.25}],
        msg="a frame output declared after a whole-partition range output",
    ),
    FrameMembershipTest(
        "push_minus1_to_0_declared_after_rank",
        outputs={
            "other": SECOND_OUTPUTS["rank"][0],
            "result": _window({"$push": DIVIDE}, [-1, 0]),
        },
        expected=[{"_id": 1, "other": 1, "result": [0.25]}],
        msg="a frame output declared after $rank",
    ),
    # Property [Plain Argument]: with an argument that cannot fail, the check is the only error.
    *[
        FrameMembershipTest(
            f"plain_sum_{frame}_with_{second}_{'limit_1' if limit else 'no_limit'}",
            outputs={
                "result": _window({"$sum": "$value"}, FRAMES[frame]),
                "other": SECOND_OUTPUTS[second][0],
            },
            limit=limit,
            expected=(
                [{"_id": 1, "result": 4, "other": SECOND_OUTPUTS[second][1]}] if limit else None
            ),
            error_code=None if limit else RANGE_SORTBY_NOT_NUMERIC_ERROR,
            msg=f"$sum over range {FRAMES[frame]} next to {second}, limit {limit}",
        )
        for frame, second in [("unbounded_to_0", "sum_whole"), ("0_to_0", "rank")]
        for limit in [1, None]
    ],
    # Property [Time Frame Past An Array]: a dotted path through an array gives an array
    # value, which is in no time frame: the first date's frame [5 s, 25 s] holds only the
    # date 20 seconds later.
    FrameMembershipTest(
        "time_dotted_path_5_to_25_seconds",
        docs=[
            {"_id": 1, "a": {"b": datetime(2024, 1, 1, tzinfo=timezone.utc)}, "value": 1},
            {
                "_id": 2,
                "a": [{"b": datetime(2024, 1, 1, tzinfo=timezone.utc) + timedelta(seconds=10)}],
                "value": 2,
            },
            {
                "_id": 3,
                "a": {"b": datetime(2024, 1, 1, tzinfo=timezone.utc) + timedelta(seconds=20)},
                "value": 4,
            },
        ],
        path="a.b",
        outputs={"result": {"$sum": "$value", "window": {"range": [5, 25], "unit": "second"}}},
        expected=[{"_id": 1, "result": 4}],
        msg="an array-valued sortBy is in no time frame",
    ),
]


@pytest.mark.parametrize("test", pytest_params(FRAME_MEMBERSHIP_TESTS + CONTROL_TESTS))
def test_range_sortby_frame_membership(collection, test):
    """Test the frames next to a wrong-typed sortBy value hold only values of the window's type."""
    collection.insert_many(test.docs)
    pipeline = [{"$setWindowFields": {"sortBy": {test.path: 1}, "output": test.outputs}}]
    if test.limit is not None:
        pipeline.append({"$limit": test.limit})
    pipeline.append({"$project": {name: 1 for name in test.outputs}})
    result = execute_command(
        collection, {"aggregate": collection.name, "pipeline": pipeline, "cursor": {}}
    )
    assertResult(result, expected=test.expected, error_code=test.error_code, msg=test.msg)
