"""Tests for $graphLookup option validation.

Covers the required options, the type of each string option, maxDepth type
and range, depthField, restrictSearchWithMatch, and unknown option names.
"""

from __future__ import annotations

from typing import Any

import pytest
from bson import Decimal128, Int64

from documentdb_tests.compatibility.tests.core.operator.stages.utils.stage_test_case import (
    StageTestCase,
    populate_collection,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import (
    BAD_VALUE_ERROR,
    FIELD_PATH_EMPTY_ERROR,
    GRAPH_LOOKUP_MAX_DEPTH_NEGATIVE_ERROR,
    GRAPH_LOOKUP_MAX_DEPTH_NOT_INTEGER_ERROR,
    GRAPH_LOOKUP_MAX_DEPTH_NOT_NUMERIC_ERROR,
    GRAPH_LOOKUP_MISSING_REQUIRED_ERROR,
    GRAPH_LOOKUP_OPTION_NOT_STRING_ERROR,
    GRAPH_LOOKUP_RESTRICT_NOT_OBJECT_ERROR,
    GRAPH_LOOKUP_UNKNOWN_OPTION_ERROR,
)
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_constants import (
    BSON_TYPE_SAMPLES,
    DECIMAL128_HALF,
    DOUBLE_ONE_AND_HALF,
    BsonType,
)

# One document whose traversal matches only itself, so the "as" array holds
# exactly one element and its order cannot vary.
_DOC = {"_id": 1, "a": 1, "p": None}
_DOCS = [_DOC]

# A valid spec without "from"; the test adds "from" as the test collection.
_BASE = {
    "startWith": "$a",
    "connectFromField": "p",
    "connectToField": "a",
    "as": "o",
}

_MATCHED = [{"_id": 1, "a": 1, "p": None, "o": [_DOC]}]


def _spec(**changes: Any) -> dict[str, Any]:
    """Return the base spec with the given options set."""
    return {**_BASE, **changes}


def _without(name: str) -> dict[str, Any]:
    """Return the base spec without the named option."""
    return {k: v for k, v in _BASE.items() if k != name}


def _non(*kept: BsonType) -> list[tuple[str, Any]]:
    """Return (type name, sample) for every BSON type not in kept."""
    return [(t.value, BSON_TYPE_SAMPLES[t]) for t in BsonType if t not in kept]


# Property [Required Options]: a spec that lacks startWith, connectFromField,
# connectToField or as, or gives an empty string for as, connectFromField or
# connectToField, is rejected as missing a required option.
GRAPH_LOOKUP_REQUIRED_TESTS: list[StageTestCase] = [
    StageTestCase(
        f"missing_{name}",
        docs=_DOCS,
        pipeline=[{"$graphLookup": _without(name)}],
        error_code=GRAPH_LOOKUP_MISSING_REQUIRED_ERROR,
        msg=f"$graphLookup should reject a spec without {name} as missing a required option",
    )
    for name in ["startWith", "connectFromField", "connectToField", "as"]
] + [
    StageTestCase(
        f"empty_{name}",
        docs=_DOCS,
        pipeline=[{"$graphLookup": _spec(**{name: ""})}],
        error_code=GRAPH_LOOKUP_MISSING_REQUIRED_ERROR,
        msg=f"$graphLookup should reject an empty-string {name} as missing a required option",
    )
    for name in ["as", "connectFromField", "connectToField"]
]

# Property [String Option Types]: as, connectFromField, connectToField and
# depthField accept only a string; every other BSON type is rejected.
GRAPH_LOOKUP_STRING_OPTION_TESTS: list[StageTestCase] = [
    StageTestCase(
        f"{name}_{tid}",
        docs=_DOCS,
        pipeline=[{"$graphLookup": _spec(**{name: val})}],
        error_code=GRAPH_LOOKUP_OPTION_NOT_STRING_ERROR,
        msg=f"$graphLookup should reject a {tid} {name} as not a string",
    )
    for name in ["as", "connectFromField", "connectToField", "depthField"]
    for tid, val in _non(BsonType.STRING)
]

# Property [maxDepth Validation]: maxDepth must be numeric, non-negative and a
# whole number; a whole value of any numeric type is accepted.
GRAPH_LOOKUP_MAX_DEPTH_TESTS: list[StageTestCase] = (
    [
        StageTestCase(
            f"maxDepth_{tid}",
            docs=_DOCS,
            pipeline=[{"$graphLookup": _spec(maxDepth=val)}],
            error_code=GRAPH_LOOKUP_MAX_DEPTH_NOT_NUMERIC_ERROR,
            msg=f"$graphLookup should reject a {tid} maxDepth as not numeric",
        )
        for tid, val in _non(BsonType.DOUBLE, BsonType.INT, BsonType.LONG, BsonType.DECIMAL)
    ]
    + [
        StageTestCase(
            "maxDepth_negative",
            docs=_DOCS,
            pipeline=[{"$graphLookup": _spec(maxDepth=-1)}],
            error_code=GRAPH_LOOKUP_MAX_DEPTH_NEGATIVE_ERROR,
            msg="$graphLookup should reject a negative maxDepth",
        ),
        StageTestCase(
            "maxDepth_fractional_double",
            docs=_DOCS,
            pipeline=[{"$graphLookup": _spec(maxDepth=DOUBLE_ONE_AND_HALF)}],
            error_code=GRAPH_LOOKUP_MAX_DEPTH_NOT_INTEGER_ERROR,
            msg="$graphLookup should reject a fractional double maxDepth as not a whole number",
        ),
        StageTestCase(
            "maxDepth_fractional_decimal",
            docs=_DOCS,
            pipeline=[{"$graphLookup": _spec(maxDepth=DECIMAL128_HALF)}],
            error_code=GRAPH_LOOKUP_MAX_DEPTH_NOT_INTEGER_ERROR,
            msg="$graphLookup should reject a fractional decimal maxDepth as not a whole number",
        ),
    ]
    + [
        StageTestCase(
            f"maxDepth_whole_{tid}_accepted",
            docs=_DOCS,
            pipeline=[{"$graphLookup": _spec(maxDepth=val)}],
            expected=_MATCHED,
            msg=f"$graphLookup should accept a whole {tid} maxDepth and run the traversal",
        )
        for tid, val in [
            ("double", 1.0),
            ("int", 1),
            ("long", Int64(1)),
            ("decimal", Decimal128("1")),
        ]
    ]
)

# Property [depthField]: an empty depthField is rejected as an empty field
# path; a valid depthField adds the traversal depth to each matched document.
GRAPH_LOOKUP_DEPTH_FIELD_TESTS: list[StageTestCase] = [
    StageTestCase(
        "depthField_empty_string",
        docs=_DOCS,
        pipeline=[{"$graphLookup": _spec(depthField="")}],
        error_code=FIELD_PATH_EMPTY_ERROR,
        msg="$graphLookup should reject an empty depthField as an empty field path",
    ),
    StageTestCase(
        "depthField_output_value",
        docs=_DOCS,
        pipeline=[{"$graphLookup": _spec(depthField="d")}],
        expected=[{"_id": 1, "a": 1, "p": None, "o": [{**_DOC, "d": Int64(0)}]}],
        msg="$graphLookup should add depth 0 as a long to the document matched by startWith",
    ),
]

# Property [restrictSearchWithMatch]: restrictSearchWithMatch accepts only a
# document; every other BSON type is rejected, and a filter holding a text
# operator is rejected.
GRAPH_LOOKUP_RESTRICT_TESTS: list[StageTestCase] = [
    StageTestCase(
        f"restrictSearchWithMatch_{tid}",
        docs=_DOCS,
        pipeline=[{"$graphLookup": _spec(restrictSearchWithMatch=val)}],
        error_code=GRAPH_LOOKUP_RESTRICT_NOT_OBJECT_ERROR,
        msg=f"$graphLookup should reject a {tid} restrictSearchWithMatch as not a document",
    )
    for tid, val in _non(BsonType.OBJECT)
] + [
    StageTestCase(
        "restrictSearchWithMatch_object_accepted",
        docs=_DOCS,
        pipeline=[{"$graphLookup": _spec(restrictSearchWithMatch={"a": {"$gte": 1}})}],
        expected=_MATCHED,
        msg="$graphLookup should accept a document restrictSearchWithMatch",
    ),
    StageTestCase(
        "restrictSearchWithMatch_text_operator",
        docs=_DOCS,
        pipeline=[{"$graphLookup": _spec(restrictSearchWithMatch={"$text": {"$search": "z"}})}],
        error_code=BAD_VALUE_ERROR,
        msg="$graphLookup should reject a text operator in restrictSearchWithMatch",
    ),
]

# Property [Unknown Option]: an option name the stage does not define is
# rejected, with a string or a document value.
GRAPH_LOOKUP_UNKNOWN_OPTION_TESTS: list[StageTestCase] = [
    StageTestCase(
        f"unknown_option_{tid}",
        docs=_DOCS,
        pipeline=[{"$graphLookup": _spec(extraOption=val)}],
        error_code=GRAPH_LOOKUP_UNKNOWN_OPTION_ERROR,
        msg=f"$graphLookup should reject an unknown option with a {tid} value",
    )
    for tid, val in [("string", "x"), ("object", {"k": 1})]
]

GRAPH_LOOKUP_OPTION_TESTS = (
    GRAPH_LOOKUP_REQUIRED_TESTS
    + GRAPH_LOOKUP_STRING_OPTION_TESTS
    + GRAPH_LOOKUP_MAX_DEPTH_TESTS
    + GRAPH_LOOKUP_DEPTH_FIELD_TESTS
    + GRAPH_LOOKUP_RESTRICT_TESTS
    + GRAPH_LOOKUP_UNKNOWN_OPTION_TESTS
)


@pytest.mark.aggregate
@pytest.mark.parametrize("test_case", pytest_params(GRAPH_LOOKUP_OPTION_TESTS))
def test_graphLookup_option_errors(collection, test_case: StageTestCase):
    """Test $graphLookup option validation and the accepted option forms."""
    coll = populate_collection(collection, test_case)
    stage = {"from": coll.name, **test_case.pipeline[0]["$graphLookup"]}
    result = execute_command(
        coll,
        {"aggregate": coll.name, "pipeline": [{"$graphLookup": stage}], "cursor": {}},
    )
    assertResult(
        result,
        expected=test_case.expected,
        error_code=test_case.error_code,
        msg=test_case.msg,
    )
