"""Tests for $search stage value validation on a collection without a search index.

The stage value is validated when the pipeline is parsed, so a non-object value is
rejected on any collection, before a search index or search backend is needed.
"""

from __future__ import annotations

import pytest

from documentdb_tests.compatibility.tests.core.operator.stages.utils.stage_test_case import (
    StageTestCase,
    populate_collection,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import EXPRESSION_NOT_OBJECT_ERROR
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

# Property [Stage Value Parse Check]: a scalar $search stage value is rejected as a
# non-object on a plain collection that has no search index.
SEARCH_STAGE_VALUE_WITHOUT_INDEX_TESTS: list[StageTestCase] = [
    StageTestCase(
        "stage_value_string_without_search_index",
        docs=[{"_id": 1}],
        pipeline=[{"$search": "quick"}],
        error_code=EXPRESSION_NOT_OBJECT_ERROR,
        msg="$search should reject a string stage value as a non-object without a search index",
    ),
]


@pytest.mark.aggregate
@pytest.mark.parametrize("test_case", pytest_params(SEARCH_STAGE_VALUE_WITHOUT_INDEX_TESTS))
def test_search_stage_value_without_index(collection, test_case: StageTestCase):
    """Test $search rejects a non-object stage value on a collection with no search index."""
    coll = populate_collection(collection, test_case)
    result = execute_command(
        coll, {"aggregate": coll.name, "pipeline": test_case.pipeline, "cursor": {}}
    )
    assertResult(result, error_code=test_case.error_code, msg=test_case.msg)
