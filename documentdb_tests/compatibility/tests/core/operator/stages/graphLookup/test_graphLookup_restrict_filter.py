"""Tests for query operators that $graphLookup restrictSearchWithMatch rejects."""

from __future__ import annotations

from typing import Any

import pytest

from documentdb_tests.compatibility.tests.core.operator.stages.utils.stage_test_case import (
    StageTestCase,
    populate_collection,
)
from documentdb_tests.framework.assertions import assertFailureCode
from documentdb_tests.framework.error_codes import (
    BAD_VALUE_ERROR,
    NEAR_NOT_ALLOWED_ERROR,
    QUERY_METADATA_NOT_AVAILABLE_ERROR,
)
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

# Stands for the test collection's own name in "from".
SELF = object()

DOCS = [{"_id": 1, "n": "A", "m": "B", "t": "w"}, {"_id": 2, "n": "B"}]


def _graph_lookup(restrict: dict[str, Any]) -> list[dict[str, Any]]:
    return [
        {
            "$graphLookup": {
                "from": SELF,
                "startWith": "$m",
                "connectFromField": "m",
                "connectToField": "n",
                "as": "tree",
                "restrictSearchWithMatch": restrict,
            }
        }
    ]


def _resolve(pipeline: list[dict[str, Any]], name: str) -> list[dict[str, Any]]:
    out = []
    for stage in pipeline:
        spec = dict(stage["$graphLookup"])
        if spec["from"] is SELF:
            spec["from"] = name
        out.append({"$graphLookup": spec})
    return out


# Property [Restricted Filter Operators]: restrictSearchWithMatch rejects $text, a distance
# sort, and $meta used as a field operator while it is parsed; an $expr that reads text
# score metadata fails when the search runs, because no text score exists.
RESTRICT_FILTER_TESTS: list[StageTestCase] = [
    StageTestCase(
        "restrict_text_rejected",
        docs=DOCS,
        pipeline=_graph_lookup({"$text": {"$search": "w"}}),
        error_code=BAD_VALUE_ERROR,
        msg="$text in restrictSearchWithMatch should be rejected with error 2",
    ),
    StageTestCase(
        "restrict_nearSphere_rejected",
        docs=DOCS,
        pipeline=_graph_lookup(
            {"loc": {"$nearSphere": {"$geometry": {"type": "Point", "coordinates": [0, 0]}}}}
        ),
        error_code=NEAR_NOT_ALLOWED_ERROR,
        msg="$nearSphere in restrictSearchWithMatch should be rejected with error 5626500",
    ),
    StageTestCase(
        "restrict_meta_as_field_operator_rejected",
        docs=DOCS,
        pipeline=_graph_lookup({"s": {"$meta": "textScore"}}),
        error_code=BAD_VALUE_ERROR,
        msg="$meta as a field operator in restrictSearchWithMatch should be rejected with error 2",
    ),
    StageTestCase(
        "restrict_expr_text_score_rejected",
        docs=DOCS,
        pipeline=_graph_lookup({"$expr": {"$gt": [{"$meta": "textScore"}, 0]}}),
        error_code=QUERY_METADATA_NOT_AVAILABLE_ERROR,
        msg="$expr reading textScore in restrictSearchWithMatch should fail with error 40218",
    ),
]


@pytest.mark.parametrize("test_case", pytest_params(RESTRICT_FILTER_TESTS))
def test_graphLookup_restrict_filter(collection, test_case: StageTestCase):
    """Test $graphLookup rejects restrictSearchWithMatch operators it cannot run."""
    coll = populate_collection(collection, test_case)
    coll.create_index([("t", "text")])
    result = execute_command(
        coll,
        {
            "aggregate": coll.name,
            "pipeline": _resolve(test_case.pipeline, coll.name),
            "cursor": {},
        },
    )
    assertFailureCode(result, test_case.error_code, msg=test_case.msg)  # type: ignore[arg-type]
