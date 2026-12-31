"""
Tests for the arrayFilters option forms of update commands.
"""

from dataclasses import dataclass
from typing import Any, Callable, Optional

import pytest

from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import (
    BAD_VALUE_ERROR,
    CONFLICTING_UPDATE_OPERATORS_ERROR,
    FAILED_TO_PARSE_ERROR,
    PATH_NOT_VIABLE_ERROR,
    TYPE_MISMATCH_ERROR,
)
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_case import BaseTestCase


@dataclass(frozen=True)
class PositionalFilteredOptionFormsCase(BaseTestCase):
    """Test case: setup documents, setup commands, the command under test, an optional read."""

    docs: Optional[list] = None
    steps: tuple = ()
    command: Optional[Callable[[str], Any]] = None
    check: Optional[Callable[[str], Any]] = None
    raw: bool = False
    post: Optional[Callable[[Any], Any]] = None
    props: bool = False


# Property [Option Forms]: arrayFilters accepts and rejects these option shapes in update and
# findAndModify.
TESTS: list[PositionalFilteredOptionFormsCase] = [
    PositionalFilteredOptionFormsCase(
        "array_filters_not_an_array_rejected",
        docs=[{"_id": 1, "xs": [1, 2, 3]}],
        command=lambda c: {
            "update": c,
            "updates": [{"q": {"_id": 1}, "u": {"$set": {"xs.$[i]": 9}}, "arrayFilters": {"i": 1}}],
        },
        error_code=TYPE_MISMATCH_ERROR,
        msg="Should reject arrayFilters that is a document instead of an array",
    ),
    PositionalFilteredOptionFormsCase(
        "array_filter_element_not_a_document_rejected",
        docs=[{"_id": 1, "xs": [1, 2, 3]}],
        command=lambda c: {
            "update": c,
            "updates": [{"q": {"_id": 1}, "u": {"$set": {"xs.$[i]": 9}}, "arrayFilters": ["x"]}],
        },
        error_code=TYPE_MISMATCH_ERROR,
        msg="Should reject an arrayFilters element that is not a document",
    ),
    PositionalFilteredOptionFormsCase(
        "array_filter_with_two_top_level_names_rejected",
        docs=[{"_id": 1, "xs": [1, 2, 3]}],
        command=lambda c: {
            "update": c,
            "updates": [
                {
                    "q": {"_id": 1},
                    "u": {"$set": {"xs.$[i]": 9}},
                    "arrayFilters": [{"i": {"$gt": 0}, "j": {"$gt": 0}}],
                }
            ],
        },
        error_code=FAILED_TO_PARSE_ERROR,
        msg="Should reject one filter that names two identifiers",
    ),
    PositionalFilteredOptionFormsCase(
        "two_filters_with_same_identifier_rejected",
        docs=[{"_id": 1, "xs": [1, 2, 3]}],
        command=lambda c: {
            "update": c,
            "updates": [
                {
                    "q": {"_id": 1},
                    "u": {"$set": {"xs.$[i]": 9}},
                    "arrayFilters": [{"i": {"$gt": 0}}, {"i": {"$lt": 5}}],
                }
            ],
        },
        error_code=FAILED_TO_PARSE_ERROR,
        msg="Should reject two filters for the same identifier",
    ),
    PositionalFilteredOptionFormsCase(
        "filter_without_top_level_name_rejected",
        docs=[{"_id": 1, "xs": [1, 2, 3]}],
        command=lambda c: {
            "update": c,
            "updates": [
                {"q": {"_id": 1}, "u": {"$set": {"xs.$[i]": 9}}, "arrayFilters": [{"$or": [{}]}]}
            ],
        },
        error_code=FAILED_TO_PARSE_ERROR,
        msg="Should reject a filter that has no identifier",
    ),
    PositionalFilteredOptionFormsCase(
        "two_identifiers_and_logical_filter_accepted",
        docs=[{"_id": 1, "xs": [{"b": 1, "c": 2}, {"b": 2, "c": 2}]}],
        command=lambda c: {
            "update": c,
            "updates": [
                {
                    "q": {"_id": 1},
                    "u": {"$set": {"xs.$[i].x": 1, "xs.$[j].y": 1}},
                    "arrayFilters": [{"i.b": 1}, {"$or": [{"j.c": 2}, {"j.b": 7}]}],
                }
            ],
        },
        check=lambda c: {"find": c, "filter": {}, "sort": {"_id": 1}},
        expected=[{"_id": 1, "xs": [{"b": 1, "c": 2, "x": 1, "y": 1}, {"b": 2, "c": 2, "y": 1}]}],
        msg="Should accept two identifiers where one filter holds a logical $or",
    ),
    PositionalFilteredOptionFormsCase(
        "find_and_modify_array_filter_element_not_a_document_rejected",
        docs=[{"_id": 1, "xs": [1, 2, 3]}],
        command=lambda c: {
            "findAndModify": c,
            "query": {"_id": 1},
            "update": {"$set": {"xs.$[i]": 9}},
            "arrayFilters": ["x"],
        },
        error_code=TYPE_MISMATCH_ERROR,
        msg=("Should reject a findAndModify arrayFilters element that is not a " "document"),
    ),
    PositionalFilteredOptionFormsCase(
        "find_and_modify_remove_with_array_filters_rejected",
        docs=[{"_id": 1, "xs": [1, 2, 3]}],
        command=lambda c: {
            "findAndModify": c,
            "query": {"_id": 1},
            "remove": True,
            "arrayFilters": [{"i": {"$gt": 0}}],
        },
        error_code=FAILED_TO_PARSE_ERROR,
        msg="Should reject arrayFilters on a findAndModify that removes",
    ),
    PositionalFilteredOptionFormsCase(
        "find_and_modify_filter_with_two_names_rejected",
        docs=[{"_id": 1, "xs": [1, 2, 3]}],
        command=lambda c: {
            "findAndModify": c,
            "query": {"_id": 1},
            "update": {"$set": {"xs.$[i]": 9}},
            "arrayFilters": [{"i": {"$gt": 0}, "j": {"$gt": 0}}],
        },
        error_code=FAILED_TO_PARSE_ERROR,
        msg="Should reject a findAndModify filter that names two identifiers",
    ),
    PositionalFilteredOptionFormsCase(
        "find_and_modify_valid_array_filters_on_missing_document",
        docs=[{"_id": 1, "xs": [1, 2, 3]}],
        command=lambda c: {
            "findAndModify": c,
            "query": {"_id": 99},
            "update": {"$set": {"xs.$[i]": 9}},
            "arrayFilters": [{"i": {"$gt": 0}}],
        },
        raw=True,
        expected={"lastErrorObject": {"n": 0, "updatedExisting": False}, "value": None, "ok": 1.0},
        msg="Should return a null value when valid filters match no document",
    ),
    PositionalFilteredOptionFormsCase(
        "bulk_update_array_filters_not_an_array_rejected",
        docs=[{"_id": 1, "xs": [1, 2, 3]}],
        command=lambda c: {
            "update": c,
            "ordered": True,
            "updates": [
                {"q": {"_id": 1}, "u": {"$set": {"xs.$[i]": 9}}, "arrayFilters": {"i": 1}},
                {
                    "q": {"_id": 1},
                    "u": {"$set": {"xs.$[i]": 9}},
                    "arrayFilters": [{"i": {"$gt": 0}}],
                },
            ],
        },
        error_code=TYPE_MISMATCH_ERROR,
        msg=("Should fail an ordered batch whose first update has non-array " "arrayFilters"),
    ),
    PositionalFilteredOptionFormsCase(
        "bulk_update_one_array_filters",
        docs=[{"_id": 1, "xs": [1, 2, 3]}],
        command=lambda c: {
            "update": c,
            "ordered": True,
            "updates": [
                {
                    "q": {"_id": 1},
                    "u": {"$set": {"xs.$[i]": 9}},
                    "arrayFilters": [{"i": {"$gt": 2}}],
                },
                {"q": {"_id": 1}, "u": {"$set": {"xs.$[i]": 9}}, "arrayFilters": "x"},
            ],
        },
        error_code=TYPE_MISMATCH_ERROR,
        msg=("Should fail an ordered batch whose second update has a string for " "arrayFilters"),
    ),
    PositionalFilteredOptionFormsCase(
        "find_one_and_update_array_filters",
        docs=[{"_id": 1, "xs": [1, 2, 3]}],
        command=lambda c: {
            "findAndModify": c,
            "query": {"_id": 1},
            "update": {"$set": {"xs.$[i]": 9}},
            "arrayFilters": "x",
        },
        error_code=TYPE_MISMATCH_ERROR,
        msg="Should reject a string for arrayFilters in findAndModify",
    ),
    PositionalFilteredOptionFormsCase(
        "update_one_array_filters_no_match",
        docs=[{"_id": 1, "xs": [1, 2, 3]}],
        command=lambda c: {
            "update": c,
            "updates": [
                {
                    "q": {"_id": 1},
                    "u": {"$set": {"xs.$[i]": 9}},
                    "arrayFilters": [{"i": {"$gt": 50}}],
                }
            ],
        },
        check=lambda c: {"find": c, "filter": {}, "sort": {"_id": 1}},
        expected=[{"_id": 1, "xs": [1, 2, 3]}],
        msg="Should leave the document unchanged when valid filters match no element",
    ),
    PositionalFilteredOptionFormsCase(
        "bulk_write_array_filters",
        docs=[{"_id": 1, "xs": [1, 2, 3]}],
        command=lambda c: {
            "update": c,
            "updates": [
                {"q": {"_id": 1}, "u": {"$set": {"xs.$[i]": 9}}, "arrayFilters": "x", "multi": True}
            ],
        },
        error_code=TYPE_MISMATCH_ERROR,
        msg="Should reject a string for arrayFilters on a multi-document update",
    ),
    PositionalFilteredOptionFormsCase(
        "explain_update_array_filters",
        docs=[{"_id": 1, "xs": [1, 2, 3]}],
        command=lambda c: {
            "explain": {
                "update": c,
                "updates": [{"q": {"_id": 1}, "u": {"$set": {"xs.$[i]": 9}}, "arrayFilters": "x"}],
            },
            "verbosity": "queryPlanner",
        },
        error_code=TYPE_MISMATCH_ERROR,
        msg="Should reject a string for arrayFilters when explaining an update",
    ),
    PositionalFilteredOptionFormsCase(
        "explain_update_valid_array_filters_accepted",
        docs=[{"_id": 1, "xs": [1, 2, 3]}],
        command=lambda c: {
            "explain": {
                "update": c,
                "updates": [
                    {
                        "q": {"_id": 1},
                        "u": {"$set": {"xs.$[i]": 9}},
                        "arrayFilters": [{"i": {"$gt": 1}}],
                    }
                ],
            },
            "verbosity": "queryPlanner",
        },
        raw=True,
        post=lambda r: r["ok"],
        expected=1.0,
        msg="Should accept the explain of an update with valid arrayFilters",
    ),
    PositionalFilteredOptionFormsCase(
        "explain_find_and_modify_string_array_filters_rejected",
        docs=[{"_id": 1, "xs": [1, 2, 3]}],
        command=lambda c: {
            "explain": {
                "findAndModify": c,
                "query": {"_id": 1},
                "update": {"$set": {"xs.$[i]": 9}},
                "arrayFilters": "x",
            },
            "verbosity": "queryPlanner",
        },
        error_code=TYPE_MISMATCH_ERROR,
        msg="Should reject a string for arrayFilters when explaining a findAndModify",
    ),
    PositionalFilteredOptionFormsCase(
        "explain_find_and_modify_valid_array_filters_accepted",
        docs=[{"_id": 1, "xs": [1, 2, 3]}],
        command=lambda c: {
            "explain": {
                "findAndModify": c,
                "query": {"_id": 1},
                "update": {"$set": {"xs.$[i]": 9}},
                "arrayFilters": [{"i": {"$gt": 1}}],
            },
            "verbosity": "queryPlanner",
        },
        raw=True,
        post=lambda r: r["ok"],
        expected=1.0,
        msg="Should accept the explain of a findAndModify with valid arrayFilters",
    ),
    PositionalFilteredOptionFormsCase(
        "multi_update_filtered_and_all_positional",
        docs=[{"_id": 1, "xs": [1, 2, 3], "b": [1, 2]}, {"_id": 2, "xs": [3, 4], "b": [5]}],
        command=lambda c: {
            "update": c,
            "updates": [
                {
                    "q": {},
                    "u": {"$set": {"xs.$[i]": 9, "b.$[]": 7}},
                    "arrayFilters": [{"i": {"$gte": 2}}],
                    "multi": True,
                }
            ],
        },
        check=lambda c: {"find": c, "filter": {}, "sort": {"_id": 1}},
        expected=[{"_id": 1, "xs": [1, 9, 9], "b": [7, 7]}, {"_id": 2, "xs": [9, 9], "b": [7]}],
        msg=(
            "Should apply filtered and all-element positional updates to every " "matched document"
        ),
    ),
    PositionalFilteredOptionFormsCase(
        "array_filters_use_operation_collation",
        docs=[{"_id": 1, "xs": ["a", "A", "b"]}],
        command=lambda c: {
            "update": c,
            "updates": [
                {
                    "q": {"_id": 1},
                    "u": {"$set": {"xs.$[i]": "z"}},
                    "arrayFilters": [{"i": "a"}],
                    "collation": {"locale": "en", "strength": 2},
                }
            ],
        },
        check=lambda c: {"find": c, "filter": {}, "sort": {"_id": 1}},
        expected=[{"_id": 1, "xs": ["z", "z", "b"]}],
        msg="Should match strings case-insensitively under the operation collation",
    ),
    PositionalFilteredOptionFormsCase(
        "array_filters_use_collection_default_collation",
        docs=[{"_id": 1, "xs": ["a", "A", "b"]}],
        steps=(lambda c: {"create": c, "collation": {"locale": "en", "strength": 2}},),
        command=lambda c: {
            "update": c,
            "updates": [
                {"q": {"_id": 1}, "u": {"$set": {"xs.$[i]": "z"}}, "arrayFilters": [{"i": "a"}]}
            ],
        },
        check=lambda c: {"find": c, "filter": {}, "sort": {"_id": 1}},
        expected=[{"_id": 1, "xs": ["z", "A", "b"]}],
        msg=("Should match strings case-insensitively under the collection default " "collation"),
    ),
    PositionalFilteredOptionFormsCase(
        "identifier_with_positional_dollar_at_same_position_rejected",
        docs=[{"_id": 1, "xs": [1, 2, 3]}],
        command=lambda c: {
            "update": c,
            "updates": [
                {
                    "q": {"_id": 1, "xs": 2},
                    "u": {"$set": {"xs.$[i]": 9, "xs.$": 8}},
                    "arrayFilters": [{"i": {"$gt": 1}}],
                }
            ],
        },
        error_code=CONFLICTING_UPDATE_OPERATORS_ERROR,
        msg=(
            "Should reject a filtered identifier and the positional operator at one "
            "path position"
        ),
    ),
    PositionalFilteredOptionFormsCase(
        "implicit_array_traversal_in_path_rejected",
        docs=[{"_id": 1, "xs": [{"b": 1}], "c": [1]}],
        command=lambda c: {
            "update": c,
            "updates": [
                {
                    "q": {"_id": 1},
                    "u": {"$set": {"xs.b": 5, "c.$[i]": 2}},
                    "arrayFilters": [{"i": 1}],
                }
            ],
        },
        error_code=PATH_NOT_VIABLE_ERROR,
        msg="Should reject a path that crosses an array of documents without an index",
    ),
    PositionalFilteredOptionFormsCase(
        "identifier_with_special_characters_rejected",
        docs=[{"_id": 1, "xs": [1, 2, 3]}],
        command=lambda c: {
            "update": c,
            "updates": [
                {
                    "q": {"_id": 1},
                    "u": {"$set": {"xs.$[Id]": 9}},
                    "arrayFilters": [{"Id": {"$gt": 0}}],
                }
            ],
        },
        error_code=BAD_VALUE_ERROR,
        msg="Should reject an identifier that starts with an upper-case letter",
    ),
    PositionalFilteredOptionFormsCase(
        "nested_identifiers_disjoint_fields_no_conflict",
        docs=[
            {
                "_id": 1,
                "xs": [
                    {"b": [{"c": 1, "d": 1}, {"c": 2, "d": 2}], "k": 1},
                    {"b": [{"c": 3, "d": 3}], "k": 2},
                ],
            }
        ],
        command=lambda c: {
            "update": c,
            "updates": [
                {
                    "q": {"_id": 1},
                    "u": {"$set": {"xs.$[i].b.$[k].c": 5, "xs.$[j].b.$[k].d": 6}},
                    "arrayFilters": [{"i.k": 1}, {"j.k": 2}, {"k.c": {"$exists": True}}],
                }
            ],
        },
        check=lambda c: {"find": c, "filter": {}, "sort": {"_id": 1}},
        expected=[
            {
                "_id": 1,
                "xs": [
                    {"b": [{"c": 5, "d": 1}, {"c": 5, "d": 2}], "k": 1},
                    {"b": [{"c": 3, "d": 6}], "k": 2},
                ],
            }
        ],
        msg=("Should apply updates through nested identifiers that write different " "fields"),
    ),
    PositionalFilteredOptionFormsCase(
        "nested_identifiers_same_field_conflict_when_overlapping",
        docs=[
            {
                "_id": 1,
                "xs": [
                    {"b": [{"c": 1, "d": 1}, {"c": 2, "d": 2}], "k": 1},
                    {"b": [{"c": 3, "d": 3}], "k": 2},
                ],
            }
        ],
        command=lambda c: {
            "update": c,
            "updates": [
                {
                    "q": {"_id": 1},
                    "u": {"$set": {"xs.$[i].b.$[k].c": 5, "xs.$[j].b.$[k].c": 6}},
                    "arrayFilters": [
                        {"i.k": {"$gte": 1}},
                        {"j.k": {"$gte": 1}},
                        {"k.c": {"$exists": True}},
                    ],
                }
            ],
        },
        error_code=CONFLICTING_UPDATE_OPERATORS_ERROR,
        msg=("Should reject nested identifiers that write one field of the same " "element"),
    ),
    PositionalFilteredOptionFormsCase(
        "nested_identifiers_same_field_no_conflict_when_disjoint",
        docs=[
            {
                "_id": 1,
                "xs": [
                    {"b": [{"c": 1, "d": 1}, {"c": 2, "d": 2}], "k": 1},
                    {"b": [{"c": 3, "d": 3}], "k": 2},
                ],
            }
        ],
        command=lambda c: {
            "update": c,
            "updates": [
                {
                    "q": {"_id": 1},
                    "u": {"$set": {"xs.$[i].b.$[k].c": 5, "xs.$[j].b.$[k].c": 6}},
                    "arrayFilters": [{"i.k": 1}, {"j.k": 2}, {"k.c": {"$exists": True}}],
                }
            ],
        },
        check=lambda c: {"find": c, "filter": {}, "sort": {"_id": 1}},
        expected=[
            {
                "_id": 1,
                "xs": [
                    {"b": [{"c": 5, "d": 1}, {"c": 5, "d": 2}], "k": 1},
                    {"b": [{"c": 6, "d": 3}], "k": 2},
                ],
            }
        ],
        msg=("Should apply nested identifiers that write one field of different " "elements"),
    ),
    PositionalFilteredOptionFormsCase(
        "nested_identifiers_conflict_when_inner_sets_intersect",
        docs=[
            {
                "_id": 1,
                "xs": [
                    {"b": [{"c": 1, "d": 1}, {"c": 2, "d": 2}], "k": 1},
                    {"b": [{"c": 3, "d": 3}], "k": 2},
                ],
            }
        ],
        command=lambda c: {
            "update": c,
            "updates": [
                {
                    "q": {"_id": 1},
                    "u": {"$set": {"xs.$[i].b.$[k].c": 5, "xs.$[j].b.$[m].c": 6}},
                    "arrayFilters": [{"i.k": 1}, {"j.k": 1}, {"k.c": 1}, {"m.c": 1}],
                }
            ],
        },
        error_code=CONFLICTING_UPDATE_OPERATORS_ERROR,
        msg=("Should reject nested identifiers whose inner selections reach the same " "element"),
    ),
]


@pytest.mark.parametrize("test", pytest_params(TESTS))
def test_positional_filtered_option_forms(collection, test):
    """arrayFilters accepts and rejects these option shapes in update and findAndModify."""
    if test.docs:
        collection.insert_many(test.docs)
    for step in test.steps:
        execute_command(collection, step(collection.name))
    result = execute_command(collection, test.command(collection.name))
    if test.check and test.error_code is None:
        result = execute_command(collection, test.check(collection.name))
    assertResult(
        result,
        expected=test.expected,
        error_code=test.error_code,
        msg=test.msg,
        raw_res=test.raw,
        properties=test.props,
        transform=test.post,
    )
