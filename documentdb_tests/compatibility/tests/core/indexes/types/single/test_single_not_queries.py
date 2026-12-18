"""Tests for $not queries served by a single-field index.

Covers $not over comparison, $exists, $in, $nin, regex, $type and $mod
operands through a hinted index on a scalar field.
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

# Property [Not Over A Single Field Index On A Scalar Field]
NOT_OVER_A_SINGLE_FIELD_INDEX_ON_A_SCALAR_FIELD_TESTS: list[IndexQueryTestCase] = [
    IndexQueryTestCase(
        id="not_not_gt",
        indexes=({"key": {"color": 1}, "name": "not_index"},),
        doc=(
            {"_id": 1, "color": "cyan"},
            {"_id": 2, "color": "teal"},
        ),
        filter={"color": {"$not": {"$not": {"$gt": "cyan"}}}},
        hint="not_index",
        expected=[{"_id": 2, "color": "teal"}],
        msg="Should treat a double $not as the inner condition",
    ),
    IndexQueryTestCase(
        id="not_gt",
        indexes=({"key": {"color": 1}, "name": "not_index"},),
        doc=(
            {"_id": 1, "color": "cyan"},
            {"_id": 2, "color": "teal"},
        ),
        filter={"color": {"$not": {"$gt": "cyan"}}},
        hint="not_index",
        expected=[{"_id": 1, "color": "cyan"}],
        msg="Should match values not above the bound",
    ),
    IndexQueryTestCase(
        id="not_ne",
        indexes=({"key": {"color": 1}, "name": "not_index"},),
        doc=(
            {"_id": 1, "color": "cyan"},
            {"_id": 2, "color": "teal"},
        ),
        filter={"color": {"$not": {"$ne": "cyan"}}},
        hint="not_index",
        expected=[{"_id": 1, "color": "cyan"}],
        msg="Should match the value equal to the negated $ne",
    ),
    IndexQueryTestCase(
        id="not_gte",
        indexes=({"key": {"color": 1}, "name": "not_index"},),
        doc=(
            {"_id": 1, "color": "cyan"},
            {"_id": 2, "color": "teal"},
        ),
        filter={"color": {"$not": {"$gte": "teal"}}},
        hint="not_index",
        expected=[{"_id": 1, "color": "cyan"}],
        msg="Should match values below the negated bound",
    ),
    IndexQueryTestCase(
        id="not_exists_true",
        indexes=({"key": {"color": 1}, "name": "not_index"},),
        doc=(
            {"_id": 1, "color": "cyan"},
            {"_id": 2, "color": "teal"},
        ),
        filter={"color": {"$not": {"$exists": True}}},
        hint="not_index",
        expected=[],
        msg="Should match no document when every document has the field",
    ),
    IndexQueryTestCase(
        id="not_exists_false_on_missing_field",
        indexes=({"key": {"color": 1}, "name": "not_index"},),
        doc=(
            {"_id": 1, "color": "cyan"},
            {"_id": 2, "color": "teal"},
        ),
        filter={"shade": {"$not": {"$exists": False}}},
        hint="not_index",
        expected=[],
        msg="Should match no document for a field none has, whatever the hinted index covers",
    ),
    IndexQueryTestCase(
        id="not_exists_true_on_missing_field",
        indexes=({"key": {"color": 1}, "name": "not_index"},),
        doc=(
            {"_id": 1, "color": "cyan"},
            {"_id": 2, "color": "teal"},
        ),
        filter={"shade": {"$not": {"$exists": True}}},
        hint="not_index",
        expected=[{"_id": 1, "color": "cyan"}, {"_id": 2, "color": "teal"}],
        msg="Should match every document for a field none has, whatever the hinted index covers",
    ),
    IndexQueryTestCase(
        id="not_in_one",
        indexes=({"key": {"color": 1}, "name": "not_index"},),
        doc=(
            {"_id": 1, "color": "cyan"},
            {"_id": 2, "color": "teal"},
        ),
        filter={"color": {"$not": {"$in": ["cyan"]}}},
        hint="not_index",
        expected=[{"_id": 2, "color": "teal"}],
        msg="Should match values outside the list",
    ),
    IndexQueryTestCase(
        id="not_in_all",
        indexes=({"key": {"color": 1}, "name": "not_index"},),
        doc=(
            {"_id": 1, "color": "cyan"},
            {"_id": 2, "color": "teal"},
        ),
        filter={"color": {"$not": {"$in": ["cyan", "teal"]}}},
        hint="not_index",
        expected=[],
        msg="Should match no document when the list holds every value",
    ),
    IndexQueryTestCase(
        id="not_in_none",
        indexes=({"key": {"color": 1}, "name": "not_index"},),
        doc=(
            {"_id": 1, "color": "cyan"},
            {"_id": 2, "color": "teal"},
        ),
        filter={"color": {"$not": {"$in": ["gray"]}}},
        hint="not_index",
        expected=[{"_id": 1, "color": "cyan"}, {"_id": 2, "color": "teal"}],
        msg="Should match every document when the list holds no value",
    ),
    IndexQueryTestCase(
        id="not_nin",
        indexes=({"key": {"color": 1}, "name": "not_index"},),
        doc=(
            {"_id": 1, "color": "cyan"},
            {"_id": 2, "color": "teal"},
        ),
        filter={"color": {"$not": {"$nin": ["cyan"]}}},
        hint="not_index",
        expected=[{"_id": 1, "color": "cyan"}],
        msg="Should match values inside the $nin list",
    ),
    IndexQueryTestCase(
        id="not_regex_literal",
        indexes=({"key": {"color": 1}, "name": "not_index"},),
        doc=(
            {"_id": 1, "color": "cyan"},
            {"_id": 2, "color": "teal"},
        ),
        filter={"color": {"$not": Regex("c")}},
        hint="not_index",
        expected=[{"_id": 2, "color": "teal"}],
        msg="Should match values that do not match the pattern",
    ),
    IndexQueryTestCase(
        id="not_regex_alternation",
        indexes=({"key": {"color": 1}, "name": "not_index"},),
        doc=(
            {"_id": 1, "color": "cyan"},
            {"_id": 2, "color": "teal"},
        ),
        filter={"color": {"$not": Regex("(c|t)")}},
        hint="not_index",
        expected=[],
        msg="Should match no document when the pattern matches every value",
    ),
    IndexQueryTestCase(
        id="not_regex_with_regex",
        indexes=({"key": {"color": 1}, "name": "not_index"},),
        doc=(
            {"_id": 1, "color": "cyan"},
            {"_id": 2, "color": "teal"},
        ),
        filter={"color": {"$not": Regex("c"), "$regex": "c"}},
        hint="not_index",
        expected=[],
        msg="Should match no document when the same pattern is required and negated",
    ),
    IndexQueryTestCase(
        id="not_regex_no_match",
        indexes=({"key": {"color": 1}, "name": "not_index"},),
        doc=(
            {"_id": 1, "color": "cyan"},
            {"_id": 2, "color": "teal"},
        ),
        filter={"color": {"$not": Regex("cc")}},
        hint="not_index",
        expected=[{"_id": 1, "color": "cyan"}, {"_id": 2, "color": "teal"}],
        msg="Should match every document when the pattern matches none",
    ),
    IndexQueryTestCase(
        id="not_regex_operator",
        indexes=({"key": {"color": 1}, "name": "not_index"},),
        doc=(
            {"_id": 1, "color": "cyan"},
            {"_id": 2, "color": "teal"},
        ),
        filter={"color": {"$not": {"$regex": "c"}}},
        hint="not_index",
        expected=[{"_id": 2, "color": "teal"}],
        msg="Should negate the $regex operator",
    ),
    IndexQueryTestCase(
        id="not_regex_options",
        indexes=({"key": {"color": 1}, "name": "not_index"},),
        doc=(
            {"_id": 1, "color": "cyan"},
            {"_id": 2, "color": "teal"},
        ),
        filter={"color": {"$not": {"$regex": "C", "$options": "i"}}},
        hint="not_index",
        expected=[{"_id": 2, "color": "teal"}],
        msg="Should negate a case-insensitive $regex",
    ),
    IndexQueryTestCase(
        id="not_regex_class",
        indexes=({"key": {"color": 1}, "name": "not_index"},),
        doc=(
            {"_id": 1, "color": "cyan"},
            {"_id": 2, "color": "teal"},
        ),
        filter={"color": {"$not": {"$regex": "[ct]"}}},
        hint="not_index",
        expected=[],
        msg="Should match no document when the class covers every value",
    ),
    IndexQueryTestCase(
        id="not_regex_anchor",
        indexes=({"key": {"color": 1}, "name": "not_index"},),
        doc=(
            {"_id": 1, "color": "cyan"},
            {"_id": 2, "color": "teal"},
        ),
        filter={"color": {"$not": {"$regex": "^zz"}}},
        hint="not_index",
        expected=[{"_id": 1, "color": "cyan"}, {"_id": 2, "color": "teal"}],
        msg="Should match every document when the anchored pattern matches none",
    ),
    IndexQueryTestCase(
        id="not_type_other",
        indexes=({"key": {"color": 1}, "name": "not_index"},),
        doc=(
            {"_id": 1, "color": "cyan"},
            {"_id": 2, "color": "teal"},
        ),
        filter={"color": {"$not": {"$type": "double"}}},
        hint="not_index",
        expected=[{"_id": 1, "color": "cyan"}, {"_id": 2, "color": "teal"}],
        msg="Should match every document for a type none has",
    ),
    IndexQueryTestCase(
        id="not_type_same",
        indexes=({"key": {"color": 1}, "name": "not_index"},),
        doc=(
            {"_id": 1, "color": "cyan"},
            {"_id": 2, "color": "teal"},
        ),
        filter={"color": {"$not": {"$type": "string"}}},
        hint="not_index",
        expected=[],
        msg="Should match no document for the type every value has",
    ),
    IndexQueryTestCase(
        id="not_mod_matching_remainder",
        indexes=({"key": {"color": 1}, "name": "not_index"},),
        doc=({"_id": 1, "color": 6},),
        filter={"color": {"$not": {"$mod": [4, 2]}}},
        hint="not_index",
        expected=[],
        msg="Should match no document when the remainder matches",
    ),
    IndexQueryTestCase(
        id="not_mod_other_remainder",
        indexes=({"key": {"color": 1}, "name": "not_index"},),
        doc=({"_id": 1, "color": 6},),
        filter={"color": {"$not": {"$mod": [4, 3]}}},
        hint="not_index",
        expected=[{"_id": 1, "color": 6}],
        msg="Should match the document when the remainder differs",
    ),
]

ALL_TESTS = NOT_OVER_A_SINGLE_FIELD_INDEX_ON_A_SCALAR_FIELD_TESTS


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_single_not_queries(collection, test):
    """Verify $not results through the hinted index."""
    execute_command(collection, {"createIndexes": collection.name, "indexes": list(test.indexes)})
    collection.insert_many(list(test.doc))
    result = execute_command(
        collection,
        {"find": collection.name, "filter": test.filter, "hint": test.hint, "sort": {"_id": 1}},
    )
    assertSuccess(result, test.expected, msg=test.msg)
