"""Tests for explain of an aggregate whose pipeline is a $indexStats stage."""

from __future__ import annotations

import pytest

from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.property_checks import Eq

pytestmark = pytest.mark.aggregate


# Property [$indexStats Explain]: explain accepts an aggregate made of a $indexStats stage
# and reports the stage with its argument as the first explained stage.
def test_indexStats_explain_stage(collection):
    """Test explain of an aggregate with a $indexStats stage reports that stage."""
    collection.insert_one({"_id": 1})
    result = execute_command(
        collection,
        {
            "explain": {
                "aggregate": collection.name,
                "pipeline": [{"$indexStats": {}}],
                "cursor": {},
            },
            "verbosity": "queryPlanner",
        },
    )
    assertResult(
        result,
        expected={"ok": Eq(1.0), "stages.0.$indexStats": Eq({})},
        raw_res=True,
        msg="explain should report the $indexStats stage as the first stage",
    )
