"""Tests for explain of an aggregate whose pipeline is a $collStats stage."""

from __future__ import annotations

import pytest

from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.property_checks import Eq

pytestmark = pytest.mark.aggregate


# Property [$collStats Explain]: explain accepts an aggregate made of a $collStats stage
# and reports the stage with its argument as the first explained stage.
def test_collStats_explain_stage(collection):
    """Test explain of an aggregate with a $collStats stage reports that stage."""
    collection.insert_one({"_id": 1})
    result = execute_command(
        collection,
        {
            "explain": {
                "aggregate": collection.name,
                "pipeline": [{"$collStats": {"count": {}}}],
                "cursor": {},
            },
            "verbosity": "queryPlanner",
        },
    )
    assertResult(
        result,
        expected={"ok": Eq(1.0), "stages.0.$collStats": Eq({"count": {}})},
        raw_res=True,
        msg="explain should report the $collStats stage as the first stage",
    )
