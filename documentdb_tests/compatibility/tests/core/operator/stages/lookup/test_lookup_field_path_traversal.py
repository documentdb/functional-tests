"""Tests for $lookup field path traversal in localField and foreignField.

Covers dotted paths through nested documents and arrays on each side, arrays of documents
and nested arrays on the foreign side with and without an index on the foreign path, null
against foreign arrays that lack the path, and self-joins through arrays of documents.
"""

from __future__ import annotations

import datetime
import uuid

import pytest
from bson import Binary, DBRef, MaxKey, MinKey, ObjectId, Regex, Timestamp
from pymongo import IndexModel

from documentdb_tests.compatibility.tests.core.operator.stages.lookup.utils.lookup_common import (
    FOREIGN,
    LookupTestCase,
    build_lookup_command,
    setup_lookup,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_constants import FLOAT_INFINITY, FLOAT_NAN

# Property [Field Path Traversal]: dot-notation in localField and
# foreignField traverses nested documents and arrays.
LOOKUP_FIELD_PATH_TRAVERSAL_TESTS: list[LookupTestCase] = [
    LookupTestCase(
        "dot_notation_traverses_nested_documents",
        docs=[
            {"_id": 1, "nested": {"val": "a"}},
            {"_id": 2, "nested": {"val": "b"}},
        ],
        foreign_docs=[
            {"_id": 10, "deep": {"val": "a"}},
            {"_id": 11, "deep": {"val": "b"}},
        ],
        pipeline=[
            {
                "$lookup": {
                    "from": FOREIGN,
                    "localField": "nested.val",
                    "foreignField": "deep.val",
                    "as": "joined",
                }
            }
        ],
        expected=[
            {
                "_id": 1,
                "nested": {"val": "a"},
                "joined": [{"_id": 10, "deep": {"val": "a"}}],
            },
            {
                "_id": 2,
                "nested": {"val": "b"},
                "joined": [{"_id": 11, "deep": {"val": "b"}}],
            },
        ],
        msg=(
            "$lookup should traverse nested documents via dot-notation"
            " in both localField and foreignField"
        ),
    ),
    LookupTestCase(
        "array_traversal_extracts_field_from_each_element",
        docs=[
            {"_id": 1, "arr": [{"val": "a"}, {"val": "b"}]},
        ],
        foreign_docs=[
            {"_id": 10, "ff": "a"},
            {"_id": 11, "ff": "b"},
            {"_id": 12, "ff": "c"},
        ],
        pipeline=[
            {
                "$lookup": {
                    "from": FOREIGN,
                    "localField": "arr.val",
                    "foreignField": "ff",
                    "as": "joined",
                }
            }
        ],
        expected=[
            {
                "_id": 1,
                "arr": [{"val": "a"}, {"val": "b"}],
                "joined": [
                    {"_id": 10, "ff": "a"},
                    {"_id": 11, "ff": "b"},
                ],
            },
        ],
        msg=(
            "$lookup should extract the specified field from each element"
            " of an intermediate array when traversing with dot-notation"
        ),
    ),
    LookupTestCase(
        "numeric_path_component_indexes_into_array",
        docs=[{"_id": 1, "arr": ["x", "y", "z"]}],
        foreign_docs=[
            {"_id": 10, "ff": "x"},
            {"_id": 11, "ff": "y"},
        ],
        pipeline=[
            {
                "$lookup": {
                    "from": FOREIGN,
                    "localField": "arr.0",
                    "foreignField": "ff",
                    "as": "joined",
                }
            }
        ],
        expected=[
            {
                "_id": 1,
                "arr": ["x", "y", "z"],
                "joined": [{"_id": 10, "ff": "x"}],
            },
        ],
        msg=(
            "$lookup should use numeric path components to index into"
            ' arrays (e.g., "arr.0" accesses the first element)'
        ),
    ),
    LookupTestCase(
        "out_of_bounds_numeric_index_local_resolves_to_missing",
        docs=[{"_id": 1, "arr": ["x", "y"]}],
        foreign_docs=[
            {"_id": 10, "ff": None},
            {"_id": 11},
        ],
        pipeline=[
            {
                "$lookup": {
                    "from": FOREIGN,
                    "localField": "arr.99",
                    "foreignField": "ff",
                    "as": "joined",
                }
            }
        ],
        expected=[
            {
                "_id": 1,
                "arr": ["x", "y"],
                "joined": [
                    {"_id": 10, "ff": None},
                    {"_id": 11},
                ],
            },
        ],
        msg=(
            "$lookup should resolve out-of-bounds numeric index in"
            " localField to missing, matching null/missing foreign"
        ),
    ),
    LookupTestCase(
        "negative_numeric_index_local_resolves_to_missing",
        docs=[{"_id": 1, "arr": ["x", "y"]}],
        foreign_docs=[
            {"_id": 10, "ff": None},
            {"_id": 11},
        ],
        pipeline=[
            {
                "$lookup": {
                    "from": FOREIGN,
                    "localField": "arr.-1",
                    "foreignField": "ff",
                    "as": "joined",
                }
            }
        ],
        expected=[
            {
                "_id": 1,
                "arr": ["x", "y"],
                "joined": [
                    {"_id": 10, "ff": None},
                    {"_id": 11},
                ],
            },
        ],
        msg=(
            "$lookup should resolve negative numeric index in localField"
            " to missing, matching null/missing foreign"
        ),
    ),
    LookupTestCase(
        "unicode_and_special_characters_in_field_paths",
        docs=[{"_id": 1, "données": {"café": "a"}}],
        foreign_docs=[{"_id": 10, "ff": "a"}],
        pipeline=[
            {
                "$lookup": {
                    "from": FOREIGN,
                    "localField": "données.café",
                    "foreignField": "ff",
                    "as": "joined",
                }
            }
        ],
        expected=[
            {
                "_id": 1,
                "données": {"café": "a"},
                "joined": [{"_id": 10, "ff": "a"}],
            },
        ],
        msg="$lookup should accept Unicode characters in field paths",
    ),
    LookupTestCase(
        "space_in_field_path",
        docs=[{"_id": 1, "a b": "x"}],
        foreign_docs=[{"_id": 10, "ff": "x"}],
        pipeline=[
            {
                "$lookup": {
                    "from": FOREIGN,
                    "localField": "a b",
                    "foreignField": "ff",
                    "as": "joined",
                }
            }
        ],
        expected=[
            {
                "_id": 1,
                "a b": "x",
                "joined": [{"_id": 10, "ff": "x"}],
            },
        ],
        msg="$lookup should accept spaces in field paths",
    ),
    LookupTestCase(
        "dollar_sign_in_middle_of_field_path",
        docs=[{"_id": 1, "a$b": "x"}],
        foreign_docs=[{"_id": 10, "ff": "x"}],
        pipeline=[
            {
                "$lookup": {
                    "from": FOREIGN,
                    "localField": "a$b",
                    "foreignField": "ff",
                    "as": "joined",
                }
            }
        ],
        expected=[
            {
                "_id": 1,
                "a$b": "x",
                "joined": [{"_id": 10, "ff": "x"}],
            },
        ],
        msg="$lookup should accept dollar signs in middle positions of field paths",
    ),
    LookupTestCase(
        "dollar_sign_at_end_of_field_path",
        docs=[{"_id": 1, "ab$": "x"}],
        foreign_docs=[{"_id": 10, "ff": "x"}],
        pipeline=[
            {
                "$lookup": {
                    "from": FOREIGN,
                    "localField": "ab$",
                    "foreignField": "ff",
                    "as": "joined",
                }
            }
        ],
        expected=[
            {
                "_id": 1,
                "ab$": "x",
                "joined": [{"_id": 10, "ff": "x"}],
            },
        ],
        msg="$lookup should accept dollar signs at end positions of field paths",
    ),
    LookupTestCase(
        "control_character_in_field_path",
        docs=[{"_id": 1, "a\x01b": "x"}],
        foreign_docs=[{"_id": 10, "ff": "x"}],
        pipeline=[
            {
                "$lookup": {
                    "from": FOREIGN,
                    "localField": "a\x01b",
                    "foreignField": "ff",
                    "as": "joined",
                }
            }
        ],
        expected=[
            {
                "_id": 1,
                "a\x01b": "x",
                "joined": [{"_id": 10, "ff": "x"}],
            },
        ],
        msg="$lookup should accept control characters in field paths",
    ),
    LookupTestCase(
        "dbref_field_names_accepted",
        docs=[
            {"_id": 1, "ref": DBRef("mycoll", "abc", "mydb")},
        ],
        foreign_docs=[
            {"_id": 10, "ff": "mydb"},
            {"_id": 11, "ff": "other"},
        ],
        pipeline=[
            {
                "$lookup": {
                    "from": FOREIGN,
                    "localField": "ref.$db",
                    "foreignField": "ff",
                    "as": "joined",
                }
            }
        ],
        expected=[
            {
                "_id": 1,
                "ref": DBRef("mycoll", "abc", "mydb"),
                "joined": [{"_id": 10, "ff": "mydb"}],
            },
        ],
        msg=(
            "$lookup should accept DBRef field names ($db, $ref, $id)"
            " as $-prefixed path components"
        ),
    ),
    LookupTestCase(
        "foreign_array_of_documents_matches_any_element",
        ignore_order_in=["joined"],
        docs=[{"_id": 1, "k": 2}, {"_id": 2, "k": 9}, {"_id": 3, "k": [1, 3]}],
        foreign_docs=[
            {"_id": 10, "arr": [{"k": 1}, {"k": 2}]},
            {"_id": 11, "arr": [{"k": 3}]},
            {"_id": 12, "arr": []},
            {"_id": 13, "arr": {"k": 2}},
        ],
        pipeline=[
            {
                "$lookup": {
                    "from": FOREIGN,
                    "localField": "k",
                    "foreignField": "arr.k",
                    "as": "joined",
                }
            }
        ],
        expected=[
            {
                "_id": 1,
                "k": 2,
                "joined": [{"_id": 10, "arr": [{"k": 1}, {"k": 2}]}, {"_id": 13, "arr": {"k": 2}}],
            },
            {"_id": 2, "k": 9, "joined": []},
            {
                "_id": 3,
                "k": [1, 3],
                "joined": [
                    {"_id": 10, "arr": [{"k": 1}, {"k": 2}]},
                    {"_id": 11, "arr": [{"k": 3}]},
                ],
            },
        ],
        msg=(
            "$lookup should match a foreign path through an array of documents when any"
            " element's field equals the local value or any element of a local array"
        ),
    ),
    LookupTestCase(
        "foreign_array_of_documents_indexed_matches_any_element",
        ignore_order_in=["joined"],
        docs=[{"_id": 1, "k": 2}, {"_id": 2, "k": 9}, {"_id": 3, "k": [1, 3]}],
        foreign_docs=[
            {"_id": 10, "arr": [{"k": 1}, {"k": 2}]},
            {"_id": 11, "arr": [{"k": 3}]},
            {"_id": 12, "arr": []},
            {"_id": 13, "arr": {"k": 2}},
        ],
        foreign_indexes=[IndexModel("arr.k")],
        pipeline=[
            {
                "$lookup": {
                    "from": FOREIGN,
                    "localField": "k",
                    "foreignField": "arr.k",
                    "as": "joined",
                }
            }
        ],
        expected=[
            {
                "_id": 1,
                "k": 2,
                "joined": [{"_id": 10, "arr": [{"k": 1}, {"k": 2}]}, {"_id": 13, "arr": {"k": 2}}],
            },
            {"_id": 2, "k": 9, "joined": []},
            {
                "_id": 3,
                "k": [1, 3],
                "joined": [
                    {"_id": 10, "arr": [{"k": 1}, {"k": 2}]},
                    {"_id": 11, "arr": [{"k": 3}]},
                ],
            },
        ],
        msg=(
            "$lookup should match an indexed foreign path through an array of documents"
            " when any element's field equals the local value"
        ),
    ),
    LookupTestCase(
        "foreign_nested_arrays_of_documents_indexed",
        ignore_order_in=["joined"],
        docs=[
            {"_id": 1, "p": [{"q": 5}, {"q": [6]}]},
            {"_id": 2, "p": {"q": 7}},
            {"_id": 3, "p": [8]},
        ],
        foreign_docs=[
            {"_id": 10, "r": [{"s": 5}, {"s": [6, 9]}]},
            {"_id": 11, "r": [{"s": [[6]]}]},
            {"_id": 12, "r": [8, {"s": 7}]},
            {"_id": 13, "r": {"s": None}},
            {"_id": 14, "other": 1},
        ],
        foreign_indexes=[IndexModel("r.s")],
        pipeline=[
            {
                "$lookup": {
                    "from": FOREIGN,
                    "localField": "p.q",
                    "foreignField": "r.s",
                    "as": "joined",
                }
            }
        ],
        expected=[
            {
                "_id": 1,
                "p": [{"q": 5}, {"q": [6]}],
                "joined": [{"_id": 10, "r": [{"s": 5}, {"s": [6, 9]}]}],
            },
            {"_id": 2, "p": {"q": 7}, "joined": [{"_id": 12, "r": [8, {"s": 7}]}]},
            {
                "_id": 3,
                "p": [8],
                "joined": [{"_id": 13, "r": {"s": None}}, {"_id": 14, "other": 1}],
            },
        ],
        msg=(
            "$lookup should match values inside arrays of documents on both sides of an"
            " indexed path, not an array nested in an array, and match a local path that"
            " resolves to nothing against foreign null or missing"
        ),
    ),
    LookupTestCase(
        "null_local_against_foreign_arrays_without_path_indexed",
        ignore_order_in=["joined"],
        docs=[{"_id": 1, "k": None}],
        foreign_docs=[
            {"_id": 10, "r": [3, 4]},
            {"_id": 11, "r": [3, {"s": []}]},
            {"_id": 12, "r": [{"t": 1}]},
            {"_id": 13, "r": [{"t": 1}, {"s": 2}]},
        ],
        foreign_indexes=[IndexModel("r.s")],
        pipeline=[
            {
                "$lookup": {
                    "from": FOREIGN,
                    "localField": "k",
                    "foreignField": "r.s",
                    "as": "joined",
                }
            }
        ],
        expected=[
            {
                "_id": 1,
                "k": None,
                "joined": [
                    {"_id": 12, "r": [{"t": 1}]},
                    {"_id": 13, "r": [{"t": 1}, {"s": 2}]},
                ],
            },
        ],
        msg=(
            "$lookup should match a null local value against foreign arrays holding a"
            " document without the indexed path, not arrays of scalars only or an empty array"
        ),
    ),
    LookupTestCase(
        "three_level_foreign_path_through_arrays_indexed",
        ignore_order_in=["joined"],
        docs=[{"_id": 1, "k": 4}, {"_id": 2, "k": 5}],
        foreign_docs=[
            {"_id": 10, "r": [{"s": [{"t": 4}]}]},
            {"_id": 11, "r": [{"s": [{"t": 5}, {"t": 4}]}]},
            {"_id": 12, "r": [{"s": {"t": 6}}]},
        ],
        foreign_indexes=[IndexModel("r.s.t")],
        pipeline=[
            {
                "$lookup": {
                    "from": FOREIGN,
                    "localField": "k",
                    "foreignField": "r.s.t",
                    "as": "joined",
                }
            }
        ],
        expected=[
            {
                "_id": 1,
                "k": 4,
                "joined": [
                    {"_id": 10, "r": [{"s": [{"t": 4}]}]},
                    {"_id": 11, "r": [{"s": [{"t": 5}, {"t": 4}]}]},
                ],
            },
            {"_id": 2, "k": 5, "joined": [{"_id": 11, "r": [{"s": [{"t": 5}, {"t": 4}]}]}]},
        ],
        msg=(
            "$lookup should match an indexed three-level foreign path through two levels"
            " of arrays of documents"
        ),
    ),
]


@pytest.mark.aggregate
@pytest.mark.parametrize("test_case", pytest_params(LOOKUP_FIELD_PATH_TRAVERSAL_TESTS))
def test_lookup_field_path_traversal(collection, test_case: LookupTestCase):
    """Test $lookup field path traversal."""
    with setup_lookup(collection, test_case) as foreign_name:
        command = build_lookup_command(collection, test_case, foreign_name)
        result = execute_command(collection, command)
        assertResult(
            result,
            expected=test_case.expected,
            error_code=test_case.error_code,
            msg=test_case.msg,
            ignore_order_in=test_case.ignore_order_in,
        )


_SELF_JOIN_ARRAY_DOCS = [
    {"_id": 1, "a": [{"c": 1, "d": 1}, {"c": 2, "d": 2}]},
    {"_id": 2, "a": [{"c": 1, "d": 1}, {"c": 2, "d": 2}]},
    {"_id": 3, "a": [{"c": 4, "d": 1}, {"c": 5, "d": 21}]},
]

_SELF_JOIN_REGEX_DOCS = [
    {"_id": 1, "a": [{"c": Regex("^ab")}, {"c": Regex("^cd")}]},
    {"_id": 2, "a": [{"c": Regex("^cd")}, {"c": Regex("^ef")}]},
    {"_id": 3, "a": [{"c": Regex("^cd", "m")}, {"c": "^cd"}]},
]

# Documents 1-2, 3-4, 5-6 and 7-8 share a join key; document 9 has a key of its own.
_PAYLOADS = [
    MinKey(),
    FLOAT_NAN,
    FLOAT_INFINITY,
    MaxKey(),
    datetime.datetime(2021, 3, 4, 5, 6, 7, tzinfo=datetime.timezone.utc),
    ObjectId("65f0a1b2c3d4e5f601234567"),
    Timestamp(1700000000, 3),
    "payload text",
    Binary(uuid.UUID("12345678-9abc-4def-8123-456789abcdef").bytes, 4),
]
_SELF_JOIN_PAYLOAD_DOCS = [
    {"_id": i, "p": p, "a": [{"c": (i + 1) // 2, "d": 1}, {"c": (i + 1) // 2 + 100, "d": 2}]}
    for i, p in enumerate(_PAYLOADS, start=1)
]


def _self_join_pipeline(path: str) -> list[dict]:
    return [
        {"$lookup": {"from": FOREIGN, "localField": path, "foreignField": path, "as": "joined"}}
    ]


def _joined(docs: list[dict], groups: list[list[int]]) -> list[dict]:
    """Each document of docs with the documents whose _id is in its group as "joined"."""
    by_id = {d["_id"]: d for d in docs}
    out = []
    for group in groups:
        for i in group:
            out.append({**by_id[i], "joined": [by_id[j] for j in group]})
    return sorted(out, key=lambda d: d["_id"])


# Property [Field Path Traversal]: a self-join on a path through arrays of
# documents joins each document with every document that shares an element value.
LOOKUP_SELF_JOIN_PATH_TESTS: list[LookupTestCase] = [
    LookupTestCase(
        "self_join_through_arrays_of_documents_indexed",
        ignore_doc_order=True,
        ignore_order_in=["joined"],
        docs=_SELF_JOIN_ARRAY_DOCS,
        indexes=[IndexModel("a.c")],
        pipeline=_self_join_pipeline("a.c"),
        expected=_joined(_SELF_JOIN_ARRAY_DOCS, [[1, 2], [3]]),
        msg=(
            "$lookup self-join on an indexed path through arrays of documents should join"
            " documents that share an element value"
        ),
    ),
    LookupTestCase(
        "self_join_through_arrays_regex_keys_indexed",
        ignore_doc_order=True,
        ignore_order_in=["joined"],
        docs=_SELF_JOIN_REGEX_DOCS,
        indexes=[IndexModel("a.c")],
        pipeline=_self_join_pipeline("a.c"),
        expected=_joined(_SELF_JOIN_REGEX_DOCS, [[1, 2], [3]]),
        msg=(
            "$lookup self-join on regex values should match a regex only against the same"
            " pattern with the same flags, not a string holding the pattern"
        ),
    ),
    LookupTestCase(
        "self_join_through_arrays_carries_payload_of_each_type",
        ignore_doc_order=True,
        ignore_order_in=["joined"],
        docs=_SELF_JOIN_PAYLOAD_DOCS,
        pipeline=_self_join_pipeline("a.c"),
        expected=_joined(_SELF_JOIN_PAYLOAD_DOCS, [[1, 2], [3, 4], [5, 6], [7, 8], [9]]),
        msg=(
            "$lookup self-join through arrays of documents should return every outer and"
            " joined document unchanged, whatever the type of their other fields"
        ),
    ),
]


@pytest.mark.aggregate
@pytest.mark.parametrize("test_case", pytest_params(LOOKUP_SELF_JOIN_PATH_TESTS))
def test_lookup_field_path_traversal_self_join(collection, test_case: LookupTestCase):
    """Test $lookup self-joins on paths through arrays of documents."""
    collection.database.create_collection(collection.name)
    collection.insert_many(test_case.docs)
    if test_case.indexes:
        collection.create_indexes(test_case.indexes)
    command = build_lookup_command(collection, test_case, collection.name)
    result = execute_command(collection, command)
    assertResult(
        result,
        expected=test_case.expected,
        msg=test_case.msg,
        ignore_doc_order=test_case.ignore_doc_order,
        ignore_order_in=test_case.ignore_order_in,
        nan=True,
    )
