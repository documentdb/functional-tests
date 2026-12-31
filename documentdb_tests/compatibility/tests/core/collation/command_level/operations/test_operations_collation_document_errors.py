"""Tests for the rejection of an invalid collation document on a read command.

Every class of invalid collation document runs on aggregate with an empty
pipeline: unknown fields, an unknown locale, strength out of range, options of
the wrong type, unknown option values and an unknown version. find and
distinct each check two of the classes.
"""

from __future__ import annotations

import pytest

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import (
    BAD_VALUE_ERROR,
    INCOMPATIBLE_COLLATION_VERSION_ERROR,
    TYPE_MISMATCH_ERROR,
    UNRECOGNIZED_COMMAND_FIELD_ERROR,
)
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

DOCS = [{"_id": 1, "a": "x"}]


# Property [Unknown Collation Field]: a collation document with a field that
# is not a collation option is rejected, with or without a locale.
UNKNOWN_FIELD_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        "aggregate_collation_unknown_field_rejected",
        docs=DOCS,
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [],
            "cursor": {},
            "collation": {"notAnOption": 1},
        },
        error_code=UNRECOGNIZED_COMMAND_FIELD_ERROR,
        msg="Should reject an unknown collation field with error 40415",
    ),
    CommandTestCase(
        "aggregate_collation_unknown_field_with_locale_rejected",
        docs=DOCS,
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [],
            "cursor": {},
            "collation": {"locale": "en", "notAnOption": True},
        },
        error_code=UNRECOGNIZED_COMMAND_FIELD_ERROR,
        msg="Should reject an unknown collation field next to a locale with error 40415",
    ),
    CommandTestCase(
        "aggregate_collation_simple_locale_unknown_field_rejected",
        docs=DOCS,
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [],
            "cursor": {},
            "collation": {"locale": "simple", "notAnOption": 1},
        },
        error_code=UNRECOGNIZED_COMMAND_FIELD_ERROR,
        msg="Should reject an unknown collation field next to the simple locale with error 40415",
    ),
    CommandTestCase(
        "find_collation_unknown_field_rejected",
        docs=DOCS,
        command=lambda ctx: {"find": ctx.collection, "filter": {}, "collation": {"notAnOption": 1}},
        error_code=UNRECOGNIZED_COMMAND_FIELD_ERROR,
        msg="Should reject an unknown collation field on find with error 40415",
    ),
    CommandTestCase(
        "distinct_collation_unknown_field_rejected",
        docs=DOCS,
        command=lambda ctx: {
            "distinct": ctx.collection,
            "key": "a",
            "collation": {"notAnOption": 1},
        },
        error_code=UNRECOGNIZED_COMMAND_FIELD_ERROR,
        msg="Should reject an unknown collation field on distinct with error 40415",
    ),
]

# Property [Collation Locale]: a locale that does not exist is rejected.
LOCALE_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        "aggregate_collation_invalid_locale_rejected",
        docs=DOCS,
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [],
            "cursor": {},
            "collation": {"locale": "zz_QQ"},
        },
        error_code=BAD_VALUE_ERROR,
        msg="Should reject an unknown locale with error 2",
    ),
]

# Property [Collation Strength Range]: a strength above the highest level is
# rejected, also with the simple locale.
STRENGTH_RANGE_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        "aggregate_collation_strength_above_max_rejected",
        docs=DOCS,
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [],
            "cursor": {},
            "collation": {"locale": "en", "strength": 10},
        },
        error_code=BAD_VALUE_ERROR,
        msg="Should reject strength 10 with error 2",
    ),
    CommandTestCase(
        "aggregate_collation_simple_locale_strength_above_max_rejected",
        docs=DOCS,
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [],
            "cursor": {},
            "collation": {"locale": "simple", "strength": 8},
        },
        error_code=BAD_VALUE_ERROR,
        msg="Should reject strength 8 with the simple locale with error 2",
    ),
    CommandTestCase(
        "find_collation_strength_above_max_rejected",
        docs=DOCS,
        command=lambda ctx: {
            "find": ctx.collection,
            "filter": {},
            "collation": {"locale": "en", "strength": 10},
        },
        error_code=BAD_VALUE_ERROR,
        msg="Should reject strength 10 on find with error 2",
    ),
    CommandTestCase(
        "distinct_collation_strength_above_max_rejected",
        docs=DOCS,
        command=lambda ctx: {
            "distinct": ctx.collection,
            "key": "a",
            "collation": {"locale": "en", "strength": 10},
        },
        error_code=BAD_VALUE_ERROR,
        msg="Should reject strength 10 on distinct with error 2",
    ),
]

