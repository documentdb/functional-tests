"""Tests for regex queries on a single-field index.

Covers literal prefixes of one and two characters, anchored exact patterns,
patterns with no prefix, metacharacters, escapes, alternation, multi-byte and
control characters after the anchor, a regex value inside $in, each regex
option, and a regex with a bound or another condition on the same field.
"""

import pytest
from bson import Regex

from documentdb_tests.compatibility.tests.core.indexes.commands.utils.index_test_case import (
    IndexQueryTestCase,
)
from documentdb_tests.compatibility.tests.core.indexes.utils.range_scan_data import (
    MIXED_DOCS,
    find_command,
)
from documentdb_tests.framework.assertions import assertSuccess
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

pytestmark = pytest.mark.index


# Property [Regex Prefix Ranges]
REGEX_PREFIX_RANGES_TESTS: list[IndexQueryTestCase] = [
    IndexQueryTestCase(
        id="regex_prefix_one_char",
        indexes=({"key": {"v": 1}, "name": "v_1"},),
        doc=MIXED_DOCS,
        filter={"v": {"$regex": "^c"}},
        hint="v_1",
        expected=[
            {"_id": 12},
            {"_id": 13},
            {"_id": 14},
            {"_id": 15},
            {"_id": 29},
            {"_id": 33},
            {"_id": 34},
        ],
        msg="Should return the strings that start with the one-character prefix",
    ),
    IndexQueryTestCase(
        id="regex_prefix_two_chars",
        indexes=({"key": {"v": 1}, "name": "v_1"},),
        doc=MIXED_DOCS,
        filter={"v": {"$regex": "^ca"}},
        hint="v_1",
        expected=[{"_id": 12}, {"_id": 13}, {"_id": 14}],
        msg="Should return the strings that start with the two-character prefix",
    ),
    IndexQueryTestCase(
        id="regex_exact_anchored",
        indexes=({"key": {"v": 1}, "name": "v_1"},),
        doc=MIXED_DOCS,
        filter={"v": {"$regex": "^cat$"}},
        hint="v_1",
        expected=[{"_id": 14}],
        msg="Should return only the string equal to the anchored pattern",
    ),
    IndexQueryTestCase(
        id="regex_no_prefix",
        indexes=({"key": {"v": 1}, "name": "v_1"},),
        doc=MIXED_DOCS,
        filter={"v": {"$regex": "at"}},
        hint="v_1",
        expected=[{"_id": 14}, {"_id": 16}, {"_id": 17}],
        msg="Should return the strings that contain the pattern anywhere",
    ),
    IndexQueryTestCase(
        id="regex_prefix_then_metachar",
        indexes=({"key": {"v": 1}, "name": "v_1"},),
        doc=MIXED_DOCS,
        filter={"v": {"$regex": "^c.t"}},
        hint="v_1",
        expected=[{"_id": 14}, {"_id": 15}, {"_id": 29}],
        msg=("Should return the strings that match the prefix followed by any character"),
    ),
    IndexQueryTestCase(
        id="regex_prefix_optional_last",
        indexes=({"key": {"v": 1}, "name": "v_1"},),
        doc=MIXED_DOCS,
        filter={"v": {"$regex": "^cab?"}},
        hint="v_1",
        expected=[{"_id": 12}, {"_id": 13}, {"_id": 14}],
        msg="Should match the prefix without its optional last character",
    ),
    IndexQueryTestCase(
        id="regex_prefix_char_class",
        indexes=({"key": {"v": 1}, "name": "v_1"},),
        doc=MIXED_DOCS,
        filter={"v": {"$regex": "^c[ao]"}},
        hint="v_1",
        expected=[{"_id": 12}, {"_id": 13}, {"_id": 14}, {"_id": 15}],
        msg="Should return the strings whose second character is in the class",
    ),
    IndexQueryTestCase(
        id="regex_escaped_dot",
        indexes=({"key": {"v": 1}, "name": "v_1"},),
        doc=MIXED_DOCS,
        filter={"v": {"$regex": "^c\\.t"}},
        hint="v_1",
        expected=[{"_id": 29}],
        msg="Should match a literal dot only",
    ),
    IndexQueryTestCase(
        id="regex_alternation",
        indexes=({"key": {"v": 1}, "name": "v_1"},),
        doc=MIXED_DOCS,
        filter={"v": {"$regex": "^cab|^cot"}},
        hint="v_1",
        expected=[{"_id": 13}, {"_id": 15}],
        msg="Should return the strings that match either alternative",
    ),
    IndexQueryTestCase(
        id="regex_empty_prefix",
        indexes=({"key": {"v": 1}, "name": "v_1"},),
        doc=MIXED_DOCS,
        filter={"v": {"$regex": "^"}},
        hint="v_1",
        expected=[
            {"_id": 12},
            {"_id": 13},
            {"_id": 14},
            {"_id": 15},
            {"_id": 16},
            {"_id": 17},
            {"_id": 29},
            {"_id": 30},
            {"_id": 31},
            {"_id": 32},
            {"_id": 33},
            {"_id": 34},
        ],
        msg="Should return every string for an empty anchored pattern",
    ),
    IndexQueryTestCase(
        id="regex_bson_literal",
        indexes=({"key": {"v": 1}, "name": "v_1"},),
        doc=MIXED_DOCS,
        filter={"v": Regex("^ca")},
        hint="v_1",
        expected=[{"_id": 12}, {"_id": 13}, {"_id": 14}],
        msg="Should match the same strings when the pattern is a regex value",
    ),
    IndexQueryTestCase(
        id="in_regex_prefix",
        indexes=({"key": {"v": 1}, "name": "v_1"},),
        doc=MIXED_DOCS,
        filter={"v": {"$in": [Regex("^ca")]}},
        hint="v_1",
        expected=[{"_id": 12}, {"_id": 13}, {"_id": 14}],
        msg="Should return the strings that start with the prefix of a regex inside $in",
    ),
    IndexQueryTestCase(
        id="regex_prefix_multibyte",
        indexes=({"key": {"v": 1}, "name": "v_1"},),
        doc=MIXED_DOCS,
        filter={"v": {"$regex": "^é"}},
        hint="v_1",
        expected=[{"_id": 30}, {"_id": 31}],
        msg=("Should return the strings that start with the multi-byte character only"),
    ),
    IndexQueryTestCase(
        id="regex_prefix_last_char_del",
        indexes=({"key": {"v": 1}, "name": "v_1"},),
        doc=MIXED_DOCS,
        filter={"v": {"$regex": "^c\x7f"}},
        hint="v_1",
        expected=[{"_id": 33}],
        msg="Should return the string whose prefix ends with the DEL character",
    ),
]


