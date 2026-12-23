"""Tests for $regex queries served by a single-field or compound index.

Covers pattern shapes (anchored prefix, quantifier or class after the prefix, optional
first character, quoted and escaped prefixes, unanchored), options, a second $regex or a
range on the same field, $regex inside $in and $all, and ascending, descending and compound
indexes. Every query hints the index.
"""

import pytest
from bson import Regex

from documentdb_tests.compatibility.tests.core.indexes.commands.utils.index_test_case import (
    IndexQueryTestCase,
)
from documentdb_tests.framework.assertions import assertSuccess
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

pytestmark = pytest.mark.index

STRING_DOCS = (
    {"_id": 1, "a": "plum"},
    {"_id": 2, "a": "plaza"},
    {"_id": 3, "a": "PLUM"},
    {"_id": 4, "a": "apple"},
    {"_id": 5, "a": 5},
    {"_id": 6, "a": ["plow", "q"]},
    {"_id": 7},
    {"_id": 8, "a": None},
    {"_id": 9, "a": "pl\nmx"},
    {"_id": 10, "a": "pa"},
    {"_id": 11, "a": "pp"},
    {"_id": 12, "a": ""},
)

DOT_DOCS = (
    {"_id": 1, "a": "p.l"},
    {"_id": 2, "a": "pxl"},
    {"_id": 3, "a": "p.lm"},
    {"_id": 4, "a": "q"},
)

TWO_STRING_DOCS = (
    {"_id": 1, "a": "plum", "b": "dock"},
    {"_id": 2, "a": "plaza", "b": "yard"},
    {"_id": 3, "a": "apple", "b": "dock"},
    {"_id": 4, "a": ["plow", "z"], "b": "dot"},
)

# Property [Index Bounds]: a $regex on an indexed field returns every document the pattern
# matches, for each index shape and for a second predicate on the same field.
INDEX_BOUNDS_TESTS: list[IndexQueryTestCase] = [
    IndexQueryTestCase(
        id="regex_prefix_ascending_index",
        indexes=({"key": {"a": 1}, "name": "a_1"},),
        doc=STRING_DOCS,
        filter={"a": {"$regex": "^pl"}},
        hint="a_1",
        expected=[{"_id": 1}, {"_id": 2}, {"_id": 6}, {"_id": 9}],
        msg="Should return the strings and array elements that start with the prefix",
    ),
    IndexQueryTestCase(
        id="regex_prefix_descending_index",
        indexes=({"key": {"a": -1}, "name": "a_-1"},),
        doc=STRING_DOCS,
        filter={"a": {"$regex": "^pl"}},
        hint="a_-1",
        expected=[{"_id": 1}, {"_id": 2}, {"_id": 6}, {"_id": 9}],
        msg="Should return the same prefix matches on a descending index",
    ),
    IndexQueryTestCase(
        id="regex_two_patterns_same_field",
        indexes=({"key": {"a": 1}, "name": "a_1"},),
        doc=STRING_DOCS,
        filter={"$and": [{"a": {"$regex": "^pl"}}, {"a": {"$regex": "m$"}}]},
        hint="a_1",
        expected=[{"_id": 1}],
        msg="Should return only documents that match both patterns",
    ),
    IndexQueryTestCase(
        id="regex_with_range_same_field",
        indexes=({"key": {"a": 1}, "name": "a_1"},),
        doc=STRING_DOCS,
        filter={"a": {"$regex": "^pl", "$lt": "plu"}},
        hint="a_1",
        expected=[{"_id": 2}, {"_id": 6}, {"_id": 9}],
        msg="Should return prefix matches that are also below the range bound",
    ),
    IndexQueryTestCase(
        id="regex_compound_index_prefix",
        indexes=({"key": {"a": 1, "b": 1}, "name": "a_1_b_1"},),
        doc=STRING_DOCS,
        filter={"a": {"$regex": "^pl"}},
        hint="a_1_b_1",
        expected=[{"_id": 1}, {"_id": 2}, {"_id": 6}, {"_id": 9}],
        msg="Should return prefix matches through the first column of a compound index",
    ),
    IndexQueryTestCase(
        id="regex_on_both_compound_columns",
        indexes=({"key": {"a": 1, "b": 1}, "name": "a_1_b_1"},),
        doc=TWO_STRING_DOCS,
        filter={"a": {"$regex": "^pl"}, "b": {"$regex": "^do"}},
        hint="a_1_b_1",
        expected=[{"_id": 1}, {"_id": 4}],
        msg="Should return documents whose two indexed fields both match their pattern",
    ),
]

