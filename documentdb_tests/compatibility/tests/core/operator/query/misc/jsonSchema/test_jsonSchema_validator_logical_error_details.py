"""Tests for the error details of $jsonSchema logical and dependency keywords.

Covers allOf, anyOf, oneOf, not and dependencies in a collection validator:
the details a rejected insert reports, and inserts these keywords accept.
"""

import pytest

from documentdb_tests.compatibility.tests.core.operator.query.misc.jsonSchema.utils.reply import (
    ACCEPTED,
    rejected,
)
from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.target_collection import CustomCollection

# Property [Logical And Dependency Error Details]: a rejected insert reports which
# subschemas or dependencies failed (with their indexes or missing fields), or which
# oneOf subschemas matched; an insert the keyword accepts succeeds.
LOGICAL_DETAILS_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        "all_of_two_subschemas_fail",
        target_collection=CustomCollection(
            options={
                "validator": {
                    "$jsonSchema": {
                        "allOf": [{"required": ["a"]}, {"required": ["b"]}, {"required": ["c"]}]
                    }
                }
            }
        ),
        command=lambda ctx: {
            "insert": ctx.collection,
            "documents": [{"_id": 1, "a": 1}],
        },
        expected=rejected(
            [
                {
                    "operatorName": "allOf",
                    "schemasNotSatisfied": [
                        {
                            "index": 1,
                            "details": [
                                {
                                    "operatorName": "required",
                                    "specifiedAs": {"required": ["b"]},
                                    "missingProperties": ["b"],
                                }
                            ],
                        },
                        {
                            "index": 2,
                            "details": [
                                {
                                    "operatorName": "required",
                                    "specifiedAs": {"required": ["c"]},
                                    "missingProperties": ["c"],
                                }
                            ],
                        },
                    ],
                }
            ]
        ),
        msg="Should reject a document failing two allOf subschemas and report each index",
    ),
    CommandTestCase(
        "one_of_no_subschema_matches",
        target_collection=CustomCollection(
            options={
                "validator": {"$jsonSchema": {"oneOf": [{"required": ["a"]}, {"required": ["b"]}]}}
            }
        ),
        command=lambda ctx: {
            "insert": ctx.collection,
            "documents": [{"_id": 1, "c": 1}],
        },
        expected=rejected(
            [
                {
                    "operatorName": "oneOf",
                    "schemasNotSatisfied": [
                        {
                            "index": 0,
                            "details": [
                                {
                                    "operatorName": "required",
                                    "specifiedAs": {"required": ["a"]},
                                    "missingProperties": ["a"],
                                }
                            ],
                        },
                        {
                            "index": 1,
                            "details": [
                                {
                                    "operatorName": "required",
                                    "specifiedAs": {"required": ["b"]},
                                    "missingProperties": ["b"],
                                }
                            ],
                        },
                    ],
                }
            ]
        ),
        msg="Should reject a document matching no oneOf subschema and report each failure",
    ),
    CommandTestCase(
        "one_of_several_subschemas_match",
        target_collection=CustomCollection(
            options={
                "validator": {
                    "$jsonSchema": {
                        "oneOf": [{"required": ["a"]}, {"required": ["b"]}, {"required": ["c"]}]
                    }
                }
            }
        ),
        command=lambda ctx: {
            "insert": ctx.collection,
            "documents": [{"_id": 1, "a": 1, "b": 1}],
        },
        expected=rejected(
            [
                {
                    "operatorName": "oneOf",
                    "reason": "more than one subschema matched",
                    "matchingSchemaIndexes": [0, 1],
                }
            ]
        ),
        msg="Should reject a document matching two oneOf subschemas and report their indexes",
    ),
    CommandTestCase(
        "one_of_exactly_one_match_accepted",
        target_collection=CustomCollection(
            options={
                "validator": {
                    "$jsonSchema": {
                        "properties": {"a": {"oneOf": [{"minimum": 0}, {"maximum": 3}]}}
                    }
                }
            }
        ),
        command=lambda ctx: {
            "insert": ctx.collection,
            "documents": [{"_id": 1, "a": 5}],
        },
        expected=ACCEPTED,
        msg="Should accept a value that matches exactly one oneOf subschema",
    ),
    CommandTestCase(
        "any_of_second_subschema_matches_accepted",
        target_collection=CustomCollection(
            options={
                "validator": {
                    "$jsonSchema": {
                        "properties": {"a": {"anyOf": [{"minimum": 10}, {"maximum": 3}]}}
                    }
                }
            }
        ),
        command=lambda ctx: {
            "insert": ctx.collection,
            "documents": [{"_id": 1, "a": 2}],
        },
        expected=ACCEPTED,
        msg="Should accept a value that fails the first anyOf subschema and matches the second",
    ),
    CommandTestCase(
        "any_of_no_subschema_matches",
        target_collection=CustomCollection(
            options={
                "validator": {"$jsonSchema": {"anyOf": [{"required": ["a"]}, {"required": ["b"]}]}}
            }
        ),
        command=lambda ctx: {
            "insert": ctx.collection,
            "documents": [{"_id": 1, "c": 1}],
        },
        expected=rejected(
            [
                {
                    "operatorName": "anyOf",
                    "schemasNotSatisfied": [
                        {
                            "index": 0,
                            "details": [
                                {
                                    "operatorName": "required",
                                    "specifiedAs": {"required": ["a"]},
                                    "missingProperties": ["a"],
                                }
                            ],
                        },
                        {
                            "index": 1,
                            "details": [
                                {
                                    "operatorName": "required",
                                    "specifiedAs": {"required": ["b"]},
                                    "missingProperties": ["b"],
                                }
                            ],
                        },
                    ],
                }
            ]
        ),
        msg="Should reject a document matching no anyOf subschema and report each failure",
    ),
    CommandTestCase(
        "not_child_matches",
        target_collection=CustomCollection(
            options={"validator": {"$jsonSchema": {"not": {"required": ["a"]}}}}
        ),
        command=lambda ctx: {
            "insert": ctx.collection,
            "documents": [{"_id": 1, "a": 1}],
        },
        expected=rejected([{"operatorName": "not", "reason": "child expression matched"}]),
        msg="Should reject a document that matches the not subschema",
    ),
    CommandTestCase(
        "dependencies_schema_fails",
        target_collection=CustomCollection(
            options={"validator": {"$jsonSchema": {"dependencies": {"a": {"required": ["b"]}}}}}
        ),
        command=lambda ctx: {
            "insert": ctx.collection,
            "documents": [{"_id": 1, "a": 1}],
        },
        expected=rejected(
            [
                {
                    "operatorName": "dependencies",
                    "failingDependencies": [
                        {
                            "conditionalProperty": "a",
                            "details": [
                                {
                                    "operatorName": "required",
                                    "specifiedAs": {"required": ["b"]},
                                    "missingProperties": ["b"],
                                }
                            ],
                        }
                    ],
                }
            ]
        ),
        msg="Should reject a document whose dependency subschema fails and report its details",
    ),
    CommandTestCase(
        "dependencies_property_missing",
        target_collection=CustomCollection(
            options={"validator": {"$jsonSchema": {"dependencies": {"a": ["b", "c"]}}}}
        ),
        command=lambda ctx: {
            "insert": ctx.collection,
            "documents": [{"_id": 1, "a": 1}],
        },
        expected=rejected(
            [
                {
                    "operatorName": "dependencies",
                    "failingDependencies": [
                        {"conditionalProperty": "a", "missingProperties": ["b", "c"]}
                    ],
                }
            ]
        ),
        msg="Should reject a document lacking the fields its present field depends on",
    ),
]


@pytest.mark.parametrize("test", pytest_params(LOGICAL_DETAILS_TESTS))
def test_jsonSchema_validator_logical_error_details(database_client, collection, test):
    """Test the validation error details for $jsonSchema logical and dependency keywords."""
    collection = test.prepare(database_client, collection)
    ctx = CommandContext.from_collection(collection)
    result = execute_command(collection, test.build_command(ctx))
    assertResult(
        result,
        expected=test.build_expected(ctx),
        msg=test.msg,
        raw_res=True,
        properties=False,
    )