@pytest.mark.parametrize("test", pytest_params(REGEX_PREFIX_RANGES_TESTS))
def test_regex_prefix_ranges(collection, test):
    """Test regex prefix ranges."""
    collection.insert_many(list(test.doc))
    execute_command(collection, {"createIndexes": collection.name, "indexes": list(test.indexes)})
    result = execute_command(collection, find_command(collection, test))
    assertSuccess(result, test.expected, ignore_doc_order=True, msg=test.msg)


# Property [Regex Options]
REGEX_OPTIONS_TESTS: list[IndexQueryTestCase] = [
    IndexQueryTestCase(
        id="regex_option_i",
        indexes=({"key": {"v": 1}, "name": "v_1"},),
        doc=MIXED_DOCS,
        filter={"v": {"$regex": "^ca", "$options": "i"}},
        hint="v_1",
        expected=[{"_id": 12}, {"_id": 13}, {"_id": 14}, {"_id": 16}],
        msg="Should match the prefix in either case",
    ),
    IndexQueryTestCase(
        id="regex_option_m",
        indexes=({"key": {"v": 1}, "name": "v_1"},),
        doc=MIXED_DOCS,
        filter={"v": {"$regex": "^cat", "$options": "m"}},
        hint="v_1",
        expected=[{"_id": 14}, {"_id": 17}],
        msg="Should match the prefix at the start of any line",
    ),
    IndexQueryTestCase(
        id="regex_option_x",
        indexes=({"key": {"v": 1}, "name": "v_1"},),
        doc=MIXED_DOCS,
        filter={"v": {"$regex": "^c a t$", "$options": "x"}},
        hint="v_1",
        expected=[{"_id": 14}],
        msg="Should ignore whitespace in the pattern",
    ),
    IndexQueryTestCase(
        id="regex_option_s",
        indexes=({"key": {"v": 1}, "name": "v_1"},),
        doc=MIXED_DOCS + ({"_id": 35, "v": "ca\nt"},),
        filter={"v": {"$regex": "^ca.", "$options": "s"}},
        hint="v_1",
        expected=[{"_id": 13}, {"_id": 14}, {"_id": 35}],
        msg="Should let the dot match a newline after the prefix",
    ),
]


