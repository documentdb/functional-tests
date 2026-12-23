"""Tests for find min and max errors: the hint requirement, bound document type and keys,
bound order, collation (with the simple collation accepted on a plain index) and views."""

from __future__ import annotations

from typing import Any

import pytest
from pymongo import IndexModel

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import (
    BAD_VALUE_ERROR,
    CANNOT_USE_MIN_MAX_ERROR,
    MIN_MAX_FIELD_MISMATCH_ERROR,
    MIN_NOT_BEFORE_MAX_ERROR,
    NO_QUERY_EXECUTION_PLANS_ERROR,
    TYPE_MISMATCH_ERROR,
    UNRECOGNIZED_EXPRESSION_ERROR,
)
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.target_collection import ViewCollection

D2: list[dict[str, Any]] = [
    {"_id": 10 * x + y, "x": x, "y": y} for x in range(1, 4) for y in range(1, 4)
]
S5: list[dict[str, Any]] = [{"_id": i, "x": i} for i in range(1, 6)]
STR2_DOCS: list[dict[str, Any]] = [{"_id": 1, "s": "a"}, {"_id": 2, "s": "B"}]

# Property [Hint Requirement]: min and max need a hint that names an index, not a natural scan.
HINT_REQUIREMENT_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        "no_hint",
        docs=S5,
        indexes=[IndexModel([("x", 1)])],
        command=lambda ctx: {"find": ctx.collection, "min": {"x": 1}, "max": {"x": 3}},
        error_code=NO_QUERY_EXECUTION_PLANS_ERROR,
        msg="Min and max without a hint should be rejected with error 291.",
    ),
    CommandTestCase(
        "empty_hint",
        docs=S5,
        indexes=[IndexModel([("x", 1)])],
        command=lambda ctx: {"find": ctx.collection, "hint": {}, "min": {"x": 1}},
        error_code=NO_QUERY_EXECUTION_PLANS_ERROR,
        msg="Min with an empty hint should be rejected with error 291.",
    ),
    CommandTestCase(
        "natural_hint",
        docs=S5,
        indexes=[IndexModel([("x", 1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"$natural": 1},
            "min": {"x": 1},
            "max": {"x": 3},
        },
        error_code=NO_QUERY_EXECUTION_PLANS_ERROR,
        msg="Min and max with a natural hint should be rejected with error 291.",
    ),
    CommandTestCase(
        "natural_hint_desc",
        docs=S5,
        indexes=[IndexModel([("x", 1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"$natural": -1},
            "min": {"x": 1},
            "max": {"x": 3},
        },
        error_code=NO_QUERY_EXECUTION_PLANS_ERROR,
        msg="Min and max with a reverse natural hint should be rejected with error 291.",
    ),
    CommandTestCase(
        "natural_sort",
        docs=S5,
        indexes=[IndexModel([("x", 1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "sort": {"$natural": 1},
            "min": {"x": 1},
            "max": {"x": 3},
        },
        error_code=NO_QUERY_EXECUTION_PLANS_ERROR,
        msg="Min and max with a natural sort should be rejected with error 291.",
    ),
]

# Property [Hint Must Name An Index]: a hint that matches no index fails before the bounds are read.
HINT_MUST_NAME_AN_INDEX_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        "hint_no_index",
        docs=S5,
        indexes=[IndexModel([("x", 1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"y": 1},
            "min": {"x": 1},
            "max": {"x": 3},
        },
        error_code=BAD_VALUE_ERROR,
        msg="Min and max with a hint that matches no index should be rejected with error 2.",
    ),
]

# Property [Bound Document Type]: min and max must be documents.
BOUND_DOCUMENT_TYPE_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        "bound_type_min",
        docs=S5,
        indexes=[IndexModel([("x", 1)])],
        command=lambda ctx: {"find": ctx.collection, "hint": {"x": 1}, "min": 5},
        error_code=TYPE_MISMATCH_ERROR,
        msg="A number as min should be rejected with error 14.",
    ),
    CommandTestCase(
        "bound_type_max",
        docs=S5,
        indexes=[IndexModel([("x", 1)])],
        command=lambda ctx: {"find": ctx.collection, "hint": {"x": 1}, "max": None},
        error_code=TYPE_MISMATCH_ERROR,
        msg="Null as max should be rejected with error 14.",
    ),
]

# Property [Bound Keys Must Match The Index]: every index key, in index order, and no other key.
BOUND_KEYS_MUST_MATCH_THE_INDEX_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        "keys_wrong_key",
        docs=S5,
        indexes=[IndexModel([("x", 1)])],
        command=lambda ctx: {"find": ctx.collection, "hint": {"x": 1}, "min": {"y": 1}},
        error_code=CANNOT_USE_MIN_MAX_ERROR,
        msg="A bound on a key the index lacks should be rejected with error 51174.",
    ),
    CommandTestCase(
        "keys_missing_later_key",
        docs=D2,
        indexes=[IndexModel([("x", 1), ("y", -1)])],
        command=lambda ctx: {"find": ctx.collection, "hint": {"x": 1, "y": -1}, "min": {"x": 1}},
        error_code=CANNOT_USE_MIN_MAX_ERROR,
        msg="A bound missing a later index key should be rejected with error 51174.",
    ),
    CommandTestCase(
        "keys_extra_key",
        docs=D2,
        indexes=[IndexModel([("x", 1), ("y", -1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"x": 1, "y": -1},
            "min": {"x": 1, "y": 1, "z": 1},
        },
        error_code=CANNOT_USE_MIN_MAX_ERROR,
        msg="A bound with a key beyond the index should be rejected with error 51174.",
    ),
    CommandTestCase(
        "keys_reordered",
        docs=D2,
        indexes=[IndexModel([("x", 1), ("y", -1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"x": 1, "y": -1},
            "min": {"y": 1, "x": 1},
        },
        error_code=CANNOT_USE_MIN_MAX_ERROR,
        msg="A bound listing the keys out of index order should be rejected with error 51174.",
    ),
    CommandTestCase(
        "keys_dotted_not_in_index",
        docs=D2,
        indexes=[IndexModel([("x", 1), ("y", -1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"x": 1, "y": -1},
            "min": {"x.k": 1, "y": 1},
        },
        error_code=CANNOT_USE_MIN_MAX_ERROR,
        msg="A bound on a dotted path the index lacks should be rejected with error 51174.",
    ),
    CommandTestCase(
        "keys_text_index_by_name",
        docs=[{"_id": 1, "t": "a b"}],
        indexes=[IndexModel([("t", "text")])],
        command=lambda ctx: {"find": ctx.collection, "hint": "t_text", "min": {"t": "a"}},
        error_code=CANNOT_USE_MIN_MAX_ERROR,
        msg="A bound on a text index should be rejected with error 51174.",
    ),
    CommandTestCase(
        "keys_names_differ",
        docs=D2,
        indexes=[IndexModel([("x", 1), ("y", 1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"x": 1, "y": 1},
            "min": {"x": 1, "y": 1},
            "max": {"x": 2, "z": 1},
        },
        error_code=MIN_MAX_FIELD_MISMATCH_ERROR,
        msg="Min and max naming different keys should be rejected with error 51176.",
    ),
    CommandTestCase(
        "keys_count_differ",
        docs=D2,
        indexes=[IndexModel([("x", 1), ("y", 1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"x": 1, "y": 1},
            "min": {"x": 1, "y": 1},
            "max": {"x": 2},
        },
        error_code=MIN_MAX_FIELD_MISMATCH_ERROR,
        msg="Min and max with different key counts should be rejected with error 51176.",
    ),
]

# Property [Min Must Come Before Max]: the first differing key, in its own direction, decides.
MIN_MUST_COME_BEFORE_MAX_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        "order_equal_single",
        docs=S5,
        indexes=[IndexModel([("x", 1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"x": 1},
            "min": {"x": 2},
            "max": {"x": 2},
        },
        error_code=MIN_NOT_BEFORE_MAX_ERROR,
        msg="Equal min and max should be rejected with error 51175.",
    ),
    CommandTestCase(
        "order_equal_compound",
        docs=D2,
        indexes=[IndexModel([("x", 1), ("y", -1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"x": 1, "y": -1},
            "min": {"x": 2, "y": 2},
            "max": {"x": 2, "y": 2},
        },
        error_code=MIN_NOT_BEFORE_MAX_ERROR,
        msg="Equal compound min and max should be rejected with error 51175.",
    ),
    CommandTestCase(
        "order_reversed_first_asc",
        docs=S5,
        indexes=[IndexModel([("x", 1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"x": 1},
            "min": {"x": 4},
            "max": {"x": 2},
        },
        error_code=MIN_NOT_BEFORE_MAX_ERROR,
        msg="Min above max on an ascending key should be rejected with error 51175.",
    ),
    CommandTestCase(
        "order_reversed_first_desc",
        docs=S5,
        indexes=[IndexModel([("x", -1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"x": -1},
            "min": {"x": 2},
            "max": {"x": 4},
        },
        error_code=MIN_NOT_BEFORE_MAX_ERROR,
        msg="Min below max on a descending key should be rejected with error 51175.",
    ),
    CommandTestCase(
        "order_reversed_later_desc",
        docs=D2,
        indexes=[IndexModel([("x", 1), ("y", -1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"x": 1, "y": -1},
            "min": {"x": 2, "y": 1},
            "max": {"x": 2, "y": 3},
        },
        error_code=MIN_NOT_BEFORE_MAX_ERROR,
        msg=(
            "Min below max on a descending later key with an equal first key should be "
            "rejected with error 51175."
        ),
    ),
    CommandTestCase(
        "order_reversed_later_asc",
        docs=D2,
        indexes=[IndexModel([("x", -1), ("y", 1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"x": -1, "y": 1},
            "min": {"x": 2, "y": 3},
            "max": {"x": 2, "y": 1},
        },
        error_code=MIN_NOT_BEFORE_MAX_ERROR,
        msg=(
            "Min above max on an ascending later key with an equal first key should be "
            "rejected with error 51175."
        ),
    ),
]

# Property [Collation Must Match The Index]: the command and index collations must be the same.
COLLATION_MUST_MATCH_THE_INDEX_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        "collation_index_collation_command_none",
        docs=STR2_DOCS,
        indexes=[IndexModel([("s", 1)], collation={"locale": "en", "strength": 2})],
        command=lambda ctx: {"find": ctx.collection, "hint": {"s": 1}, "min": {"s": "a"}},
        error_code=CANNOT_USE_MIN_MAX_ERROR,
        msg="A collated index without the command collation should be rejected with error 51174.",
    ),
    CommandTestCase(
        "collation_plain_index_command_collation",
        docs=STR2_DOCS,
        indexes=[IndexModel([("s", 1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"s": 1},
            "min": {"s": "a"},
            "collation": {"locale": "en", "strength": 2},
        },
        error_code=CANNOT_USE_MIN_MAX_ERROR,
        msg="A plain index with a command collation should be rejected with error 51174.",
    ),
    CommandTestCase(
        "collation_different_strength",
        docs=STR2_DOCS,
        indexes=[IndexModel([("s", 1)], collation={"locale": "en", "strength": 2})],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"s": 1},
            "min": {"s": "a"},
            "collation": {"locale": "en", "strength": 3},
        },
        error_code=CANNOT_USE_MIN_MAX_ERROR,
        msg=(
            "A command collation of another strength than the index should be rejected "
            "with error 51174."
        ),
    ),
    CommandTestCase(
        "collation_simple_on_plain_index",
        docs=STR2_DOCS,
        indexes=[IndexModel([("s", 1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"s": 1},
            "min": {"s": "a"},
            "collation": {"locale": "simple"},
        },
        expected=[{"_id": 1, "s": "a"}],
        msg="The simple collation on a plain index should be accepted.",
    ),
]

# Property [Collection Variants]: min and max are rejected on a view.
COLLECTION_VARIANTS_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        "view",
        target_collection=ViewCollection(),
        docs=S5,
        indexes=[IndexModel([("x", 1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"x": 1},
            "min": {"x": 1},
            "max": {"x": 3},
        },
        error_code=UNRECOGNIZED_EXPRESSION_ERROR,
        msg="Min and max on a view should be rejected with error 168.",
    ),
]

TEST_FIND_MIN_MAX_ERRORS_TESTS = (
    HINT_REQUIREMENT_TESTS
    + HINT_MUST_NAME_AN_INDEX_TESTS
    + BOUND_DOCUMENT_TYPE_TESTS
    + BOUND_KEYS_MUST_MATCH_THE_INDEX_TESTS
    + MIN_MUST_COME_BEFORE_MAX_TESTS
    + COLLATION_MUST_MATCH_THE_INDEX_TESTS
    + COLLECTION_VARIANTS_TESTS
)


@pytest.mark.parametrize("test", pytest_params(TEST_FIND_MIN_MAX_ERRORS_TESTS))
def test_find_min_max_errors(database_client, collection, test):
    """Test find min and max errors."""
    collection = test.prepare(database_client, collection)
    ctx = CommandContext.from_collection(collection)
    result = execute_command(collection, test.build_command(ctx))
    assertResult(
        result,
        expected=test.build_expected(ctx),
        error_code=test.error_code,
        msg=test.msg,
    )
