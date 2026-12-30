"""Tests for the $setWindowFields stage argument type."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import pytest

from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.bson_helpers import BSON_UNDEFINED, build_raw_bson_undefined_doc
from documentdb_tests.framework.error_codes import FAILED_TO_PARSE_ERROR
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_case import BaseTestCase
from documentdb_tests.framework.test_constants import BSON_TYPE_SAMPLES, BsonType


@dataclass(frozen=True)
class SpecTypeTest(BaseTestCase):
    """Test case holding the pipeline whose $setWindowFields argument has the type under test."""

    pipeline: Any = None


# Property [Spec Must Be Object]: the stage argument must be a document; every other BSON type
# is rejected with a parse error.
SPEC_TYPE_TESTS: list[SpecTypeTest] = [
    SpecTypeTest(
        f"reject_{bson_type.value}_for_stage_spec",
        pipeline=[{"$setWindowFields": [sample] if bson_type == BsonType.ARRAY else sample}],
        error_code=FAILED_TO_PARSE_ERROR,
        msg=f"$setWindowFields should reject a {bson_type.value} argument",
    )
    for bson_type, sample in BSON_TYPE_SAMPLES.items()
    if bson_type != BsonType.OBJECT
] + [
    SpecTypeTest(
        "reject_undefined_for_stage_spec",
        pipeline=[build_raw_bson_undefined_doc([("$setWindowFields", BSON_UNDEFINED)])],
        error_code=FAILED_TO_PARSE_ERROR,
        msg="$setWindowFields should reject an undefined argument",
    ),
    SpecTypeTest(
        "accept_object_for_stage_spec",
        pipeline=[{"$setWindowFields": {"output": {"s": {"$sum": "$x"}}}}],
        expected=[{"_id": 1, "x": 1, "s": 1}],
        msg="$setWindowFields should accept a document argument",
    ),
]


@pytest.mark.parametrize("test", pytest_params(SPEC_TYPE_TESTS))
def test_setWindowFields_spec_type(collection, test: SpecTypeTest):
    """Test the type of the $setWindowFields stage argument."""
    collection.insert_one({"_id": 1, "x": 1})
    result = execute_command(
        collection, {"aggregate": collection.name, "pipeline": test.pipeline, "cursor": {}}
    )
    assertResult(result, expected=test.expected, error_code=test.error_code, msg=test.msg)