# Property [Collation Option Type]: a collation option of the wrong type is
# rejected.
OPTION_TYPE_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        "aggregate_collation_strength_string_rejected",
        docs=DOCS,
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [],
            "cursor": {},
            "collation": {"locale": "en", "strength": "high"},
        },
        error_code=TYPE_MISMATCH_ERROR,
        msg="Should reject a string strength with error 14",
    ),
    CommandTestCase(
        "aggregate_collation_numeric_ordering_string_rejected",
        docs=DOCS,
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [],
            "cursor": {},
            "collation": {"locale": "en", "numericOrdering": "yes"},
        },
        error_code=TYPE_MISMATCH_ERROR,
        msg="Should reject a string numericOrdering with error 14",
    ),
    CommandTestCase(
        "aggregate_collation_case_level_int_rejected",
        docs=DOCS,
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [],
            "cursor": {},
            "collation": {"locale": "en", "caseLevel": 1},
        },
        error_code=TYPE_MISMATCH_ERROR,
        msg="Should reject an int caseLevel with error 14",
    ),
    CommandTestCase(
        "aggregate_collation_backwards_string_rejected",
        docs=DOCS,
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [],
            "cursor": {},
            "collation": {"locale": "fr", "backwards": "true"},
        },
        error_code=TYPE_MISMATCH_ERROR,
        msg="Should reject a string backwards with error 14",
    ),
    CommandTestCase(
        "aggregate_collation_normalization_string_rejected",
        docs=DOCS,
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [],
            "cursor": {},
            "collation": {"locale": "en", "normalization": "on"},
        },
        error_code=TYPE_MISMATCH_ERROR,
        msg="Should reject a string normalization with error 14",
    ),
    CommandTestCase(
        "aggregate_collation_version_double_rejected",
        docs=DOCS,
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [],
            "cursor": {},
            "collation": {"locale": "en", "version": 1.5},
        },
        error_code=TYPE_MISMATCH_ERROR,
        msg="Should reject a double version with error 14",
    ),
]

# Property [Collation Option Value]: a string option with a value outside its
# allowed set is rejected.
OPTION_VALUE_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        "aggregate_collation_case_first_invalid_rejected",
        docs=DOCS,
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [],
            "cursor": {},
            "collation": {"locale": "en", "caseFirst": "middle"},
        },
        error_code=BAD_VALUE_ERROR,
        msg="Should reject an unknown caseFirst value with error 2",
    ),
    CommandTestCase(
        "aggregate_collation_alternate_invalid_rejected",
        docs=DOCS,
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [],
            "cursor": {},
            "collation": {"locale": "en", "alternate": "ignore"},
        },
        error_code=BAD_VALUE_ERROR,
        msg="Should reject an unknown alternate value with error 2",
    ),
    CommandTestCase(
        "aggregate_collation_max_variable_invalid_rejected",
        docs=DOCS,
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [],
            "cursor": {},
            "collation": {"locale": "en", "maxVariable": "digits"},
        },
        error_code=BAD_VALUE_ERROR,
        msg="Should reject an unknown maxVariable value with error 2",
    ),
]

# Property [Collation Version]: a version string that does not match the
# collator's version is rejected.
VERSION_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        "aggregate_collation_version_unknown_rejected",
        docs=DOCS,
        command=lambda ctx: {
            "aggregate": ctx.collection,
            "pipeline": [],
            "cursor": {},
            "collation": {"locale": "en", "version": "0.0"},
        },
        error_code=INCOMPATIBLE_COLLATION_VERSION_ERROR,
        msg="Should reject an unknown version string with error 161",
    ),
]

ALL_TESTS = (
    UNKNOWN_FIELD_TESTS
    + LOCALE_TESTS
    + STRENGTH_RANGE_TESTS
    + OPTION_TYPE_TESTS
    + OPTION_VALUE_TESTS
    + VERSION_TESTS
)


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_collation_document_errors(database_client, collection, test):
    """Test the rejection of an invalid collation document on a read command."""
    collection = test.prepare(database_client, collection)
    ctx = CommandContext.from_collection(collection)
    result = execute_command(collection, test.build_command(ctx))
    assertResult(
        result,
        expected=test.build_expected(ctx),
        error_code=test.error_code,
        msg=test.msg,
    )
