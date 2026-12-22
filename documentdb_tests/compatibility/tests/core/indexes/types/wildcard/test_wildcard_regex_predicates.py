"""Tests $regex predicates through a wildcard index: case, options, anchoring, alternation, nested,
multikey and scoped paths, high code points, stored regex values and value classes."""

import pytest
from bson import Regex

from documentdb_tests.compatibility.tests.core.indexes.commands.utils.index_test_case import (
    IndexQueryTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

pytestmark = pytest.mark.index


def _ids(*ids):
    """Build the expected result: documents projected to _id, in _id order."""
    return [{"_id": i} for i in ids]


_DOCS_1 = (
    {"_id": 1, "v": "Ab3"},
    {"_id": 2, "v": "ab3"},
    {"_id": 3, "v": "AB3"},
    {"_id": 4, "v": "ab\n4"},
    {"_id": 5, "v": "cd5"},
    {"_id": 6, "v": "xabq"},
    {"_id": 7, "v": "abxyz"},
    {"_id": 8, "v": "qÿm"},
    {"_id": 9, "v": "qþ"},
    {"_id": 10, "v": Regex("^ab")},
    {"_id": 11, "v": 7},
    {"_id": 12, "v": ["zz", "ab9"]},
    {"_id": 13, "v": {"n": "ab"}},
    {"_id": 14, "v": None},
    {"_id": 15, "s": {"n": "ab6"}},
)

_INDEXES_1 = ({"key": {"$**": 1}, "name": "wc"},)


# Property [Wildcard Regex Predicates]: $regex through a wildcard index returns what a collection
# scan returns.
WILDCARD_REGEX_PREDICATES_TESTS: list[IndexQueryTestCase] = [
    IndexQueryTestCase(
        id="regex_prefix_case_sensitive",
        indexes=_INDEXES_1,
        doc=_DOCS_1,
        filter={"v": {"$regex": "^Ab"}},
        expected=_ids(1),
        msg="Should return only the exact-case prefix",
    ),
    IndexQueryTestCase(
        id="regex_prefix_dotall_option",
        indexes=_INDEXES_1,
        doc=_DOCS_1,
        filter={"v": {"$regex": "^ab.4", "$options": "s"}},
        expected=_ids(4),
        msg="Should let the dot match a newline",
    ),
    IndexQueryTestCase(
        id="regex_case_insensitive_option",
        indexes=_INDEXES_1,
        doc=_DOCS_1,
        filter={"v": {"$regex": "^ab", "$options": "i"}},
        expected=_ids(1, 2, 3, 4, 7, 12),
        msg="Should return the prefix in every case",
    ),
    IndexQueryTestCase(
        id="regex_non_prefix",
        indexes=_INDEXES_1,
        doc=_DOCS_1,
        filter={"v": {"$regex": "ab"}},
        expected=_ids(2, 4, 6, 7, 12),
        msg="Should return every value containing the pattern",
    ),
    IndexQueryTestCase(
        id="regex_alternation",
        indexes=_INDEXES_1,
        doc=_DOCS_1,
        filter={"v": {"$regex": "^ab|^cd"}},
        expected=_ids(2, 4, 5, 7, 12),
        msg="Should return the values matching either anchored branch",
    ),
    IndexQueryTestCase(
        id="regex_prefix_nested_path",
        indexes=_INDEXES_1,
        doc=_DOCS_1,
        filter={"s.n": {"$regex": "^ab"}},
        expected=_ids(15),
        msg="Should return the nested value with the prefix",
    ),
    IndexQueryTestCase(
        id="regex_prefix_no_match",
        indexes=_INDEXES_1,
        doc=_DOCS_1,
        filter={"v": {"$regex": "^qq"}},
        expected=_ids(),
        msg="Should return nothing",
    ),
    IndexQueryTestCase(
        id="regex_prefix_multikey",
        indexes=_INDEXES_1,
        doc=_DOCS_1,
        filter={"v": {"$regex": "^ab9"}},
        expected=_ids(12),
        msg="Should return the array holding a matching string",
    ),
    IndexQueryTestCase(
        id="regex_prefix_scoped",
        indexes=({"key": {"s.$**": 1}, "name": "ws"},),
        doc=_DOCS_1,
        filter={"s.n": {"$regex": "^a"}},
        expected=_ids(15),
        msg="Should return the in-scope value with the prefix",
    ),
    IndexQueryTestCase(
        id="regex_prefix_with_suffix",
        indexes=_INDEXES_1,
        doc=_DOCS_1,
        filter={"v": {"$regex": "^ab.*z$"}},
        expected=_ids(7),
        msg="Should return the value with the prefix and suffix",
    ),
    IndexQueryTestCase(
        id="regex_prefix_high_byte",
        indexes=_INDEXES_1,
        doc=_DOCS_1,
        filter={"v": {"$regex": "^qÿ"}},
        expected=_ids(8),
        msg="Should return only the value continuing the high code point",
    ),
    IndexQueryTestCase(
        id="regex_matches_regex_values",
        indexes=_INDEXES_1,
        doc=_DOCS_1,
        filter={"v": {"$regex": "^ab"}},
        expected=_ids(2, 4, 7, 10, 12),
        msg=(
            "Should return the matching strings, the array and the stored regex with the same "
            "pattern"
        ),
    ),
    IndexQueryTestCase(
        id="regex_value_classes",
        indexes=_INDEXES_1,
        doc=_DOCS_1,
        filter={"v": {"$regex": "3$"}},
        expected=_ids(1, 2, 3),
        msg="Should return only strings matching the pattern",
    ),
    IndexQueryTestCase(
        id="regex_prefix_sibling_fields_once",
        indexes=_INDEXES_1,
        doc=(
            {"_id": 1, "p": "b1", "p!": "x", "p name": "y", "pq": {"r": 1}},
            {"_id": 2, "p": "b2"},
            {"_id": 3, "p": "c3", "p-x": "b"},
            {"_id": 4, "p-x": "b"},
        ),
        filter={"p": {"$regex": "^b"}},
        expected=_ids(1, 2),
        msg="Should return each matching document once",
    ),
]

ALL_TESTS = WILDCARD_REGEX_PREDICATES_TESTS


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_wildcard_regex_predicates(collection, test):
    """Test $regex results through wildcard indexes."""
    collection.insert_many(list(test.doc))
    collection.database.command({"createIndexes": collection.name, "indexes": list(test.indexes)})
    if test.command_options:
        pipeline = list(test.command_options["pipeline"]) + [{"$sort": {"_id": 1}}]
        cmd = {"aggregate": collection.name, "pipeline": pipeline, "cursor": {}}
    else:
        cmd = {
            "find": collection.name,
            "filter": test.filter,
            "projection": {"_id": 1},
            "sort": {"_id": 1},
        }
        if test.hint is not None:
            cmd["hint"] = test.hint
    if test.collation:
        cmd["collation"] = test.collation
    result = execute_command(collection, cmd)
    assertResult(result, expected=test.expected, error_code=test.error_code, msg=test.msg)
