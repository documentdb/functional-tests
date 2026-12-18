"""Tests for findAndModify fields with a positional $ projection.

Covers each return mode: the pre-image, the removed document, the post-image (rejected), an
upsert that inserts, and a query that matches no array element.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import pytest
from pymongo import IndexModel

from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import (
    BAD_VALUE_ERROR,
    POSITIONAL_ARRAY_CONDITION_ERROR,
    POSITIONAL_MIDDLE_OF_PATH_ERROR,
)
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_case import BaseTestCase


@dataclass(frozen=True)
class CommandTestCase(BaseTestCase):
    """A findAndModify command run on a collection with the given documents and indexes."""

    docs: list[dict[str, Any]] | None = None
    indexes: list[IndexModel] | None = None
    command: dict[str, Any] = field(default_factory=dict)


DOCS_1: list[dict[str, Any]] = [
    {"_id": 1, "nums": [3, 6, 9], "arr": [{"n": "a", "q": 1}, {"n": "b", "q": 2}], "c": 0},
    {"_id": 2, "nums": [1, 2], "arr": [{"n": "c", "q": 5}], "c": 0},
]

# Property [Positional Projection]: fields with a positional $ returns only the array element the
# query matched, from the document before the change or the removed document.
FIND_AND_MODIFY_POSITIONAL_TESTS_0: list[CommandTestCase] = [
    CommandTestCase(
        "update_return_pre_image_element",
        docs=DOCS_1,
        command={
            "query": {"nums": {"$gt": 4}},
            "sort": {"_id": 1},
            "update": {"$inc": {"c": 1}},
            "fields": {"nums.$": 1},
        },
        expected={"value": {"_id": 1, "nums": [6]}},
        msg="Should return only the first matching element of the pre-image",
    ),
    CommandTestCase(
        "remove_returns_element",
        docs=DOCS_1,
        command={"query": {"nums": 2}, "remove": True, "fields": {"nums.$": 1}},
        expected={"value": {"_id": 2, "nums": [2]}},
        msg="Should return the matched element of the removed document",
    ),
    CommandTestCase(
        "subdocument_array_element",
        docs=DOCS_1,
        command={"query": {"arr.n": "b"}, "update": {"$inc": {"c": 1}}, "fields": {"arr.$": 1}},
        expected={"value": {"_id": 1, "arr": [{"n": "b", "q": 2}]}},
        msg="Should return the matched subdocument",
    ),
    CommandTestCase(
        "exclude_id_with_positional",
        docs=DOCS_1,
        command={
            "query": {"nums": {"$gte": 5}},
            "update": {"$inc": {"c": 1}},
            "fields": {"_id": 0, "nums.$": 1},
        },
        expected={"value": {"nums": [6]}},
        msg="Should return only the matched element when _id is excluded",
    ),
    CommandTestCase(
        "positional_with_inclusion",
        docs=DOCS_1,
        command={
            "query": {"nums": 9},
            "update": {"$inc": {"c": 1}},
            "fields": {"nums.$": 1, "c": 1},
        },
        expected={"value": {"_id": 1, "nums": [9], "c": 0}},
        msg="Should return the matched element and the included field of the pre-image",
    ),
    CommandTestCase(
        "replacement_update",
        docs=DOCS_1,
        command={"query": {"nums": 9}, "update": {"nums": [7, 8], "c": 5}, "fields": {"nums.$": 1}},
        expected={"value": {"_id": 1, "nums": [9]}},
        msg="Should return the pre-image element for a replacement update",
    ),
    CommandTestCase(
        "upsert_insert_returns_null",
        docs=DOCS_1,
        command={
            "query": {"_id": 9, "nums": 4},
            "update": {"$set": {"c": 1}},
            "upsert": True,
            "fields": {"nums.$": 1},
        },
        expected={"value": None},
        msg="Should return a null value when the upsert inserts",
    ),
    CommandTestCase(
        "subdocument_element_remove",
        docs=DOCS_1,
        command={"query": {"arr.n": "c"}, "remove": True, "fields": {"arr.$": 1}},
        expected={"value": {"_id": 2, "arr": [{"n": "c", "q": 5}]}},
        msg="Should return the matched subdocument of the removed document",
    ),
    CommandTestCase(
        "elemMatch_query_positional_remove",
        docs=DOCS_1,
        command={
            "query": {"arr": {"$elemMatch": {"n": "b", "q": {"$gt": 1}}}},
            "remove": True,
            "fields": {"_id": 0, "arr.$": 1},
        },
        expected={"value": {"arr": [{"n": "b", "q": 2}]}},
        msg="Should return the element the $elemMatch matched in the removed document",
    ),
    CommandTestCase(
        "elemMatch_query_positional_update",
        docs=DOCS_1,
        command={
            "query": {"arr": {"$elemMatch": {"n": "b", "q": {"$gt": 1}}}},
            "update": {"$inc": {"c": 1}},
            "fields": {"arr.$": 1},
        },
        expected={"value": {"_id": 1, "arr": [{"n": "b", "q": 2}]}},
        msg="Should return the element the $elemMatch matched in the pre-image",
    ),
]

# Property [Positional Projection Errors]: a positional projection is rejected with the post-
# image, in the middle of a path, and when the query matches no array element.
FIND_AND_MODIFY_POSITIONAL_TESTS_1: list[CommandTestCase] = [
    CommandTestCase(
        "new_true_rejected",
        docs=DOCS_1,
        command={
            "query": {"nums": {"$gt": 4}},
            "update": {"$inc": {"c": 1}},
            "new": True,
            "fields": {"nums.$": 1},
        },
        error_code=BAD_VALUE_ERROR,
        msg="Should reject a positional projection of the post-image with error 2",
    ),
    CommandTestCase(
        "no_matching_element_error",
        docs=DOCS_1,
        command={"query": {"_id": 1}, "update": {"$inc": {"c": 1}}, "fields": {"nums.$": 1}},
        error_code=POSITIONAL_ARRAY_CONDITION_ERROR,
        msg="Should reject a positional projection with no matched element with error 51246",
    ),
    CommandTestCase(
        "positional_mid_path_rejected",
        docs=DOCS_1,
        command={"query": {"arr.n": "b"}, "update": {"$inc": {"c": 1}}, "fields": {"arr.$.q": 1}},
        error_code=POSITIONAL_MIDDLE_OF_PATH_ERROR,
        msg="Should reject a positional operator in the middle of a path with error 31394",
    ),
]


FIND_AND_MODIFY_POSITIONAL_TESTS = (
    FIND_AND_MODIFY_POSITIONAL_TESTS_0 + FIND_AND_MODIFY_POSITIONAL_TESTS_1
)


@pytest.mark.parametrize("test_case", pytest_params(FIND_AND_MODIFY_POSITIONAL_TESTS))
def test_findAndModify_positional_projection(collection, test_case: CommandTestCase):
    """Test findAndModify fields with a positional projection."""
    collection.database.create_collection(collection.name)
    if test_case.docs:
        collection.insert_many(test_case.docs)
    if test_case.indexes:
        collection.create_indexes(test_case.indexes)
    result = execute_command(collection, {"findAndModify": collection.name, **test_case.command})
    assertResult(
        result,
        expected=test_case.expected,
        error_code=test_case.error_code,
        partial=test_case.error_code is None,
        properties=False,
        msg=test_case.msg,
    )
