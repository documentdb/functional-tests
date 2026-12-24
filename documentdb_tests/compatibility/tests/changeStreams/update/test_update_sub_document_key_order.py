"""Tests for update change stream events after a sub-document replacement.

Covers the event shape of updateDescription (a `$set` of a sub-document whose
keys change position is reported as the whole new sub-document) and the
fidelity of that payload (key order and values). Other event axes are covered
by the update smoke test and the shared change stream tests.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import pytest
from bson import SON

from documentdb_tests.compatibility.tests.changeStreams.utils.change_stream import (
    collect_until_marker,
    open_change_stream,
)
from documentdb_tests.framework.assertions import assertProperties
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.property_checks import Eq, Len
from documentdb_tests.framework.test_case import BaseTestCase

pytestmark = [
    pytest.mark.requires(change_streams=True),
    pytest.mark.aggregate,
]


@dataclass(frozen=True)
class SubDocumentUpdateTestCase(BaseTestCase):
    """A stored document, one `$set`, and the updatedFields the event must report."""

    stored: Any = None
    set_fields: Any = None
    updated_path: str = ""
    expected_key_order: tuple = ()


# Property [Sub-Document Replacement]: a `$set` that replaces a sub-document
# whose keys change position reports the whole new sub-document under its path.
SUB_DOCUMENT_REPLACEMENT_TESTS = [
    SubDocumentUpdateTestCase(
        "set_same_keys_reversed",
        stored=SON([("_id", 1), ("o", SON([("a", 1), ("b", 2)])), ("z", 0)]),
        set_fields=SON([("o", SON([("b", 2), ("a", 1)]))]),
        updated_path="o",
        expected_key_order=("b", "a"),
        expected={"o": {"b": 2, "a": 1}},
        msg="Should report the whole sub-document when its keys are reversed",
    ),
    SubDocumentUpdateTestCase(
        "set_new_key_before_existing",
        stored=SON([("_id", 1), ("o", SON([("a", 1), ("b", 2)])), ("z", 0)]),
        set_fields=SON([("o", SON([("a", 1), ("x", 9), ("b", 2)]))]),
        updated_path="o",
        expected_key_order=("a", "x", "b"),
        expected={"o": {"a": 1, "x": 9, "b": 2}},
        msg="Should report the whole sub-document when a new key precedes an existing key",
    ),
    SubDocumentUpdateTestCase(
        "set_nested_keys_reversed",
        stored=SON([("_id", 1), ("o", SON([("p", SON([("a", 1), ("b", 2)])), ("q", 1)]))]),
        set_fields=SON([("o.p", SON([("b", 2), ("a", 1)]))]),
        updated_path="o.p",
        expected_key_order=("b", "a"),
        expected={"o.p": {"b": 2, "a": 1}},
        msg="Should report the whole nested sub-document when its keys are reversed",
    ),
    SubDocumentUpdateTestCase(
        "set_keys_reversed_value_changed",
        stored=SON([("_id", 1), ("o", SON([("a", 1), ("b", 2)])), ("z", 0)]),
        set_fields=SON([("o", SON([("b", 3), ("a", 1)]))]),
        updated_path="o",
        expected_key_order=("b", "a"),
        expected={"o": {"b": 3, "a": 1}},
        msg="Should report the whole sub-document when its keys are reversed and a value changes",
    ),
]


@pytest.mark.parametrize("test", pytest_params(SUB_DOCUMENT_REPLACEMENT_TESTS))
def test_update_sub_document_key_order(collection, test):
    """Report a replaced sub-document whole, in its new key order."""
    collection.insert_one(test.stored)

    with open_change_stream(collection) as stream:
        execute_command(
            collection,
            {
                "update": collection.name,
                "updates": [{"q": {"_id": 1}, "u": {"$set": test.set_fields}}],
            },
        )
        events = collect_until_marker(stream, collection)

    updates = [event for event in events if event.get("operationType") == "update"]
    description = updates[0]["updateDescription"] if updates else {}
    updated = description.get("updatedFields", {})
    replaced = updated.get(test.updated_path, {})
    result = {
        "updateEvents": updates,
        "updatedFields": updated,
        "removedFields": description.get("removedFields"),
        "keyOrder": list(replaced.keys()),
    }

    assertProperties(
        result,
        {
            "updateEvents": Len(1),
            "updatedFields": Eq(test.expected),
            "removedFields": Eq([]),
            "keyOrder": Eq(list(test.expected_key_order)),
        },
        msg=test.msg,
        raw_res=True,
    )
