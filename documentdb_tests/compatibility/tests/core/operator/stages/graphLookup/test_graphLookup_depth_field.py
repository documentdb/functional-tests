"""Tests for the $graphLookup depthField option.

Covers the depth recorded on each reached document (chain, depth limit, cycle,
start values, restricted search, shared nodes) and the field path forms
(dotted path creating or merging a subdocument, overwriting an existing field).
"""

from __future__ import annotations

from typing import Any

import pytest
from bson import Int64

from documentdb_tests.compatibility.tests.core.operator.stages.utils.stage_test_case import (
    StageTestCase,
    populate_collection,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_constants import INT64_ZERO

# A chain 1 -> 2 -> 3. Only the first document has a start value; the other outer
# documents start no traversal and get an empty "o" array.
_N1: dict[str, Any] = {"_id": 1, "k": 1, "up": 2, "s": 1}
_N2: dict[str, Any] = {"_id": 2, "k": 2, "up": 3}
_N3: dict[str, Any] = {"_id": 3, "k": 3}
_CHAIN = [_N1, _N2, _N3]


def _spec(**changes: Any) -> list[dict[str, Any]]:
    """Return a one-stage pipeline; the test adds "from" as the test collection."""
    base = {"startWith": "$s", "connectFromField": "up", "connectToField": "k", "as": "o"}
    return [{"$graphLookup": {**base, **changes}}]


def _result(first: list[dict[str, Any]], *rest: dict[str, Any]) -> list[dict[str, Any]]:
    """Return the outer documents: the first one holds the traversal, the rest hold none."""
    return [{**_N1, "o": first}] + [{**d, "o": []} for d in rest]


# Property [depthField Values]: depthField holds the recursion depth of each reached
# document as a long, starting at zero for the documents the start value matches.
GRAPH_LOOKUP_DEPTH_VALUE_TESTS: list[StageTestCase] = [
    StageTestCase(
        "depth_counts_hops_along_chain",
        docs=_CHAIN,
        pipeline=_spec(depthField="d"),
        expected=_result(
            [
                {**_N1, "d": INT64_ZERO},
                {**_N2, "d": Int64(1)},
                {**_N3, "d": Int64(2)},
            ],
            _N2,
            _N3,
        ),
        msg="$graphLookup should record the number of hops from the start value as a long",
    ),
    StageTestCase(
        "depth_with_max_depth_stops_at_limit",
        docs=_CHAIN,
        pipeline=_spec(depthField="d", maxDepth=1),
        expected=_result([{**_N1, "d": INT64_ZERO}, {**_N2, "d": Int64(1)}], _N2, _N3),
        msg="$graphLookup should stop recording depths after maxDepth hops",
    ),
    StageTestCase(
        "depth_on_cycle_records_first_visit",
        docs=[_N1, {"_id": 2, "k": 2, "up": 1}],
        pipeline=_spec(depthField="d"),
        expected=[
            {
                **_N1,
                "o": [
                    {**_N1, "d": INT64_ZERO},
                    {"_id": 2, "k": 2, "up": 1, "d": Int64(1)},
                ],
            },
            {"_id": 2, "k": 2, "up": 1, "o": []},
        ],
        msg="$graphLookup should visit each document of a cycle once, with its first depth",
    ),
    StageTestCase(
        "depth_of_start_value_reached_later_is_zero",
        docs=[{"_id": 1, "k": 1, "up": 2, "s": [1, 3]}, _N2, _N3],
        pipeline=_spec(depthField="d"),
        expected=[
            {
                "_id": 1,
                "k": 1,
                "up": 2,
                "s": [1, 3],
                "o": [
                    {"_id": 1, "k": 1, "up": 2, "s": [1, 3], "d": INT64_ZERO},
                    {**_N2, "d": Int64(1)},
                    {**_N3, "d": INT64_ZERO},
                ],
            },
            {**_N2, "o": []},
            {**_N3, "o": []},
        ],
        msg="$graphLookup should give depth 0 to a document the start value matches directly",
    ),
    StageTestCase(
        "depth_with_restrict_excluding_middle_node",
        docs=_CHAIN,
        pipeline=_spec(depthField="d", restrictSearchWithMatch={"k": {"$ne": 2}}),
        expected=_result([{**_N1, "d": INT64_ZERO}], _N2, _N3),
        msg="$graphLookup should not reach, or give a depth to, documents the filter excludes",
    ),
    StageTestCase(
        "depth_on_diamond_reaches_shared_node_once",
        docs=[
            {"_id": 1, "k": 1, "up": [2, 3], "s": 1},
            {"_id": 2, "k": 2, "up": 4},
            {"_id": 3, "k": 3, "up": 4},
            {"_id": 4, "k": 4},
        ],
        pipeline=_spec(depthField="d"),
        expected=[
            {
                "_id": 1,
                "k": 1,
                "up": [2, 3],
                "s": 1,
                "o": [
                    {"_id": 1, "k": 1, "up": [2, 3], "s": 1, "d": INT64_ZERO},
                    {"_id": 2, "k": 2, "up": 4, "d": Int64(1)},
                    {"_id": 3, "k": 3, "up": 4, "d": Int64(1)},
                    {"_id": 4, "k": 4, "d": Int64(2)},
                ],
            },
            {"_id": 2, "k": 2, "up": 4, "o": []},
            {"_id": 3, "k": 3, "up": 4, "o": []},
            {"_id": 4, "k": 4, "o": []},
        ],
        msg="$graphLookup should return a document reached by two paths once, at its first depth",
    ),
]

# Property [depthField Path]: depthField is a field path; a dotted path creates or
# merges subdocuments, and an existing field of that name is overwritten.
GRAPH_LOOKUP_DEPTH_PATH_TESTS: list[StageTestCase] = [
    StageTestCase(
        "depth_dotted_path_creates_subdocument",
        docs=_CHAIN,
        pipeline=_spec(depthField="m.lvl"),
        expected=_result(
            [
                {**_N1, "m": {"lvl": INT64_ZERO}},
                {**_N2, "m": {"lvl": Int64(1)}},
                {**_N3, "m": {"lvl": Int64(2)}},
            ],
            _N2,
            _N3,
        ),
        msg="$graphLookup should create the subdocument a dotted depthField names",
    ),
    StageTestCase(
        "depth_dotted_path_merges_into_subdocument",
        docs=[_N1, {"_id": 2, "k": 2, "meta": {"a": 1}}],
        pipeline=_spec(depthField="meta.lvl"),
        expected=[
            {
                **_N1,
                "o": [
                    {**_N1, "meta": {"lvl": INT64_ZERO}},
                    {"_id": 2, "k": 2, "meta": {"a": 1, "lvl": Int64(1)}},
                ],
            },
            {"_id": 2, "k": 2, "meta": {"a": 1}, "o": []},
        ],
        msg="$graphLookup should add the depth next to the fields of an existing subdocument",
    ),
    StageTestCase(
        "depth_overwrites_existing_field",
        docs=[_N1, {"_id": 2, "k": 2, "lvl": "x"}],
        pipeline=_spec(depthField="lvl"),
        expected=[
            {
                **_N1,
                "o": [
                    {**_N1, "lvl": INT64_ZERO},
                    {"_id": 2, "k": 2, "lvl": Int64(1)},
                ],
            },
            {"_id": 2, "k": 2, "lvl": "x", "o": []},
        ],
        msg="$graphLookup should overwrite an existing field of the reached copy only",
    ),
]

GRAPH_LOOKUP_DEPTH_FIELD_TESTS = GRAPH_LOOKUP_DEPTH_VALUE_TESTS + GRAPH_LOOKUP_DEPTH_PATH_TESTS


@pytest.mark.aggregate
@pytest.mark.parametrize("test_case", pytest_params(GRAPH_LOOKUP_DEPTH_FIELD_TESTS))
def test_graphLookup_depth_field(collection, test_case: StageTestCase):
    """Test the depth $graphLookup records with depthField."""
    coll = populate_collection(collection, test_case)
    stage = {"from": coll.name, **test_case.pipeline[0]["$graphLookup"]}
    result = execute_command(
        coll,
        {"aggregate": coll.name, "pipeline": [{"$graphLookup": stage}], "cursor": {}},
    )
    assertResult(
        result,
        expected=test_case.expected,
        msg=test_case.msg,
        ignore_doc_order=True,
        ignore_order_in=["o"],
    )
