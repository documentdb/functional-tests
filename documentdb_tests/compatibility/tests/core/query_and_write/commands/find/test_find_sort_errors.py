"""Tests for find command sort key errors.

Covers: $natural sort values and their rejected BSON types, $natural combined with other sort
keys or with an index hint, and extra keys next to $meta in a sort key.
"""

from __future__ import annotations

import pytest
from bson import Decimal128, Int64
from pymongo import IndexModel

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertFailureCode, assertResult
from documentdb_tests.framework.bson_type_validator import (
    BsonTypeTestCase,
    generate_bson_rejection_test_cases,
)
from documentdb_tests.framework.error_codes import BAD_VALUE_ERROR, FAILED_TO_PARSE_ERROR
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_constants import FLOAT_INFINITY, FLOAT_NAN

DOCS = [{"_id": 1, "a": 10}, {"_id": 2, "a": 20}]

# Property [Natural Sort Value Type Errors]: a $natural sort value of any BSON type is rejected
# unless it is a numeric -1 or 1.
BSON_PARAMS = [
    BsonTypeTestCase(
        id="natural_sort",
        msg="find should reject a $natural sort value that is not -1 or 1",
        keyword="$natural",
        valid_types=[],
        default_error_code=BAD_VALUE_ERROR,
    ),
]
REJECTION_TESTS = generate_bson_rejection_test_cases(BSON_PARAMS)


@pytest.mark.parametrize("bson_type,sample_value,spec", REJECTION_TESTS)
def test_find_natural_sort_bson_type_rejected(collection, bson_type, sample_value, spec):
    """Verifies find rejects each BSON type as a $natural sort value."""
    collection.insert_many(DOCS)
    result = execute_command(
        collection, {"find": collection.name, "sort": {"$natural": sample_value}}
    )
    assertFailureCode(result, spec.expected_code(bson_type), msg=spec.msg)


FIND_SORT_ERROR_TESTS: list[CommandTestCase] = [
    # Property [Natural Sort Numeric Value Errors]: numbers other than -1 and 1 are rejected.
    CommandTestCase(
        "natural_sort_two",
        docs=DOCS,
        command=lambda ctx: {"find": ctx.collection, "sort": {"$natural": 2}},
        error_code=BAD_VALUE_ERROR,
        msg="find should reject a $natural sort value of 2",
    ),
    CommandTestCase(
        "natural_sort_fractional_above_one",
        docs=DOCS,
        command=lambda ctx: {"find": ctx.collection, "sort": {"$natural": 1.25}},
        error_code=BAD_VALUE_ERROR,
        msg="find should reject a fractional $natural sort value above 1",
    ),
    CommandTestCase(
        "natural_sort_decimal_fractional_below_minus_one",
        docs=DOCS,
        command=lambda ctx: {"find": ctx.collection, "sort": {"$natural": Decimal128("-1.25")}},
        error_code=BAD_VALUE_ERROR,
        msg="find should reject a fractional Decimal128 $natural sort value below -1",
    ),
    CommandTestCase(
        "natural_sort_nan",
        docs=DOCS,
        command=lambda ctx: {"find": ctx.collection, "sort": {"$natural": FLOAT_NAN}},
        error_code=BAD_VALUE_ERROR,
        msg="find should reject a NaN $natural sort value",
    ),
    CommandTestCase(
        "natural_sort_infinity",
        docs=DOCS,
        command=lambda ctx: {"find": ctx.collection, "sort": {"$natural": FLOAT_INFINITY}},
        error_code=BAD_VALUE_ERROR,
        msg="find should reject an infinite $natural sort value",
    ),
    # Property [Natural Sort Compound Errors]: $natural cannot be combined with another key.
    CommandTestCase(
        "natural_sort_with_other_key",
        docs=DOCS,
        command=lambda ctx: {"find": ctx.collection, "sort": {"$natural": 1, "a": 1}},
        error_code=BAD_VALUE_ERROR,
        msg="find should reject a $natural sort combined with another sort key",
    ),
    # Property [Natural Sort With Hint]: a $natural sort cannot be combined with an index hint,
    # given as a key pattern or an index name, or with a $natural hint of the other direction.
    CommandTestCase(
        "natural_sort_with_index_key_hint",
        docs=DOCS,
        indexes=[IndexModel("a")],
        command=lambda ctx: {"find": ctx.collection, "sort": {"$natural": 1}, "hint": {"a": 1}},
        error_code=BAD_VALUE_ERROR,
        msg="find should reject a $natural sort with an index key pattern hint",
    ),
    CommandTestCase(
        "natural_sort_with_index_name_hint",
        docs=DOCS,
        indexes=[IndexModel("a")],
        command=lambda ctx: {"find": ctx.collection, "sort": {"$natural": 1}, "hint": "a_1"},
        error_code=BAD_VALUE_ERROR,
        msg="find should reject a $natural sort with an index name hint",
    ),
    CommandTestCase(
        "natural_sort_with_reverse_natural_hint",
        docs=DOCS,
        command=lambda ctx: {
            "find": ctx.collection,
            "sort": {"$natural": 1},
            "hint": {"$natural": -1},
        },
        error_code=BAD_VALUE_ERROR,
        msg="find should reject a $natural sort whose direction differs from a $natural hint",
    ),
    # Property [Meta Sort Extra Keys]: extra keys next to $meta in a sort value are rejected.
    CommandTestCase(
        "meta_textscore_sort_extra_key",
        docs=DOCS,
        command=lambda ctx: {
            "find": ctx.collection,
            "sort": {"s": {"$meta": "textScore", "x": 1}},
        },
        error_code=FAILED_TO_PARSE_ERROR,
        msg="find should reject an extra key next to a textScore $meta sort value",
    ),
    CommandTestCase(
        "meta_randval_sort_extra_key",
        docs=DOCS,
        command=lambda ctx: {
            "find": ctx.collection,
            "sort": {"s": {"$meta": "randVal", "x": 1}},
        },
        error_code=FAILED_TO_PARSE_ERROR,
        msg="find should reject an extra key next to a randVal $meta sort value",
    ),
]

