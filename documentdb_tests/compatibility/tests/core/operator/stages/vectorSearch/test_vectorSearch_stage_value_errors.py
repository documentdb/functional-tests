"""Tests for $vectorSearch stage value validation.

The stage value is checked when the pipeline is parsed, so a value that is not a
document is rejected on any collection, before a search index or a search node is needed.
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
from documentdb_tests.framework.test_constants import BSON_TYPE_SAMPLES, BsonType

# Property [Stage Value Type]: a $vectorSearch stage value of any non-document scalar
# type is rejected as a non-object.
STAGE_VALUE_TYPE_TESTS: list[StageTestCase] = [
    StageTestCase(
        f"stage_value_{bson_type.value.replace('_', '')}",
        docs=[{"_id": 1}],
        pipeline=[{"$vectorSearch": sample}],
        error_code=EXPRESSION_NOT_OBJECT_ERROR,
        msg=f"$vectorSearch should reject a {bson_type.value} stage value as a non-object",
    )
    for bson_type, sample in BSON_TYPE_SAMPLES.items()
    if bson_type not in (BsonType.OBJECT, BsonType.ARRAY)
]

# Property [Stage Value Parse Time]: the check runs while the pipeline is parsed, so it
# applies to a collection that does not exist.
STAGE_VALUE_PARSE_TIME_TESTS: list[StageTestCase] = [
    StageTestCase(
        "stage_value_string_missing_collection",
        pipeline=[{"$vectorSearch": "hello"}],
        error_code=EXPRESSION_NOT_OBJECT_ERROR,
        msg="$vectorSearch should reject a string stage value on a collection that is not created",
    ),
]

ALL_TESTS = STAGE_VALUE_TYPE_TESTS + STAGE_VALUE_PARSE_TIME_TESTS


@pytest.mark.aggregate
@pytest.mark.parametrize("test_case", pytest_params(ALL_TESTS))
def test_vectorSearch_stage_value_errors(collection, test_case: StageTestCase):
    """Test $vectorSearch rejects a non-object stage value at parse time."""
    coll = populate_collection(collection, test_case)
    result = execute_command(
        coll, {"aggregate": coll.name, "pipeline": test_case.pipeline, "cursor": {}}
    )
    assertResult(result, error_code=test_case.error_code, msg=test_case.msg)