@pytest.mark.parametrize("test", pytest_params(REGEX_OPTIONS_TESTS))
def test_regex_options(collection, test):
    """Test regex options."""
    collection.insert_many(list(test.doc))
    execute_command(collection, {"createIndexes": collection.name, "indexes": list(test.indexes)})
    result = execute_command(collection, find_command(collection, test))
    assertSuccess(result, test.expected, ignore_doc_order=True, msg=test.msg)


# Property [Regex With Other Predicates]
REGEX_WITH_OTHER_PREDICATES_TESTS: list[IndexQueryTestCase] = [
    IndexQueryTestCase(
        id="regex_with_upper_bound",
        indexes=({"key": {"v": 1}, "name": "v_1"},),
        doc=MIXED_DOCS,
        filter={"v": {"$regex": "^ca", "$lte": "cab"}},
        hint="v_1",
        expected=[{"_id": 12}, {"_id": 13}],
        msg="Should apply the prefix and the upper bound together",
    ),
    IndexQueryTestCase(
        id="regex_with_lower_bound",
        indexes=({"key": {"v": 1}, "name": "v_1"},),
        doc=MIXED_DOCS,
        filter={"v": {"$regex": "^ca", "$gt": "ca"}},
        hint="v_1",
        expected=[{"_id": 13}, {"_id": 14}],
        msg="Should apply the prefix and the exclusive lower bound together",
    ),
    IndexQueryTestCase(
        id="regex_and_ne_same_field",
        indexes=({"key": {"v": 1}, "name": "v_1"},),
        doc=MIXED_DOCS,
        filter={"v": {"$regex": "^ca", "$ne": "cab"}},
        hint="v_1",
        expected=[{"_id": 12}, {"_id": 14}],
        msg="Should apply the prefix and the not-equal value together",
    ),
    IndexQueryTestCase(
        id="regex_and_string_type_same_field",
        indexes=({"key": {"v": 1}, "name": "v_1"},),
        doc=MIXED_DOCS,
        filter={"v": {"$regex": "^ca", "$type": "string"}},
        hint="v_1",
        expected=[{"_id": 12}, {"_id": 13}, {"_id": 14}],
        msg="Should apply the prefix and the string type together",
    ),
]


@pytest.mark.parametrize("test", pytest_params(REGEX_WITH_OTHER_PREDICATES_TESTS))
def test_regex_with_other_predicates(collection, test):
    """Test regex with other predicates."""
    collection.insert_many(list(test.doc))
    execute_command(collection, {"createIndexes": collection.name, "indexes": list(test.indexes)})
    result = execute_command(collection, find_command(collection, test))
    assertSuccess(result, test.expected, ignore_doc_order=True, msg=test.msg)