# Property [Natural Sort Accepted Values]: every numeric -1 sorts in reverse insertion order, and
# a $natural sort matching a $natural hint is accepted.
REVERSED = [{"_id": 2, "a": 20}, {"_id": 1, "a": 10}]
FIND_SORT_ACCEPTED_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        "natural_sort_int_minus_one",
        docs=DOCS,
        command=lambda ctx: {"find": ctx.collection, "sort": {"$natural": -1}},
        expected=REVERSED,
        msg="find should return documents in reverse insertion order for an int -1",
    ),
    CommandTestCase(
        "natural_sort_long_minus_one",
        docs=DOCS,
        command=lambda ctx: {"find": ctx.collection, "sort": {"$natural": Int64(-1)}},
        expected=REVERSED,
        msg="find should return documents in reverse insertion order for a long -1",
    ),
    CommandTestCase(
        "natural_sort_double_minus_one",
        docs=DOCS,
        command=lambda ctx: {"find": ctx.collection, "sort": {"$natural": -1.0}},
        expected=REVERSED,
        msg="find should return documents in reverse insertion order for a double -1",
    ),
    CommandTestCase(
        "natural_sort_decimal_minus_one",
        docs=DOCS,
        command=lambda ctx: {"find": ctx.collection, "sort": {"$natural": Decimal128("-1")}},
        expected=REVERSED,
        msg="find should return documents in reverse insertion order for a Decimal128 -1",
    ),
    CommandTestCase(
        "natural_sort_with_matching_natural_hint",
        docs=DOCS,
        command=lambda ctx: {
            "find": ctx.collection,
            "sort": {"$natural": -1},
            "hint": {"$natural": -1},
        },
        expected=REVERSED,
        msg="find should accept a $natural sort with a $natural hint of the same direction",
    ),
]


@pytest.mark.parametrize("test", pytest_params(FIND_SORT_ERROR_TESTS))
def test_find_sort_errors(database_client, collection, test):
    """Test find command sort key errors."""
    collection = test.prepare(database_client, collection)
    ctx = CommandContext.from_collection(collection)
    result = execute_command(collection, test.build_command(ctx))
    assertResult(result, error_code=test.error_code, msg=test.msg)


@pytest.mark.parametrize("test", pytest_params(FIND_SORT_ACCEPTED_TESTS))
def test_find_sort_accepted(database_client, collection, test):
    """Test find command accepted $natural sort values."""
    collection = test.prepare(database_client, collection)
    ctx = CommandContext.from_collection(collection)
    result = execute_command(collection, test.build_command(ctx))
    assertResult(result, expected=test.build_expected(ctx), msg=test.msg)
