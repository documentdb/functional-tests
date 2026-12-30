"""
Tests for $in query operator with several regular expressions on an indexed field.

Covers two regexes with overlapping prefixes in either list order, through
find and through count.
"""

import pytest
from bson import Regex

from documentdb_tests.compatibility.tests.core.operator.query.utils.query_test_case import (
    QueryTestCase,
)
from documentdb_tests.framework.assertions import assertSuccess, assertSuccessPartial
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

PREFIX_DOCS = [
    {"_id": 0, "s": "pa"},
    {"_id": 1, "s": "pab"},
    {"_id": 2, "s": "pabc"},
    {"_id": 3, "s": "pz"},
    {"_id": 4, "s": "xpa"},
    {"_id": 5, "s": "qq"},
]

PREFIX_MATCHES = [
    {"_id": 0, "s": "pa"},
    {"_id": 1, "s": "pab"},
    {"_id": 2, "s": "pabc"},
]

# Property [Indexed Regex List]: $in with several regexes on an indexed
# field returns each matching document once, whatever the list order.
IN_INDEXED_REGEX_FIND_TESTS: list[QueryTestCase] = [
    QueryTestCase(
        id="indexed_overlapping_prefix_regexes",
        filter={"s": {"$in": [Regex("^pa"), Regex("^pab")]}},
        doc=PREFIX_DOCS,
        expected=PREFIX_MATCHES,
        msg="$in with overlapping prefix regexes on an indexed field should return each match once",
    ),
    QueryTestCase(
        id="indexed_overlapping_prefix_regexes_reversed",
        filter={"s": {"$in": [Regex("^pab"), Regex("^pa")]}},
        doc=PREFIX_DOCS,
        expected=PREFIX_MATCHES,
        msg="$in with the regex list in reverse order should return the same matches once",
    ),
]


@pytest.mark.parametrize("test", pytest_params(IN_INDEXED_REGEX_FIND_TESTS))
def test_in_indexed_regex_find(collection, test):
    """Test find with $in of several regexes on an indexed field."""
    collection.insert_many(test.doc)
    collection.create_index("s")
    result = execute_command(
        collection, {"find": collection.name, "filter": test.filter, "sort": {"_id": 1}}
    )
    assertSuccess(result, test.expected, msg=test.msg)


def test_in_indexed_overlapping_prefix_regexes_count(collection):
    """Test count with $in of overlapping prefix regexes on an indexed field."""
    collection.insert_many(PREFIX_DOCS)
    collection.create_index("s")
    result = execute_command(
        collection,
        {"count": collection.name, "query": {"s": {"$in": [Regex("^pa"), Regex("^pab")]}}},
    )
    assertSuccessPartial(
        result,
        {"n": 3, "ok": 1.0},
        msg="count with overlapping prefix regexes should count each matching document once",
    )
