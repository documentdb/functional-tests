"""Tests for update change stream events on a document holding a large field.

Covers the event shape of updateDescription when the updated document holds a
large, poorly compressible field.
"""

from __future__ import annotations

import base64
import hashlib
from dataclasses import dataclass
from typing import Any

import pytest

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

TEXT_LENGTH = 65536


def _large_text(seed: str) -> str:
    """Return deterministic text of TEXT_LENGTH characters that does not compress."""
    raw = hashlib.shake_256(seed.encode()).digest(TEXT_LENGTH * 3 // 4 + 3)
    return base64.b64encode(raw).decode()[:TEXT_LENGTH]


ORIGINAL_TEXT = _large_text("original")
REPLACEMENT_TEXT = _large_text("replacement")


@dataclass(frozen=True)
class LargeDocumentUpdateTestCase(BaseTestCase):
    """An update operator document and the updatedFields the event must report."""

    update: Any = None


# Property [Large Document Update]: an update of a document holding a large
# field reports only the fields the update changed.
LARGE_DOCUMENT_UPDATE_TESTS = [
    LargeDocumentUpdateTestCase(
        "inc_small_field_of_large_document",
        update={"$inc": {"n": 1}},
        expected={"n": 1},
        msg="Should report only the incremented field, not the large field",
    ),
    LargeDocumentUpdateTestCase(
        "set_large_field_of_large_document",
        update={"$set": {"big": REPLACEMENT_TEXT}},
        expected={"big": REPLACEMENT_TEXT},
        msg="Should report the replaced large field",
    ),
]


@pytest.mark.parametrize("test", pytest_params(LARGE_DOCUMENT_UPDATE_TESTS))
def test_update_large_document(collection, test):
    """Report only the changed fields when the document holds a large field."""
    collection.insert_one({"_id": 1, "big": ORIGINAL_TEXT, "n": 0})

    with open_change_stream(collection) as stream:
        execute_command(
            collection,
            {
                "update": collection.name,
                "updates": [{"q": {"_id": 1}, "u": test.update}],
            },
        )
        events = collect_until_marker(stream, collection)

    updates = [event for event in events if event.get("operationType") == "update"]
    description = updates[0]["updateDescription"] if updates else {}
    result = {
        "updateEvents": updates,
        "updatedFields": description.get("updatedFields"),
        "removedFields": description.get("removedFields"),
    }

    assertProperties(
        result,
        {
            "updateEvents": Len(1),
            "updatedFields": Eq(test.expected),
            "removedFields": Eq([]),
        },
        msg=test.msg,
        raw_res=True,
    )
