"""Tests for createIndexes over a collection holding a large string value with no repeats."""

import hashlib

import pytest

from documentdb_tests.compatibility.tests.core.indexes.commands.utils.index_test_case import (
    IndexTestCase,
    index_created_response,
)
from documentdb_tests.framework.assertions import assertSuccessPartial
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

pytestmark = pytest.mark.index


def _non_repeating_hex(length: int) -> str:
    """Return a deterministic hex string of the given length built from chained SHA-256 digests."""
    out, digest = "", b"index-key-size"
    while len(out) < length:
        digest = hashlib.sha256(digest).digest()
        out += digest.hex()
    return out[:length]


# 4000 characters of hex that do not repeat, so the value does not shrink when stored compressed.
LARGE_STRING = _non_repeating_hex(4000)

LARGE_STRING_DOCS = (
    {"_id": 1, "a": LARGE_STRING, "b": 1},
    {"_id": 2, "a": "short", "b": 2},
)

# Property [Large Key Values]: an index over a field holding a 4000
# character string with no repeats builds, whatever the index shape or name length.
KEY_SIZE_TESTS: list[IndexTestCase] = [
    IndexTestCase(
        id="large_value_single_field_index_built",
        doc=LARGE_STRING_DOCS,
        indexes=({"key": {"a": 1}, "name": "a_1"},),
        msg="A single-field index over a 4000 character value should be built",
    ),
    IndexTestCase(
        id="large_value_unique_index_built",
        doc=LARGE_STRING_DOCS,
        indexes=({"key": {"a": 1}, "name": "a_1", "unique": True},),
        msg="A unique index over a 4000 character value should be built",
    ),
    IndexTestCase(
        id="large_value_compound_index_built",
        doc=LARGE_STRING_DOCS,
        indexes=({"key": {"a": 1, "b": 1}, "name": "a_1_b_1"},),
        msg="A compound index over a 4000 character value should be built",
    ),
    IndexTestCase(
        id="large_value_with_hundred_char_index_name_built",
        doc=LARGE_STRING_DOCS,
        indexes=({"key": {"a": 1}, "name": "n" * 100},),
        msg="An index with a 100 character name over a 4000 character value should be built",
    ),
]


@pytest.mark.parametrize("test", pytest_params(KEY_SIZE_TESTS))
def test_createIndexes_key_size(collection, test):
    """Test createIndexes over a collection holding a large string value with no repeats."""
    collection.insert_many(list(test.doc))
    result = execute_command(
        collection,
        {"createIndexes": collection.name, "indexes": list(test.indexes)},
    )
    assertSuccessPartial(result, index_created_response(), test.msg)
