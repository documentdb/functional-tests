"""Tests for $text on a compound index with scalar keys around the text key.

Covers predicates on the trailing and leading scalar keys next to $text.
"""

import pytest

from documentdb_tests.compatibility.tests.core.indexes.commands.utils.index_test_case import (
    IndexQueryTestCase,
)
from documentdb_tests.framework.assertions import assertSuccess
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

pytestmark = pytest.mark.index

# Property [Text Compound Trailing Fields]
TEXT_TESTS: list[IndexQueryTestCase] = [
    IndexQueryTestCase(
        id="trailing_field_exists_true",
        indexes=({"key": {"cat": 1, "body": "text", "mark": 1}, "name": "text_index"},),
        doc=(
            {"_id": 1, "cat": 4, "body": "quiet harbor"},
            {"_id": 2, "cat": 5, "body": "quiet harbor"},
        ),
        filter={"cat": 4, "$text": {"$search": "harbor"}, "mark": {"$exists": True}},
        expected=[],
        msg="Should match nothing when the trailing field is required but missing",
    ),
    IndexQueryTestCase(
        id="trailing_field_null",
        indexes=({"key": {"cat": 1, "body": "text", "mark": 1}, "name": "text_index"},),
        doc=(
            {"_id": 1, "cat": 4, "body": "quiet harbor"},
            {"_id": 2, "cat": 5, "body": "quiet harbor"},
        ),
        filter={"cat": 4, "$text": {"$search": "harbor"}, "mark": None},
        expected=[{"_id": 1, "cat": 4, "body": "quiet harbor"}],
        msg="Should match a missing trailing field compared with null",
    ),
    IndexQueryTestCase(
        id="trailing_field_exists_false",
        indexes=({"key": {"cat": 1, "body": "text", "mark": 1}, "name": "text_index"},),
        doc=(
            {"_id": 1, "cat": 4, "body": "quiet harbor"},
            {"_id": 2, "cat": 5, "body": "quiet harbor"},
        ),
        filter={"cat": 4, "$text": {"$search": "harbor"}, "mark": {"$exists": False}},
        expected=[{"_id": 1, "cat": 4, "body": "quiet harbor"}],
        msg="Should match a missing trailing field under $exists false",
    ),
    IndexQueryTestCase(
        id="prefix_array_equality",
        indexes=({"key": {"cat": 1, "body": "text", "meta.ver": 1}, "name": "text_index"},),
        doc=(
            {"_id": 1, "cat": 4, "body": "quiet harbor", "meta": {"ver": 2}},
            {"_id": 2, "cat": 5, "body": "quiet harbor", "meta": {"ver": 2}},
        ),
        filter={"cat": [3, 4], "$text": {"$search": "harbor"}},
        expected=[],
        msg="Should match nothing when the prefix value is compared with an array",
    ),
    IndexQueryTestCase(
        id="trailing_elemmatch_on_document",
        indexes=({"key": {"cat": 1, "body": "text", "meta.ver": 1}, "name": "text_index"},),
        doc=(
            {"_id": 1, "cat": 4, "body": "quiet harbor", "meta": {"ver": 2}},
            {"_id": 2, "cat": 5, "body": "quiet harbor", "meta": {"ver": 2}},
        ),
        filter={"cat": 4, "$text": {"$search": "harbor"}, "meta": {"$elemMatch": {"ver": 2}}},
        expected=[],
        msg="Should match nothing for $elemMatch on a field holding a document",
    ),
]


@pytest.mark.parametrize("test", pytest_params(TEXT_TESTS))
def test_text_compound_trailing_fields(collection, test):
    """Verify $text results on a compound text index."""
    execute_command(collection, {"createIndexes": collection.name, "indexes": list(test.indexes)})
    collection.insert_many(list(test.doc))
    result = execute_command(
        collection, {"find": collection.name, "filter": test.filter, "sort": {"_id": 1}}
    )
    assertSuccess(result, test.expected, msg=test.msg)
