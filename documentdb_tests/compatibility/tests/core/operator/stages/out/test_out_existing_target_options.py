"""Tests for $out stage - options and indexes of an existing target.

Covers validationLevel and validator options and text indexes of a target
collection that exists before $out replaces its documents.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, cast

import pytest

from documentdb_tests.framework.assertions import assertSuccess
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_case import BaseTestCase

QTY_INT_VALIDATOR = {
    "$jsonSchema": {
        "bsonType": "object",
        "required": ["qty"],
        "properties": {"qty": {"bsonType": "int"}},
    }
}

# Name suffix of the target collection each case creates before its $out.
TARGET_SUFFIX = "target"

# Source documents whose qty is a string, so they fail QTY_INT_VALIDATOR.
STRING_QTY_DOCS = [
    {"_id": 1, "qty": "many"},
    {"_id": 2, "qty": "few"},
    {"_id": 3, "qty": "some"},
]


@dataclass(frozen=True)
class ExistingTargetTestCase(BaseTestCase):
    """An $out into a target created with ``target_options`` beforehand.

    ``pipeline`` is the case's pipeline; its last stage is the $out, whose target
    name the test replaces with the collection it created.
    """

    target_options: dict[str, Any] = field(default_factory=dict)
    pipeline: list[dict[str, Any]] = field(default_factory=lambda: [{"$out": TARGET_SUFFIX}])
    extra_command_fields: dict[str, Any] = field(default_factory=dict)


def _create_target(collection, options: dict[str, Any]) -> str:
    target = f"{collection.name}_{TARGET_SUFFIX}"
    collection.database.command({"create": target, **options})
    collection.database[target].insert_one({"_id": 100, "qty": 5})
    return target


# Property [Existing Target Options]: $out replaces the documents of an
# existing target and keeps its validationLevel and validator options; the
# cases check the target's options only.
OUT_EXISTING_TARGET_OPTIONS_TESTS: list[ExistingTargetTestCase] = [
    ExistingTargetTestCase(
        "target_validation_level_moderate_kept",
        target_options={"validationLevel": "moderate"},
        expected={"validationLevel": "moderate"},
        msg="$out should keep the target's validationLevel moderate option",
    ),
    ExistingTargetTestCase(
        "target_validator_and_level_off_kept",
        target_options={"validator": QTY_INT_VALIDATOR, "validationLevel": "off"},
        expected={"validator": QTY_INT_VALIDATOR, "validationLevel": "off"},
        msg="$out should keep the target's validator and validationLevel off options",
    ),
    ExistingTargetTestCase(
        "target_validator_kept_after_validation_failure",
        target_options={
            "validator": QTY_INT_VALIDATOR,
            "validationLevel": "strict",
            "validationAction": "error",
        },
        expected={
            "validator": QTY_INT_VALIDATOR,
            "validationLevel": "strict",
            "validationAction": "error",
        },
        msg=(
            "The target's validator options should be unchanged after an $out "
            "of documents that fail it"
        ),
    ),
    ExistingTargetTestCase(
        "target_validator_kept_with_bypass_document_validation",
        target_options={
            "validator": QTY_INT_VALIDATOR,
            "validationLevel": "strict",
            "validationAction": "error",
        },
        extra_command_fields={"bypassDocumentValidation": True},
        expected={
            "validator": QTY_INT_VALIDATOR,
            "validationLevel": "strict",
            "validationAction": "error",
        },
        msg=(
            "The target's validator options should be unchanged after an $out "
            "with bypassDocumentValidation"
        ),
    ),
]


@pytest.mark.aggregate
@pytest.mark.parametrize("test_case", pytest_params(OUT_EXISTING_TARGET_OPTIONS_TESTS))
def test_out_existing_target_options(collection, test_case: ExistingTargetTestCase):
    """Test $out keeps the options of an existing target collection."""
    collection.insert_many(STRING_QTY_DOCS)
    target = _create_target(collection, test_case.target_options)
    execute_command(
        collection,
        {
            "aggregate": collection.name,
            "pipeline": test_case.pipeline[:-1] + [{"$out": target}],
            "cursor": {},
            **test_case.extra_command_fields,
        },
    )
    result = execute_command(collection, {"listCollections": 1, "filter": {"name": target}})
    raw_doc = cast(dict, result)["cursor"]["firstBatch"][0]
    expected_info = {
        "name": target,
        "type": "collection",
        "options": test_case.expected,
        "info": raw_doc["info"],
    }
    if "idIndex" in raw_doc:
        expected_info["idIndex"] = raw_doc["idIndex"]
    assertSuccess(result, [expected_info], msg=test_case.msg)


# Property [Existing Target Documents]: $out into a target whose validator
# the documents fail writes them when the target's validationLevel is off.
@pytest.mark.aggregate
def test_out_target_level_off_writes_failing_documents(collection):
    """Test $out writes documents that fail the validator of a level-off target."""
    collection.insert_many(STRING_QTY_DOCS)
    target = _create_target(collection, {"validator": QTY_INT_VALIDATOR, "validationLevel": "off"})
    execute_command(
        collection,
        {"aggregate": collection.name, "pipeline": [{"$out": target}], "cursor": {}},
    )
    result = execute_command(collection, {"find": target, "sort": {"_id": 1}})
    assertSuccess(
        result,
        STRING_QTY_DOCS,
        msg="$out should write documents that fail the validator when validationLevel is off",
    )


# Property [Existing Target Text Index]: a text index of the target
# survives $out and serves $text searches over the new documents.
NOTE_DOCS = [
    {"_id": 1, "note": "quiet harbor lantern"},
    {"_id": 2, "note": "busy market"},
    {"_id": 3, "note": "lantern festival"},
]


@pytest.mark.aggregate
def test_out_target_text_index_kept_and_searchable(collection):
    """Test a $text search on an $out target with a text index finds only the new documents."""
    collection.insert_many(NOTE_DOCS)
    target = collection.database[f"{collection.name}_target"]
    target.insert_one({"_id": 50, "note": "old lantern story"})
    target.create_index([("note", "text")])
    execute_command(
        collection,
        {"aggregate": collection.name, "pipeline": [{"$out": target.name}], "cursor": {}},
    )
    result = execute_command(
        collection,
        {
            "aggregate": target.name,
            "pipeline": [
                {"$match": {"$text": {"$search": "lantern"}}},
                {"$project": {"_id": 1, "scored": {"$gt": [{"$meta": "textScore"}, 0]}}},
                {"$sort": {"_id": 1}},
            ],
            "cursor": {},
        },
    )
    assertSuccess(
        result,
        [{"_id": 1, "scored": True}, {"_id": 3, "scored": True}],
        msg="$text on the $out target should return only new matching documents, with a score",
    )


@pytest.mark.aggregate
def test_out_target_compound_text_index_kept(collection):
    """Test a compound text index with weights on the $out target keeps its spec."""
    collection.insert_many(NOTE_DOCS)
    target = collection.database[f"{collection.name}_target"]
    target.insert_one({"_id": 60, "cat": "x", "note": "old"})
    execute_command(
        target,
        {
            "createIndexes": target.name,
            "indexes": [
                {
                    "key": {"cat": 1, "note": "text"},
                    "name": "cat_note_text",
                    "weights": {"note": 3},
                }
            ],
        },
    )
    execute_command(
        collection,
        {"aggregate": collection.name, "pipeline": [{"$out": target.name}], "cursor": {}},
    )
    result = execute_command(collection, {"listIndexes": target.name})
    assertSuccess(
        result,
        [
            {"v": 2, "key": {"_id": 1}, "name": "_id_"},
            {
                "v": 2,
                "key": {"cat": 1, "_fts": "text", "_ftsx": 1},
                "name": "cat_note_text",
                "weights": {"note": 3},
                "default_language": "english",
                "language_override": "language",
                "textIndexVersion": 3,
            },
        ],
        msg="$out should keep the target's compound text index with its key and weights",
    )
