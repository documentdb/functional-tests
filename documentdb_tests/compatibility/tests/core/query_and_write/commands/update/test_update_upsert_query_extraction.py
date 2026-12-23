"""
Tests for the document an update upsert inserts, built from its query and update.

Covers which query conditions on _id and on other fields are copied into the
inserted document (equality as a literal, $eq, one-element $in and $all, one
$and or $or branch, dotted paths), which are not (ranges, negations, $exists,
$elemMatch, several values, $nor), the conditions that fail the upsert, and the
generated ObjectId _id when no _id is given.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import pytest
from bson import Regex

from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import (
    FIELD_NOT_EXACTLY_SPECIFIED_ERROR,
    INVALID_BSON_ID_ERROR,
    NOT_EXACT_VALUE_FIELD_ERROR,
)
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.property_checks import Eq, IsType, NotExists, PerDoc
from documentdb_tests.framework.test_case import BaseTestCase


@dataclass(frozen=True)
class UpsertSeedTest(BaseTestCase):
    """One upsert statement on an empty collection."""

    query: Any = None
    update: Any = None


STORED_TESTS: list[UpsertSeedTest] = [
    # Property [Upsert Seed]: with no equality on _id the upsert generates an ObjectId _id; an _id
    # or field from the replacement, $set or $setOnInsert is stored, and a regex used as a value
    # is stored as a regex.
    UpsertSeedTest(
        "generated_id_empty_replacement",
        query={},
        update={},
        expected=PerDoc({"_id": IsType("objectId"), "k": NotExists()}),
        msg="Should generate an ObjectId _id in a replacement upsert on query {}",
    ),
    UpsertSeedTest(
        "generated_id_replacement_with_field",
        query={},
        update={"k": 5},
        expected=PerDoc({"_id": IsType("objectId"), "k": Eq(5)}),
        msg=(
            "Should generate an ObjectId _id and store k from the update in a replacement "
            "upsert on query {}"
        ),
    ),
    UpsertSeedTest(
        "generated_id_set_with_field",
        query={},
        update={"$set": {"k": 5}},
        expected=PerDoc({"_id": IsType("objectId"), "k": Eq(5)}),
        msg=(
            "Should generate an ObjectId _id and store k from the update in a $set upsert on "
            "query {}"
        ),
    ),
    UpsertSeedTest(
        "id_from_replacement",
        query={},
        update={"_id": 5},
        expected=[{"_id": 5}],
        msg="Should store _id 5 in a replacement upsert on query {}",
    ),
    UpsertSeedTest(
        "id_from_set",
        query={},
        update={"$set": {"_id": 5}},
        expected=[{"_id": 5}],
        msg="Should store _id 5 in a $set upsert on query {}",
    ),
    UpsertSeedTest(
        "id_from_set_on_insert",
        query={},
        update={"$setOnInsert": {"_id": 5}},
        expected=[{"_id": 5}],
        msg="Should store _id 5 in a $setOnInsert upsert on query {}",
    ),
    UpsertSeedTest(
        "regex_value_from_replacement",
        query={},
        update={"k": Regex("^q")},
        expected=PerDoc({"_id": IsType("objectId"), "k": Eq(Regex("^q"))}),
        msg=(
            "Should generate an ObjectId _id and store k from the update in a replacement "
            "upsert on query {}"
        ),
    ),
    UpsertSeedTest(
        "regex_value_from_set",
        query={},
        update={"$set": {"k": Regex("^q")}},
        expected=PerDoc({"_id": IsType("objectId"), "k": Eq(Regex("^q"))}),
        msg=(
            "Should generate an ObjectId _id and store k from the update in a $set upsert on "
            "query {}"
        ),
    ),
    UpsertSeedTest(
        "regex_eq_operator_extracted",
        query={"k": {"$eq": Regex("^q")}},
        update={"$set": {"a": 1}},
        expected=PerDoc({"_id": IsType("objectId"), "k": Eq(Regex("^q")), "a": Eq(1)}),
        msg=(
            "Should generate an ObjectId _id and store k from the query in a $set upsert on "
            "query {k: {$eq: /^q/}}"
        ),
    ),
    UpsertSeedTest(
        "regex_literal_not_extracted",
        query={"k": Regex("^q")},
        update={"$set": {"a": 1}},
        expected=PerDoc({"_id": IsType("objectId"), "a": Eq(1), "k": NotExists()}),
        msg="Should generate an ObjectId _id and leave k out in a $set upsert on query {k: /^q/}",
    ),
    # Property [Upsert Id Extraction]: an _id equality that names one value (a literal, $eq, a
    # one-element $in or $all, or one $and or $or branch) becomes the stored _id; two dotted _id
    # subfields with an update operator build the _id document.
    UpsertSeedTest(
        "id_eq_literal_replacement",
        query={"_id": 5},
        update={},
        expected=[{"_id": 5}],
        msg="Should store _id 5 in a replacement upsert on query {_id: 5}",
    ),
    UpsertSeedTest(
        "id_eq_operator_replacement",
        query={"_id": {"$eq": 5}},
        update={},
        expected=[{"_id": 5}],
        msg="Should store _id 5 in a replacement upsert on query {_id: {$eq: 5}}",
    ),
    UpsertSeedTest(
        "id_eq_operator_set",
        query={"_id": {"$eq": 5}},
        update={"$set": {"a": 1}},
        expected=[{"_id": 5, "a": 1}],
        msg="Should store _id 5 in a $set upsert on query {_id: {$eq: 5}}",
    ),
    UpsertSeedTest(
        "id_all_one_replacement",
        query={"_id": {"$all": [5]}},
        update={},
        expected=[{"_id": 5}],
        msg="Should store _id 5 in a replacement upsert on query {_id: {$all: [5]}}",
    ),
    UpsertSeedTest(
        "id_all_one_set",
        query={"_id": {"$all": [5]}},
        update={"$set": {"a": 1}},
        expected=[{"_id": 5, "a": 1}],
        msg="Should store _id 5 in a $set upsert on query {_id: {$all: [5]}}",
    ),
    UpsertSeedTest(
        "id_in_one_replacement",
        query={"_id": {"$in": [5]}},
        update={},
        expected=[{"_id": 5}],
        msg="Should store _id 5 in a replacement upsert on query {_id: {$in: [5]}}",
    ),
    UpsertSeedTest(
        "id_in_one_set",
        query={"_id": {"$in": [5]}},
        update={"$set": {"a": 1}},
        expected=[{"_id": 5, "a": 1}],
        msg="Should store _id 5 in a $set upsert on query {_id: {$in: [5]}}",
    ),
    UpsertSeedTest(
        "id_and_eq_literal_replacement",
        query={"$and": [{"_id": 5}]},
        update={},
        expected=[{"_id": 5}],
        msg="Should store _id 5 in a replacement upsert on query {$and: [{_id: 5}]}",
    ),
    UpsertSeedTest(
        "id_and_eq_literal_set",
        query={"$and": [{"_id": 5}]},
        update={"$set": {"a": 1}},
        expected=[{"_id": 5, "a": 1}],
        msg="Should store _id 5 in a $set upsert on query {$and: [{_id: 5}]}",
    ),
    UpsertSeedTest(
        "id_and_eq_operator_replacement",
        query={"$and": [{"_id": {"$eq": 5}}]},
        update={},
        expected=[{"_id": 5}],
        msg="Should store _id 5 in a replacement upsert on query {$and: [{_id: {$eq: 5}}]}",
    ),
    UpsertSeedTest(
        "id_and_eq_operator_set",
        query={"$and": [{"_id": {"$eq": 5}}]},
        update={"$set": {"a": 1}},
        expected=[{"_id": 5, "a": 1}],
        msg="Should store _id 5 in a $set upsert on query {$and: [{_id: {$eq: 5}}]}",
    ),
    UpsertSeedTest(
        "id_or_one_eq_literal_replacement",
        query={"$or": [{"_id": 5}]},
        update={},
        expected=[{"_id": 5}],
        msg="Should store _id 5 in a replacement upsert on query {$or: [{_id: 5}]}",
    ),
    UpsertSeedTest(
        "id_or_one_eq_literal_set",
        query={"$or": [{"_id": 5}]},
        update={"$set": {"a": 1}},
        expected=[{"_id": 5, "a": 1}],
        msg="Should store _id 5 in a $set upsert on query {$or: [{_id: 5}]}",
    ),
    UpsertSeedTest(
        "id_or_one_eq_operator_replacement",
        query={"$or": [{"_id": {"$eq": 5}}]},
        update={},
        expected=[{"_id": 5}],
        msg="Should store _id 5 in a replacement upsert on query {$or: [{_id: {$eq: 5}}]}",
    ),
    UpsertSeedTest(
        "id_or_one_eq_operator_set",
        query={"$or": [{"_id": {"$eq": 5}}]},
        update={"$set": {"a": 1}},
        expected=[{"_id": 5, "a": 1}],
        msg="Should store _id 5 in a $set upsert on query {$or: [{_id: {$eq: 5}}]}",
    ),
    UpsertSeedTest(
        "id_dotted_two_subfields_set",
        query={"_id.m": 5, "_id.p": 6},
        update={"$set": {"a": 1}},
        expected=[{"_id": {"m": 5, "p": 6}, "a": 1}],
        msg=(
            "Should build the _id document from the dotted query paths in a $set upsert on "
            "query {_id.m: 5, _id.p: 6}"
        ),
    ),
    # Property [Upsert Id Not Extracted]: a range, negation, existence, $elemMatch, multi-value or
    # $nor condition on _id leaves the upsert to generate an ObjectId _id.
    UpsertSeedTest(
        "id_gt_set",
        query={"_id": {"$gt": 5}},
        update={"$set": {"a": 1}},
        expected=PerDoc({"_id": IsType("objectId"), "a": Eq(1), "k": NotExists()}),
        msg="Should generate an ObjectId _id in a $set upsert on query {_id: {$gt: 5}}",
    ),
    UpsertSeedTest(
        "id_ne_set",
        query={"_id": {"$ne": 5}},
        update={"$set": {"a": 1}},
        expected=PerDoc({"_id": IsType("objectId"), "a": Eq(1), "k": NotExists()}),
        msg="Should generate an ObjectId _id in a $set upsert on query {_id: {$ne: 5}}",
    ),
    UpsertSeedTest(
        "id_in_two_set",
        query={"_id": {"$in": [5, 6]}},
        update={"$set": {"a": 1}},
        expected=PerDoc({"_id": IsType("objectId"), "a": Eq(1), "k": NotExists()}),
        msg="Should generate an ObjectId _id in a $set upsert on query {_id: {$in: [5, 6]}}",
    ),
    UpsertSeedTest(
        "id_elem_match_set",
        query={"_id": {"$elemMatch": {"$eq": 5}}},
        update={"$set": {"a": 1}},
        expected=PerDoc({"_id": IsType("objectId"), "a": Eq(1), "k": NotExists()}),
        msg=(
            "Should generate an ObjectId _id in a $set upsert on query {_id: {$elemMatch: "
            "{$eq: 5}}}"
        ),
    ),
    UpsertSeedTest(
        "id_exists_set",
        query={"_id": {"$exists": True}},
        update={"$set": {"a": 1}},
        expected=PerDoc({"_id": IsType("objectId"), "a": Eq(1), "k": NotExists()}),
        msg="Should generate an ObjectId _id in a $set upsert on query {_id: {$exists: True}}",
    ),
    UpsertSeedTest(
        "id_not_eq_set",
        query={"_id": {"$not": {"$eq": 5}}},
        update={"$set": {"a": 1}},
        expected=PerDoc({"_id": IsType("objectId"), "a": Eq(1), "k": NotExists()}),
        msg="Should generate an ObjectId _id in a $set upsert on query {_id: {$not: {$eq: 5}}}",
    ),
    UpsertSeedTest(
        "id_or_two_branches_set",
        query={"$or": [{"_id": {"$eq": 5}}, {"_id": 6}]},
        update={"$set": {"a": 1}},
        expected=PerDoc({"_id": IsType("objectId"), "a": Eq(1), "k": NotExists()}),
        msg=(
            "Should generate an ObjectId _id in a $set upsert on query {$or: [{_id: {$eq: "
            "5}}, {_id: 6}]}"
        ),
    ),
    UpsertSeedTest(
        "id_nor_literal_set",
        query={"$nor": [{"_id": 5}]},
        update={"$set": {"a": 1}},
        expected=PerDoc({"_id": IsType("objectId"), "a": Eq(1), "k": NotExists()}),
        msg="Should generate an ObjectId _id in a $set upsert on query {$nor: [{_id: 5}]}",
    ),
    UpsertSeedTest(
        "id_nor_operator_set",
        query={"$nor": [{"_id": {"$eq": 5}}]},
        update={"$set": {"a": 1}},
        expected=PerDoc({"_id": IsType("objectId"), "a": Eq(1), "k": NotExists()}),
        msg="Should generate an ObjectId _id in a $set upsert on query {$nor: [{_id: {$eq: 5}}]}",
    ),
    UpsertSeedTest(
        "id_nor_two_branches_set",
        query={"$nor": [{"_id": {"$eq": 5}}, {"_id": 5}]},
        update={"$set": {"a": 1}},
        expected=PerDoc({"_id": IsType("objectId"), "a": Eq(1), "k": NotExists()}),
        msg=(
            "Should generate an ObjectId _id in a $set upsert on query {$nor: [{_id: {$eq: "
            "5}}, {_id: 5}]}"
        ),
    ),
    # Property [Upsert Field Extraction]: an equality on a non-_id field that names one value is
    # stored with an update operator; a replacement stores only its own fields.
    UpsertSeedTest(
        "k_eq_literal_replacement",
        query={"k": 5},
        update={},
        expected=PerDoc({"_id": IsType("objectId"), "k": NotExists()}),
        msg=(
            "Should generate an ObjectId _id and leave k out in a replacement upsert on query"
            " {k: 5}"
        ),
    ),
    UpsertSeedTest(
        "k_eq_operator_set",
        query={"k": {"$eq": 5}},
        update={"$set": {"a": 1}},
        expected=PerDoc({"_id": IsType("objectId"), "k": Eq(5), "a": Eq(1)}),
        msg=(
            "Should generate an ObjectId _id and store k from the query in a $set upsert on "
            "query {k: {$eq: 5}}"
        ),
    ),
    UpsertSeedTest(
        "k_in_one_set",
        query={"k": {"$in": [5]}},
        update={"$set": {"a": 1}},
        expected=PerDoc({"_id": IsType("objectId"), "k": Eq(5), "a": Eq(1)}),
        msg=(
            "Should generate an ObjectId _id and store k from the query in a $set upsert on "
            "query {k: {$in: [5]}}"
        ),
    ),
    UpsertSeedTest(
        "k_all_one_set",
        query={"k": {"$all": [5]}},
        update={"$set": {"a": 1}},
        expected=PerDoc({"_id": IsType("objectId"), "k": Eq(5), "a": Eq(1)}),
        msg=(
            "Should generate an ObjectId _id and store k from the query in a $set upsert on "
            "query {k: {$all: [5]}}"
        ),
    ),
    UpsertSeedTest(
        "k_and_eq_operator_set",
        query={"$and": [{"k": {"$eq": 5}}]},
        update={"$set": {"a": 1}},
        expected=PerDoc({"_id": IsType("objectId"), "k": Eq(5), "a": Eq(1)}),
        msg=(
            "Should generate an ObjectId _id and store k from the query in a $set upsert on "
            "query {$and: [{k: {$eq: 5}}]}"
        ),
    ),
    UpsertSeedTest(
        "k_or_one_eq_operator_set",
        query={"$or": [{"k": {"$eq": 5}}]},
        update={"$set": {"a": 1}},
        expected=PerDoc({"_id": IsType("objectId"), "k": Eq(5), "a": Eq(1)}),
        msg=(
            "Should generate an ObjectId _id and store k from the query in a $set upsert on "
            "query {$or: [{k: {$eq: 5}}]}"
        ),
    ),
    UpsertSeedTest(
        "k_array_literal_set",
        query={"k": [5, 6]},
        update={"$set": {"a": 1}},
        expected=PerDoc({"_id": IsType("objectId"), "k": Eq([5, 6]), "a": Eq(1)}),
        msg=(
            "Should generate an ObjectId _id and store k from the query in a $set upsert on "
            "query {k: [5, 6]}"
        ),
    ),
    UpsertSeedTest(
        "k_doc_with_dotted_key_set",
        query={"k": {"k.k": 5}},
        update={"$set": {"a": 1}},
        expected=PerDoc({"_id": IsType("objectId"), "k": Eq({"k.k": 5}), "a": Eq(1)}),
        msg=(
            "Should generate an ObjectId _id and store k from the query in a $set upsert on "
            "query {k: {k.k: 5}}"
        ),
    ),
    # Property [Upsert Field Not Extracted]: a negation, existence, $elemMatch, multi-value or
    # $nor condition on a field leaves it out of the stored document.
    UpsertSeedTest(
        "k_ne_set",
        query={"k": {"$ne": 5}},
        update={"$set": {"a": 1}},
        expected=PerDoc({"_id": IsType("objectId"), "a": Eq(1), "k": NotExists()}),
        msg=(
            "Should generate an ObjectId _id and leave k out in a $set upsert on query {k: "
            "{$ne: 5}}"
        ),
    ),
    UpsertSeedTest(
        "k_in_two_set",
        query={"k": {"$in": [5, 6]}},
        update={"$set": {"a": 1}},
        expected=PerDoc({"_id": IsType("objectId"), "a": Eq(1), "k": NotExists()}),
        msg=(
            "Should generate an ObjectId _id and leave k out in a $set upsert on query {k: "
            "{$in: [5, 6]}}"
        ),
    ),
    UpsertSeedTest(
        "k_elem_match_set",
        query={"k": {"$elemMatch": {"$eq": 5}}},
        update={"$set": {"a": 1}},
        expected=PerDoc({"_id": IsType("objectId"), "a": Eq(1), "k": NotExists()}),
        msg=(
            "Should generate an ObjectId _id and leave k out in a $set upsert on query {k: "
            "{$elemMatch: {$eq: 5}}}"
        ),
    ),
    UpsertSeedTest(
        "k_exists_set",
        query={"k": {"$exists": True}},
        update={"$set": {"a": 1}},
        expected=PerDoc({"_id": IsType("objectId"), "a": Eq(1), "k": NotExists()}),
        msg=(
            "Should generate an ObjectId _id and leave k out in a $set upsert on query {k: "
            "{$exists: True}}"
        ),
    ),
    UpsertSeedTest(
        "k_not_eq_set",
        query={"k": {"$not": {"$eq": 5}}},
        update={"$set": {"a": 1}},
        expected=PerDoc({"_id": IsType("objectId"), "a": Eq(1), "k": NotExists()}),
        msg=(
            "Should generate an ObjectId _id and leave k out in a $set upsert on query {k: "
            "{$not: {$eq: 5}}}"
        ),
    ),
    UpsertSeedTest(
        "k_nor_literal_set",
        query={"$nor": [{"k": 5}]},
        update={"$set": {"a": 1}},
        expected=PerDoc({"_id": IsType("objectId"), "a": Eq(1), "k": NotExists()}),
        msg=(
            "Should generate an ObjectId _id and leave k out in a $set upsert on query {$nor:"
            " [{k: 5}]}"
        ),
    ),
    UpsertSeedTest(
        "k_nor_operator_set",
        query={"$nor": [{"k": {"$eq": 5}}]},
        update={"$set": {"a": 1}},
        expected=PerDoc({"_id": IsType("objectId"), "a": Eq(1), "k": NotExists()}),
        msg=(
            "Should generate an ObjectId _id and leave k out in a $set upsert on query {$nor:"
            " [{k: {$eq: 5}}]}"
        ),
    ),
    UpsertSeedTest(
        "k_nor_two_branches_set",
        query={"$nor": [{"k": {"$eq": 5}}, {"k": 5}]},
        update={"$set": {"a": 1}},
        expected=PerDoc({"_id": IsType("objectId"), "a": Eq(1), "k": NotExists()}),
        msg=(
            "Should generate an ObjectId _id and leave k out in a $set upsert on query {$nor:"
            " [{k: {$eq: 5}}, {k: 5}]}"
        ),
    ),
    # Property [Upsert Nested Field Extraction]: an equality on a dotted path builds the nested
    # document.
    UpsertSeedTest(
        "kp_eq_operator_set",
        query={"k.p": {"$eq": 5}},
        update={"$set": {"a": 1}},
        expected=PerDoc({"_id": IsType("objectId"), "k": Eq({"p": 5}), "a": Eq(1)}),
        msg=(
            "Should generate an ObjectId _id and store k from the query in a $set upsert on "
            "query {k.p: {$eq: 5}}"
        ),
    ),
    UpsertSeedTest(
        "kp_all_one_set",
        query={"k.p": {"$all": [5]}},
        update={"$set": {"a": 1}},
        expected=PerDoc({"_id": IsType("objectId"), "k": Eq({"p": 5}), "a": Eq(1)}),
        msg=(
            "Should generate an ObjectId _id and store k from the query in a $set upsert on "
            "query {k.p: {$all: [5]}}"
        ),
    ),
    UpsertSeedTest(
        "kp_and_eq_literal_set",
        query={"$and": [{"k.p": 5}]},
        update={"$set": {"a": 1}},
        expected=PerDoc({"_id": IsType("objectId"), "k": Eq({"p": 5}), "a": Eq(1)}),
        msg=(
            "Should generate an ObjectId _id and store k from the query in a $set upsert on "
            "query {$and: [{k.p: 5}]}"
        ),
    ),
    UpsertSeedTest(
        "kp_and_eq_operator_set",
        query={"$and": [{"k.p": {"$eq": 5}}]},
        update={"$set": {"a": 1}},
        expected=PerDoc({"_id": IsType("objectId"), "k": Eq({"p": 5}), "a": Eq(1)}),
        msg=(
            "Should generate an ObjectId _id and store k from the query in a $set upsert on "
            "query {$and: [{k.p: {$eq: 5}}]}"
        ),
    ),
    UpsertSeedTest(
        "kp_or_one_eq_literal_set",
        query={"$or": [{"k.p": 5}]},
        update={"$set": {"a": 1}},
        expected=PerDoc({"_id": IsType("objectId"), "k": Eq({"p": 5}), "a": Eq(1)}),
        msg=(
            "Should generate an ObjectId _id and store k from the query in a $set upsert on "
            "query {$or: [{k.p: 5}]}"
        ),
    ),
    UpsertSeedTest(
        "kp_or_one_eq_operator_set",
        query={"$or": [{"k.p": {"$eq": 5}}]},
        update={"$set": {"a": 1}},
        expected=PerDoc({"_id": IsType("objectId"), "k": Eq({"p": 5}), "a": Eq(1)}),
        msg=(
            "Should generate an ObjectId _id and store k from the query in a $set upsert on "
            "query {$or: [{k.p: {$eq: 5}}]}"
        ),
    ),
]


@pytest.mark.parametrize("test", pytest_params(STORED_TESTS))
def test_update_upsert_stored_document(collection, test: UpsertSeedTest):
    """Test the document an upsert stores from its query and update."""
    execute_command(
        collection,
        {
            "update": collection.name,
            "updates": [{"q": test.query, "u": test.update, "upsert": True}],
        },
    )
    result = execute_command(collection, {"find": collection.name, "filter": {}})
    assertResult(result, expected=test.expected, msg=test.msg)


ERROR_TESTS: list[UpsertSeedTest] = [
    # Property [Upsert Id Extraction Errors]: an array _id, or an _id the query gives two values
    # or a value and a subfield, fails the upsert.
    UpsertSeedTest(
        "id_array_literal_replacement",
        query={"_id": [5, 6]},
        update={},
        error_code=NOT_EXACT_VALUE_FIELD_ERROR,
        msg="Should fail a replacement upsert on query {_id: [5, 6]} with error 54",
    ),
    UpsertSeedTest(
        "id_array_literal_set",
        query={"_id": [5, 6]},
        update={"$set": {"a": 1}},
        error_code=INVALID_BSON_ID_ERROR,
        msg="Should fail a $set upsert on query {_id: [5, 6]} with error 53",
    ),
    UpsertSeedTest(
        "id_eq_array_replacement",
        query={"_id": {"$eq": [5, 6]}},
        update={},
        error_code=NOT_EXACT_VALUE_FIELD_ERROR,
        msg="Should fail a replacement upsert on query {_id: {$eq: [5, 6]}} with error 54",
    ),
    UpsertSeedTest(
        "id_eq_array_set",
        query={"_id": {"$eq": [5, 6]}},
        update={"$set": {"a": 1}},
        error_code=INVALID_BSON_ID_ERROR,
        msg="Should fail a $set upsert on query {_id: {$eq: [5, 6]}} with error 53",
    ),
    UpsertSeedTest(
        "id_all_two_set",
        query={"_id": {"$all": [5, 6]}},
        update={"$set": {"a": 1}},
        error_code=NOT_EXACT_VALUE_FIELD_ERROR,
        msg="Should fail a $set upsert on query {_id: {$all: [5, 6]}} with error 54",
    ),
    UpsertSeedTest(
        "id_and_two_values_set",
        query={"$and": [{"_id": 5}, {"_id": 6}]},
        update={"$set": {"a": 1}},
        error_code=NOT_EXACT_VALUE_FIELD_ERROR,
        msg="Should fail a $set upsert on query {$and: [{_id: 5}, {_id: 6}]} with error 54",
    ),
    UpsertSeedTest(
        "id_and_operator_two_values_set",
        query={"$and": [{"_id": {"$eq": 5}}, {"_id": 6}]},
        update={"$set": {"a": 1}},
        error_code=NOT_EXACT_VALUE_FIELD_ERROR,
        msg="Should fail a $set upsert on query {$and: [{_id: {$eq: 5}}, {_id: 6}]} with error 54",
    ),
    UpsertSeedTest(
        "id_with_dotted_subfield_replacement",
        query={"_id": 5, "_id.m": 5},
        update={},
        error_code=FIELD_NOT_EXACTLY_SPECIFIED_ERROR,
        msg="Should fail a replacement upsert on query {_id: 5, _id.m: 5} with error 111",
    ),
    UpsertSeedTest(
        "id_with_dotted_subfield_set",
        query={"_id": 5, "_id.m": 5},
        update={"$set": {"a": 1}},
        error_code=NOT_EXACT_VALUE_FIELD_ERROR,
        msg="Should fail a $set upsert on query {_id: 5, _id.m: 5} with error 54",
    ),
    UpsertSeedTest(
        "id_doc_with_dotted_subfield_replacement",
        query={"_id": {"m": 5}, "_id.m": 5},
        update={},
        error_code=FIELD_NOT_EXACTLY_SPECIFIED_ERROR,
        msg="Should fail a replacement upsert on query {_id: {m: 5}, _id.m: 5} with error 111",
    ),
    UpsertSeedTest(
        "id_doc_with_dotted_subfield_set",
        query={"_id": {"m": 5}, "_id.m": 5},
        update={"$set": {"a": 1}},
        error_code=NOT_EXACT_VALUE_FIELD_ERROR,
        msg="Should fail a $set upsert on query {_id: {m: 5}, _id.m: 5} with error 54",
    ),
    UpsertSeedTest(
        "id_dotted_two_subfields_replacement",
        query={"_id.m": 5, "_id.p": 6},
        update={},
        error_code=FIELD_NOT_EXACTLY_SPECIFIED_ERROR,
        msg="Should fail a replacement upsert on query {_id.m: 5, _id.p: 6} with error 111",
    ),
    # Property [Upsert Field Extraction Errors]: a field the query gives two values fails the
    # upsert.
    UpsertSeedTest(
        "k_all_two_set",
        query={"k": {"$all": [5, 6]}},
        update={"$set": {"a": 1}},
        error_code=NOT_EXACT_VALUE_FIELD_ERROR,
        msg="Should fail a $set upsert on query {k: {$all: [5, 6]}} with error 54",
    ),
    UpsertSeedTest(
        "k_and_two_values_set",
        query={"$and": [{"k": 5}, {"k": 6}]},
        update={"$set": {"a": 1}},
        error_code=NOT_EXACT_VALUE_FIELD_ERROR,
        msg="Should fail a $set upsert on query {$and: [{k: 5}, {k: 6}]} with error 54",
    ),
    UpsertSeedTest(
        "k_and_operator_two_values_set",
        query={"$and": [{"k": {"$eq": 5}}, {"k": 6}]},
        update={"$set": {"a": 1}},
        error_code=NOT_EXACT_VALUE_FIELD_ERROR,
        msg="Should fail a $set upsert on query {$and: [{k: {$eq: 5}}, {k: 6}]} with error 54",
    ),
    # Property [Upsert Nested Field Conflicts]: a field given both a value and a dotted subpath
    # condition fails the upsert.
    UpsertSeedTest(
        "k_value_and_kp_set",
        query={"k": 5, "k.p": 5},
        update={"$set": {"a": 1}},
        error_code=NOT_EXACT_VALUE_FIELD_ERROR,
        msg="Should fail a $set upsert on query {k: 5, k.p: 5} with error 54",
    ),
    UpsertSeedTest(
        "k_empty_doc_and_kp_set",
        query={"k": {}, "k.p": 5},
        update={"$set": {"a": 1}},
        error_code=NOT_EXACT_VALUE_FIELD_ERROR,
        msg="Should fail a $set upsert on query {k: {}, k.p: 5} with error 54",
    ),
    UpsertSeedTest(
        "k_doc_and_kp_same_key_set",
        query={"k": {"p": 5}, "k.p": 5},
        update={"$set": {"a": 1}},
        error_code=NOT_EXACT_VALUE_FIELD_ERROR,
        msg="Should fail a $set upsert on query {k: {p: 5}, k.p: 5} with error 54",
    ),
    UpsertSeedTest(
        "k_doc_and_kq_other_key_set",
        query={"k": {"p": 5}, "k.q": 5},
        update={"$set": {"a": 1}},
        error_code=NOT_EXACT_VALUE_FIELD_ERROR,
        msg="Should fail a $set upsert on query {k: {p: 5}, k.q: 5} with error 54",
    ),
    UpsertSeedTest(
        "k_array_and_kp_set",
        query={"k": [5, {"p": 5}], "k.p": 5},
        update={"$set": {"a": 1}},
        error_code=NOT_EXACT_VALUE_FIELD_ERROR,
        msg="Should fail a $set upsert on query {k: [5, {p: 5}], k.p: 5} with error 54",
    ),
]


@pytest.mark.parametrize("test", pytest_params(ERROR_TESTS))
def test_update_upsert_extraction_errors(collection, test: UpsertSeedTest):
    """Test the error an upsert gives when its query cannot seed the inserted document."""
    result = execute_command(
        collection,
        {
            "update": collection.name,
            "updates": [{"q": test.query, "u": test.update, "upsert": True}],
        },
    )
    assertResult(result, error_code=test.error_code, msg=test.msg)
