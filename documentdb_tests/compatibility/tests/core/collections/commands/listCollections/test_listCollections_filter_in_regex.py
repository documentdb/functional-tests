"""Tests for listCollections filters whose $in or $nin list holds regex values.

Covers one regex, two regexes, a regex next to a string, the i and x regex
options, a regex that matches nothing, $nin with a regex, $nin with a regex
under authorizedCollections, and an invalid pattern in $in and in $nin.
"""

import pytest
from bson import Regex

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import REGEX_COMPILE_ERROR
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.property_checks import Contains, Eq, Len, NotContains
from documentdb_tests.framework.target_collection import SiblingCollection

# Property [Filter In Regex]: a regex element of an $in list matches the
# collection names that the pattern matches, together with the other
# elements of the list.
FILTER_IN_REGEX_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        docs=[{"_id": 1}],
        command=lambda ctx: {
            "listCollections": 1,
            "filter": {"name": {"$in": [Regex(f"^{ctx.collection}$")]}},
        },
        expected=lambda ctx: {
            "cursor.firstBatch": Len(1),
            "cursor.firstBatch.0.name": Eq(ctx.collection),
        },
        msg="$in with an anchored regex should return only the matching collection",
        id="in_regex_exact_name",
    ),
    CommandTestCase(
        docs=[{"_id": 1}],
        command=lambda ctx: {
            "listCollections": 1,
            "filter": {
                "name": {"$in": [Regex("^no_such_prefix"), Regex(f"^{ctx.collection}$")]},
            },
        },
        expected=lambda ctx: {
            "cursor.firstBatch": Len(1),
            "cursor.firstBatch.0.name": Eq(ctx.collection),
        },
        msg="$in with two regexes should return the collection the second regex matches",
        id="in_two_regexes_second_matches",
    ),
    CommandTestCase(
        docs=[{"_id": 1}],
        command=lambda ctx: {
            "listCollections": 1,
            "filter": {"name": {"$in": [Regex(f"^{ctx.collection}$"), "other_name"]}},
        },
        expected=lambda ctx: {
            "cursor.firstBatch": Len(1),
            "cursor.firstBatch.0.name": Eq(ctx.collection),
        },
        msg="$in with a regex and a string should return the collection the regex matches",
        id="in_regex_and_string_element",
    ),
    CommandTestCase(
        docs=[{"_id": 1}],
        command=lambda ctx: {
            "listCollections": 1,
            "filter": {"name": {"$in": [Regex(f"^{ctx.collection.upper()}$", "i")]}},
        },
        expected=lambda ctx: {
            "cursor.firstBatch": Len(1),
            "cursor.firstBatch.0.name": Eq(ctx.collection),
        },
        msg="$in with an upper-case regex and option i should match the lower-case name",
        id="in_regex_case_insensitive",
    ),
    CommandTestCase(
        docs=[{"_id": 1}],
        command=lambda ctx: {
            "listCollections": 1,
            "filter": {"name": {"$in": [Regex(f"^ {ctx.collection} $", "x")]}},
        },
        expected=lambda ctx: {
            "cursor.firstBatch": Len(1),
            "cursor.firstBatch.0.name": Eq(ctx.collection),
        },
        msg="$in with option x should ignore the spaces in the pattern and match the name",
        id="in_regex_extended_option",
    ),
    CommandTestCase(
        docs=[{"_id": 1}],
        command={
            "listCollections": 1,
            "filter": {"name": {"$in": [Regex("^no_such_prefix")]}},
        },
        expected={"cursor.firstBatch": Len(0)},
        msg="$in with a regex that matches no name should return no collection",
        id="in_regex_no_match",
    ),
]

# Property [Filter Nin Regex]: a regex element of a $nin list removes the
# collection names that the pattern matches.
FILTER_NIN_REGEX_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        docs=[{"_id": 1}],
        command=lambda ctx: {
            "listCollections": 1,
            "filter": {"name": {"$nin": [Regex(f"^{ctx.collection}$")]}},
        },
        siblings=[SiblingCollection(suffix="_other")],
        expected=lambda ctx: {
            "cursor.firstBatch": [
                NotContains("name", ctx.collection),
                Contains("name", f"{ctx.collection}_other"),
            ],
        },
        msg="$nin with an anchored regex should exclude only the matching collection",
        id="nin_regex_excludes_match",
    ),
    CommandTestCase(
        docs=[{"_id": 1}],
        command=lambda ctx: {
            "listCollections": 1,
            "authorizedCollections": True,
            "filter": {"name": {"$nin": [Regex(f"^{ctx.collection}$")]}},
        },
        siblings=[SiblingCollection(suffix="_other")],
        expected=lambda ctx: {
            "cursor.firstBatch": [
                NotContains("name", ctx.collection),
                Contains("name", f"{ctx.collection}_other"),
            ],
        },
        msg=(
            "$nin with a regex should exclude only the matching collection"
            " with authorizedCollections"
        ),
        id="nin_regex_with_authorized_collections",
    ),
]

# Property [Filter Regex Errors]: an invalid pattern in an $in or $nin
# list is rejected with a regex compile error.
FILTER_REGEX_ERROR_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        docs=[{"_id": 1}],
        command={"listCollections": 1, "filter": {"name": {"$in": [Regex("(")]}}},
        error_code=REGEX_COMPILE_ERROR,
        msg="$in with an unclosed group in a regex should fail with a regex compile error",
        id="in_regex_invalid_pattern",
    ),
    CommandTestCase(
        docs=[{"_id": 1}],
        command={"listCollections": 1, "filter": {"name": {"$nin": [Regex("[")]}}},
        error_code=REGEX_COMPILE_ERROR,
        msg="$nin with an unclosed class in a regex should fail with a regex compile error",
        id="nin_regex_invalid_pattern",
    ),
]

FILTER_IN_REGEX_ALL_TESTS: list[CommandTestCase] = (
    FILTER_IN_REGEX_TESTS + FILTER_NIN_REGEX_TESTS + FILTER_REGEX_ERROR_TESTS
)


@pytest.mark.collection_mgmt
@pytest.mark.parametrize("test", pytest_params(FILTER_IN_REGEX_ALL_TESTS))
def test_listCollections_filter_in_regex(database_client, collection, test):
    """Test listCollections filters with regex values in $in and $nin."""
    target = test.prepare(database_client, collection)
    ctx = CommandContext.from_collection(target)
    result = execute_command(collection, test.build_command(ctx))
    assertResult(
        result,
        expected=test.build_expected(ctx),
        error_code=test.error_code,
        msg=test.msg,
        raw_res=True,
    )
