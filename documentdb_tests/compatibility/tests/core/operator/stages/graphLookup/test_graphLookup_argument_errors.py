"""Tests for $graphLookup stage argument validation.

Covers the BSON type of the stage specification, the BSON type of the
``from`` option, and a specification without ``from``.
"""

from __future__ import annotations

import pytest

from documentdb_tests.framework.assertions import assertFailureCode, assertNotError
from documentdb_tests.framework.bson_type_validator import (
    BsonType,
    BsonTypeTestCase,
    generate_bson_acceptance_test_cases,
    generate_bson_rejection_test_cases,
)
from documentdb_tests.framework.error_codes import FAILED_TO_PARSE_ERROR
from documentdb_tests.framework.executor import execute_command

pytestmark = pytest.mark.aggregate

DOCS = [{"_id": 1, "a": 1}]

# A complete specification; ``from`` names a collection the tests do not
# create, so an accepted stage returns an empty ``out`` array.
VALID_SPEC = {
    "from": "graph_source",
    "startWith": "$a",
    "connectFromField": "a",
    "connectToField": "_id",
    "as": "out",
}

# Property [Specification Type]: the stage specification must be an object;
# every other BSON type is rejected with a parse error.
# Property [From Type]: the from option must be a string; every other BSON
# type is rejected with a parse error.
GRAPH_LOOKUP_TYPE_SPECS = [
    BsonTypeTestCase(
        id="spec_type",
        msg="$graphLookup should reject a non-object stage specification with a parse error",
        keyword=None,
        valid_types=[BsonType.OBJECT],
        default_error_code=FAILED_TO_PARSE_ERROR,
        valid_inputs={BsonType.OBJECT: VALID_SPEC},
    ),
    BsonTypeTestCase(
        id="from_type",
        msg="$graphLookup should reject a non-string from option with a parse error",
        keyword="from",
        valid_types=[BsonType.STRING],
        default_error_code=FAILED_TO_PARSE_ERROR,
    ),
]


def _build_stage(spec, sample_value):
    """Return the $graphLookup stage with the specification or one option set to sample_value."""
    if spec.keyword is None:
        return {"$graphLookup": sample_value}
    return {"$graphLookup": {**VALID_SPEC, spec.keyword: sample_value}}


def _run(collection, stage):
    collection.insert_many(DOCS)
    return execute_command(
        collection, {"aggregate": collection.name, "pipeline": [stage], "cursor": {}}
    )


@pytest.mark.parametrize(
    "bson_type,sample_value,spec", generate_bson_rejection_test_cases(GRAPH_LOOKUP_TYPE_SPECS)
)
def test_graphLookup_argument_type_rejected(collection, bson_type, sample_value, spec):
    """Test $graphLookup rejects BSON types its specification and from option do not take."""
    result = _run(collection, _build_stage(spec, sample_value))
    assertFailureCode(result, spec.expected_code(bson_type), msg=spec.msg)


@pytest.mark.parametrize(
    "bson_type,sample_value,spec", generate_bson_acceptance_test_cases(GRAPH_LOOKUP_TYPE_SPECS)
)
def test_graphLookup_argument_type_accepted(collection, bson_type, sample_value, spec):
    """Test $graphLookup accepts an object specification and a string from option."""
    result = _run(collection, _build_stage(spec, sample_value))
    assertNotError(result, msg=f"$graphLookup should accept a {bson_type.value} for {spec.id}")


# Property [Missing From]: a specification without the from option is
# rejected with a parse error.
def test_graphLookup_missing_from_option(collection):
    """Test $graphLookup rejects a specification that has every option except from."""
    spec = {key: value for key, value in VALID_SPEC.items() if key != "from"}
    result = _run(collection, {"$graphLookup": spec})
    assertFailureCode(
        result,
        FAILED_TO_PARSE_ERROR,
        msg="$graphLookup should reject a specification without from with a parse error",
    )