# Property [Pattern Matching]: the pattern shape decides which strings match, whatever prefix
# the index scan starts from.
PATTERN_MATCHING_TESTS: list[IndexQueryTestCase] = [
    IndexQueryTestCase(
        id="regex_unanchored_pattern",
        indexes=({"key": {"a": 1}, "name": "a_1"},),
        doc=STRING_DOCS,
        filter={"a": {"$regex": "pl"}},
        hint="a_1",
        expected=[{"_id": 1}, {"_id": 2}, {"_id": 4}, {"_id": 6}, {"_id": 9}],
        msg="Should return strings that hold the pattern anywhere",
    ),
    IndexQueryTestCase(
        id="regex_prefix_then_star_quantifier",
        indexes=({"key": {"a": 1}, "name": "a_1"},),
        doc=STRING_DOCS,
        filter={"a": {"$regex": "^pl*"}},
        hint="a_1",
        expected=[{"_id": 1}, {"_id": 2}, {"_id": 6}, {"_id": 9}, {"_id": 10}, {"_id": 11}],
        msg=(
            "Should return every string that starts with the first character,"
            " since the starred character may be absent"
        ),
    ),
    IndexQueryTestCase(
        id="regex_prefix_then_dot_star",
        indexes=({"key": {"a": 1}, "name": "a_1"},),
        doc=STRING_DOCS,
        filter={"a": {"$regex": "^pl.*"}},
        hint="a_1",
        expected=[{"_id": 1}, {"_id": 2}, {"_id": 6}, {"_id": 9}],
        msg="Should return the same documents as the bare prefix",
    ),
    IndexQueryTestCase(
        id="regex_prefix_then_char_class",
        indexes=({"key": {"a": 1}, "name": "a_1"},),
        doc=STRING_DOCS,
        filter={"a": {"$regex": "^p[lp]"}},
        hint="a_1",
        expected=[{"_id": 1}, {"_id": 2}, {"_id": 6}, {"_id": 9}, {"_id": 11}],
        msg="Should return strings whose second character is in the class",
    ),
    IndexQueryTestCase(
        id="regex_optional_first_char_no_prefix",
        indexes=({"key": {"a": 1}, "name": "a_1"},),
        doc=STRING_DOCS,
        filter={"a": {"$regex": "^p?"}},
        hint="a_1",
        expected=[
            {"_id": 1},
            {"_id": 2},
            {"_id": 3},
            {"_id": 4},
            {"_id": 6},
            {"_id": 9},
            {"_id": 10},
            {"_id": 11},
            {"_id": 12},
        ],
        msg="Should return every string, including the empty string",
    ),
    IndexQueryTestCase(
        id="regex_quoted_prefix_index",
        indexes=({"key": {"a": 1}, "name": "a_1"},),
        doc=DOT_DOCS,
        filter={"a": {"$regex": "^\\Qp.l\\E"}},
        hint="a_1",
        expected=[{"_id": 1}, {"_id": 3}],
        msg="Should match the quoted dot only as a literal dot",
    ),
    IndexQueryTestCase(
        id="regex_escaped_metachar_prefix",
        indexes=({"key": {"a": 1}, "name": "a_1"},),
        doc=DOT_DOCS,
        filter={"a": {"$regex": "^p\\.l"}},
        hint="a_1",
        expected=[{"_id": 1}, {"_id": 3}],
        msg="Should match the escaped dot only as a literal dot",
    ),
    IndexQueryTestCase(
        id="regex_inside_in",
        indexes=({"key": {"a": 1}, "name": "a_1"},),
        doc=STRING_DOCS,
        filter={"a": {"$in": [Regex("^pl"), "apple"]}},
        hint="a_1",
        expected=[{"_id": 1}, {"_id": 2}, {"_id": 4}, {"_id": 6}, {"_id": 9}],
        msg=(
            "Should return documents matching the regex element or equal to the" " string element"
        ),
    ),
    IndexQueryTestCase(
        id="regex_inside_all",
        indexes=({"key": {"a": 1}, "name": "a_1"},),
        doc=STRING_DOCS,
        filter={"a": {"$all": [Regex("^pl"), Regex("^q")]}},
        hint="a_1",
        expected=[{"_id": 6}],
        msg="Should return only the array holding an element for each regex",
    ),
]

# Property [Options]: regex options change the match on an indexed field.
OPTIONS_TESTS: list[IndexQueryTestCase] = [
    IndexQueryTestCase(
        id="regex_case_insensitive_option",
        indexes=({"key": {"a": 1}, "name": "a_1"},),
        doc=STRING_DOCS,
        filter={"a": {"$regex": "^pl", "$options": "i"}},
        hint="a_1",
        expected=[{"_id": 1}, {"_id": 2}, {"_id": 3}, {"_id": 6}, {"_id": 9}],
        msg="Should also return the upper-case string with the i option",
    ),
    IndexQueryTestCase(
        id="regex_multiline_option",
        indexes=({"key": {"a": 1}, "name": "a_1"},),
        doc=STRING_DOCS,
        filter={"a": {"$regex": "^mx", "$options": "m"}},
        hint="a_1",
        expected=[{"_id": 9}],
        msg="Should match after a newline with the m option",
    ),
]


@pytest.mark.parametrize(
    "test", pytest_params(INDEX_BOUNDS_TESTS + PATTERN_MATCHING_TESTS + OPTIONS_TESTS)
)
def test_single_regex_index_query(collection, test):
    """Verify a $regex query hinted onto an index returns the matching documents."""
    execute_command(collection, {"createIndexes": collection.name, "indexes": list(test.indexes)})
    collection.insert_many(list(test.doc))
    cmd = {
        "find": collection.name,
        "filter": test.filter,
        "hint": test.hint,
        "sort": {"_id": 1},
        "projection": {"_id": 1},
    }
    result = execute_command(collection, cmd)
    assertSuccess(result, test.expected, msg=test.msg)
