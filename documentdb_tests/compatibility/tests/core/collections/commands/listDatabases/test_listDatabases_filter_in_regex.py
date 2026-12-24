"""Tests for listDatabases filters whose $in or $nin list holds regex values.

Covers two regexes, a regex next to a string, the i regex option, $nin with
two regexes, $not with a regex next to a regex, and an invalid pattern in $in
and in $nin. Every filter names only the test's own database.
"""

import re

import pytest
from bson import Regex

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import REGEX_COMPILE_ERROR
from documentdb_tests.framework.executor import execute_admin_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.property_checks import Eq, Len, NotContains


def _exact(name: str, options: str = "") -> Regex:
    """Return a regex that matches exactly the given name."""
    return Regex(f"^{re.escape(name)}$", options)


def _only_database(ctx: CommandContext) -> dict:
    """Successful reply that lists the test database and nothing else."""
    return {
        "ok": Eq(1.0),
        "databases": Len(1),
        "databases.0.name": Eq(ctx.database),
    }


# Property [Filter In Regex]: regex elements of an $in list match the
# database names that each pattern matches, together with the other
# elements of the list.
FILTER_IN_REGEX_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        command=lambda ctx: {
            "listDatabases": 1,
            "filter": {"name": {"$in": [_exact("no_such_db"), _exact(ctx.database)]}},
        },
        expected=_only_database,
        msg="$in with two regexes should return the database the second regex matches",
        id="in_two_regexes",
    ),
    CommandTestCase(
        command=lambda ctx: {
            "listDatabases": 1,
            "filter": {"name": {"$in": [_exact(ctx.database), "no_such_db"]}},
        },
        expected=_only_database,
        msg="$in with a regex and a string should return the database the regex matches",
        id="in_regex_and_string_element",
    ),
    CommandTestCase(
        command=lambda ctx: {
            "listDatabases": 1,
            "filter": {"name": {"$in": [_exact(ctx.database.upper(), "i")]}},
        },
        expected=_only_database,
        msg="$in with an upper-case regex and option i should match the lower-case name",
        id="in_regex_case_insensitive",
    ),
]

# Property [Filter Nin Regex]: regex elements of a $nin list remove the
# database names that each pattern matches.
FILTER_NIN_REGEX_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        command=lambda ctx: {
            "listDatabases": 1,
            "filter": {"name": {"$nin": [_exact("no_such_db"), _exact(ctx.database)]}},
        },
        expected=lambda ctx: {
            "ok": Eq(1.0),
            "databases": NotContains("name", ctx.database),
        },
        msg="$nin with two regexes should exclude the database the second regex matches",
        id="nin_regex_excludes_match",
    ),
]

# Property [Filter Not Regex]: $not with a regex, next to a regex
# equality in $and, removes only the names the negated pattern matches.
FILTER_NOT_REGEX_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        command=lambda ctx: {
            "listDatabases": 1,
            "filter": {
                "$and": [
                    {"name": {"$not": _exact("no_such_db")}},
                    {"name": _exact(ctx.database)},
                ],
            },
        },
        expected=_only_database,
        msg="$not with a regex that matches another name should keep the database",
        id="and_not_regex_with_regex",
    ),
]

# Property [Filter Regex Errors]: an invalid pattern in an $in or $nin
# list is rejected with a regex compile error.
FILTER_REGEX_ERROR_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        command={"listDatabases": 1, "filter": {"name": {"$in": [Regex("(")]}}},
        error_code=REGEX_COMPILE_ERROR,
        msg="$in with an unclosed group in a regex should fail with a regex compile error",
        id="in_regex_invalid_pattern",
    ),
    CommandTestCase(
        command={"listDatabases": 1, "filter": {"name": {"$nin": [Regex("[")]}}},
        error_code=REGEX_COMPILE_ERROR,
        msg="$nin with an unclosed class in a regex should fail with a regex compile error",
        id="nin_regex_invalid_pattern",
    ),
]

FILTER_IN_REGEX_ALL_TESTS: list[CommandTestCase] = (
    FILTER_IN_REGEX_TESTS
    + FILTER_NIN_REGEX_TESTS
    + FILTER_NOT_REGEX_TESTS
    + FILTER_REGEX_ERROR_TESTS
)


@pytest.mark.collection_mgmt
@pytest.mark.parametrize("test", pytest_params(FILTER_IN_REGEX_ALL_TESTS))
def test_listDatabases_filter_in_regex(collection, test):
    """Test listDatabases filters with regex values in $in and $nin."""
    ctx = CommandContext.from_collection(collection)
    collection.database.create_collection(collection.name)
    result = execute_admin_command(collection, test.build_command(ctx))
    assertResult(
        result,
        expected=test.build_expected(ctx),
        error_code=test.error_code,
        msg=test.msg,
        raw_res=True,
    )
