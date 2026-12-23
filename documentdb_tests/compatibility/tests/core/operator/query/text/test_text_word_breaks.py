"""Tests for $text word breaks around non-ASCII punctuation (dashes, ideographic and full-width
punctuation, arrows, ellipsis) in indexed text and in the search string, and a one-word phrase."""

import pytest

from documentdb_tests.compatibility.tests.core.operator.query.utils.query_test_case import (
    QueryTestCase,
)
from documentdb_tests.framework.assertions import assertSuccess
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

PUNCTUATED = [
    {"_id": 1, "body": "north\u2014south"},
    {"_id": 2, "body": "north\u3002south"},
    {"_id": 3, "body": "north\uff0csouth"},
    {"_id": 4, "body": "north\u2192south"},
    {"_id": 5, "body": "northsouth"},
    {"_id": 6, "body": "north\u2026south"},
]
SPLIT = [d for d in PUNCTUATED if d["_id"] != 5]

# Property [Text Word Breaks]: a non-ASCII punctuation mark between letters ends a word in the
# indexed
# text and in the search string, and a quoted phrase keeps the mark.
WORD_BREAK_TESTS: list[QueryTestCase] = [
    QueryTestCase(
        id="non_ascii_punctuation_splits_words",
        filter={"$text": {"$search": "south"}},
        doc=PUNCTUATED,
        expected=SPLIT,
        msg="A word after a non-ASCII punctuation mark should be indexed as its own word",
    ),
    QueryTestCase(
        id="non_ascii_punctuation_in_search_splits_terms",
        filter={"$text": {"$search": "north\u2014south"}},
        doc=PUNCTUATED,
        expected=SPLIT,
        msg="A non-ASCII punctuation mark in the search string should split it into terms",
    ),
    QueryTestCase(
        id="phrase_with_non_ascii_punctuation",
        filter={"$text": {"$search": '"north\u2014south"'}},
        doc=PUNCTUATED,
        expected=[PUNCTUATED[0]],
        msg="A phrase holding a non-ASCII punctuation mark should match only that exact text",
    ),
    QueryTestCase(
        id="single_word_phrase",
        filter={"$text": {"$search": '"bonjour"'}},
        doc=[{"_id": 1, "body": "bonjour monde"}, {"_id": 2, "body": "monde"}],
        expected=[{"_id": 1, "body": "bonjour monde"}],
        msg="A one-word phrase should match the documents holding that word",
    ),
]


@pytest.mark.parametrize("test", pytest_params(WORD_BREAK_TESTS))
def test_text_word_breaks(collection, test):
    """Verify $text word breaks around non-ASCII punctuation."""
    collection.create_index([("body", "text")])
    collection.insert_many(test.doc)
    result = execute_command(collection, {"find": collection.name, "filter": test.filter})
    assertSuccess(result, test.expected, ignore_doc_order=True, msg=test.msg)
