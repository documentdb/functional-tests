"""
Tests for the collation that a view applies and enforces.
"""

from dataclasses import dataclass
from typing import Any, Callable, Optional

import pytest

from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import (
    OPTION_NOT_SUPPORTED_ON_VIEW_ERROR,
)
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_case import BaseTestCase


@dataclass(frozen=True)
class CollectionLevelViewCollationRulesCase(BaseTestCase):
    """Test case: setup documents, setup commands, the command under test, an optional read."""

    docs: Optional[list] = None
    steps: tuple = ()
    command: Optional[Callable[[str], Any]] = None
    check: Optional[Callable[[str], Any]] = None
    raw: bool = False
    post: Optional[Callable[[Any], Any]] = None
    props: bool = False


# Property [View Collation Rules]: A view applies its own collation to every read command and
# rejects reads and sources with another collation.
TESTS: list[CollectionLevelViewCollationRulesCase] = [
    CollectionLevelViewCollationRulesCase(
        "find_without_collation_uses_view_collation",
        docs=[
            {"_id": 1, "a": "Abc"},
            {"_id": 2, "a": "abc"},
            {"_id": 3, "a": "ABC"},
            {"_id": 4, "a": "b"},
        ],
        steps=(
            lambda c: {
                "create": c + "_v",
                "viewOn": c,
                "pipeline": [],
                "collation": {"locale": "en", "strength": 2},
            },
        ),
        command=lambda c: {"find": c + "_v", "filter": {"a": "abc"}, "sort": {"_id": 1}},
        expected=[{"_id": 1, "a": "Abc"}, {"_id": 2, "a": "abc"}, {"_id": 3, "a": "ABC"}],
        msg=(
            "Should run find on a strength-2 view with the view's collation when none " "is given"
        ),
    ),
    CollectionLevelViewCollationRulesCase(
        "find_with_same_collation_accepted",
        docs=[
            {"_id": 1, "a": "Abc"},
            {"_id": 2, "a": "abc"},
            {"_id": 3, "a": "ABC"},
            {"_id": 4, "a": "b"},
        ],
        steps=(
            lambda c: {
                "create": c + "_v",
                "viewOn": c,
                "pipeline": [],
                "collation": {"locale": "en", "strength": 2},
            },
        ),
        command=lambda c: {
            "find": c + "_v",
            "filter": {"a": "abc"},
            "sort": {"_id": 1},
            "collation": {"locale": "en", "strength": 2},
        },
        expected=[{"_id": 1, "a": "Abc"}, {"_id": 2, "a": "abc"}, {"_id": 3, "a": "ABC"}],
        msg="Should accept find on a view with the view's own collation",
    ),
    CollectionLevelViewCollationRulesCase(
        "find_with_other_collation_rejected",
        docs=[
            {"_id": 1, "a": "Abc"},
            {"_id": 2, "a": "abc"},
            {"_id": 3, "a": "ABC"},
            {"_id": 4, "a": "b"},
        ],
        steps=(
            lambda c: {
                "create": c + "_v",
                "viewOn": c,
                "pipeline": [],
                "collation": {"locale": "en", "strength": 2},
            },
        ),
        command=lambda c: {
            "find": c + "_v",
            "filter": {"a": "abc"},
            "sort": {"_id": 1},
            "collation": {"locale": "fr"},
        },
        error_code=OPTION_NOT_SUPPORTED_ON_VIEW_ERROR,
        msg="Should reject find on a view with a different collation",
    ),
    CollectionLevelViewCollationRulesCase(
        "find_with_simple_collation_rejected",
        docs=[
            {"_id": 1, "a": "Abc"},
            {"_id": 2, "a": "abc"},
            {"_id": 3, "a": "ABC"},
            {"_id": 4, "a": "b"},
        ],
        steps=(
            lambda c: {
                "create": c + "_v",
                "viewOn": c,
                "pipeline": [],
                "collation": {"locale": "en", "strength": 2},
            },
        ),
        command=lambda c: {
            "find": c + "_v",
            "filter": {"a": "abc"},
            "sort": {"_id": 1},
            "collation": {"locale": "simple"},
        },
        error_code=OPTION_NOT_SUPPORTED_ON_VIEW_ERROR,
        msg="Should reject find on a collated view with the simple collation",
    ),
    CollectionLevelViewCollationRulesCase(
        "find_on_simple_view_without_collation_accepted",
        docs=[
            {"_id": 1, "a": "Abc"},
            {"_id": 2, "a": "abc"},
            {"_id": 3, "a": "ABC"},
            {"_id": 4, "a": "b"},
        ],
        steps=(lambda c: {"create": c + "_s", "viewOn": c, "pipeline": []},),
        command=lambda c: {"find": c + "_s", "filter": {"a": "abc"}, "sort": {"_id": 1}},
        expected=[{"_id": 2, "a": "abc"}],
        msg=("Should accept find on a view without collation when no collation is " "given"),
    ),
    CollectionLevelViewCollationRulesCase(
        "find_on_simple_view_with_other_collation_rejected",
        docs=[
            {"_id": 1, "a": "Abc"},
            {"_id": 2, "a": "abc"},
            {"_id": 3, "a": "ABC"},
            {"_id": 4, "a": "b"},
        ],
        steps=(lambda c: {"create": c + "_s", "viewOn": c, "pipeline": []},),
        command=lambda c: {
            "find": c + "_s",
            "filter": {"a": "abc"},
            "sort": {"_id": 1},
            "collation": {"locale": "fr"},
        },
        error_code=OPTION_NOT_SUPPORTED_ON_VIEW_ERROR,
        msg=("Should reject find on a view without collation when another collation is " "given"),
    ),
    CollectionLevelViewCollationRulesCase(
        "find_on_simple_view_with_simple_collation_accepted",
        docs=[
            {"_id": 1, "a": "Abc"},
            {"_id": 2, "a": "abc"},
            {"_id": 3, "a": "ABC"},
            {"_id": 4, "a": "b"},
        ],
        steps=(lambda c: {"create": c + "_s", "viewOn": c, "pipeline": []},),
        command=lambda c: {
            "find": c + "_s",
            "filter": {"a": "abc"},
            "sort": {"_id": 1},
            "collation": {"locale": "simple"},
        },
        expected=[{"_id": 2, "a": "abc"}],
        msg=(
            "Should accept find on a view without collation when the simple collation " "is given"
        ),
    ),
    CollectionLevelViewCollationRulesCase(
        "explain_find_reports_view_collation_strength",
        docs=[
            {"_id": 1, "a": "Abc"},
            {"_id": 2, "a": "abc"},
            {"_id": 3, "a": "ABC"},
            {"_id": 4, "a": "b"},
        ],
        steps=(
            lambda c: {
                "create": c + "_v",
                "viewOn": c,
                "pipeline": [],
                "collation": {"locale": "en", "strength": 2},
            },
        ),
        command=lambda c: {
            "explain": {"find": c + "_v", "filter": {"a": "abc"}},
            "verbosity": "queryPlanner",
        },
        raw=True,
        post=lambda r: r.get("queryPlanner", {}).get("collation", {}).get("strength", "absent"),
        expected=2,
        msg=("Should report the view collation strength in the explain of find on a " "view"),
    ),
    CollectionLevelViewCollationRulesCase(
        "explain_find_with_same_collation_accepted",
        docs=[
            {"_id": 1, "a": "Abc"},
            {"_id": 2, "a": "abc"},
            {"_id": 3, "a": "ABC"},
            {"_id": 4, "a": "b"},
        ],
        steps=(
            lambda c: {
                "create": c + "_v",
                "viewOn": c,
                "pipeline": [],
                "collation": {"locale": "en", "strength": 2},
            },
        ),
        command=lambda c: {
            "explain": {
                "find": c + "_v",
                "filter": {"a": "abc"},
                "collation": {"locale": "en", "strength": 2},
            },
            "verbosity": "queryPlanner",
        },
        raw=True,
        post=lambda r: r["ok"],
        expected=1.0,
        msg=("Should accept the explain of find on a view with the view's own " "collation"),
    ),
    CollectionLevelViewCollationRulesCase(
        "explain_find_with_other_collation_rejected",
        docs=[
            {"_id": 1, "a": "Abc"},
            {"_id": 2, "a": "abc"},
            {"_id": 3, "a": "ABC"},
            {"_id": 4, "a": "b"},
        ],
        steps=(
            lambda c: {
                "create": c + "_v",
                "viewOn": c,
                "pipeline": [],
                "collation": {"locale": "en", "strength": 2},
            },
        ),
        command=lambda c: {
            "explain": {"find": c + "_v", "filter": {"a": "abc"}, "collation": {"locale": "fr"}},
            "verbosity": "queryPlanner",
        },
        error_code=OPTION_NOT_SUPPORTED_ON_VIEW_ERROR,
        msg="Should reject the explain of find on a view with a different collation",
    ),
    CollectionLevelViewCollationRulesCase(
        "explain_find_with_simple_collation_rejected",
        docs=[
            {"_id": 1, "a": "Abc"},
            {"_id": 2, "a": "abc"},
            {"_id": 3, "a": "ABC"},
            {"_id": 4, "a": "b"},
        ],
        steps=(
            lambda c: {
                "create": c + "_v",
                "viewOn": c,
                "pipeline": [],
                "collation": {"locale": "en", "strength": 2},
            },
        ),
        command=lambda c: {
            "explain": {
                "find": c + "_v",
                "filter": {"a": "abc"},
                "collation": {"locale": "simple"},
            },
            "verbosity": "queryPlanner",
        },
        error_code=OPTION_NOT_SUPPORTED_ON_VIEW_ERROR,
        msg=("Should reject the explain of find on a collated view with the simple " "collation"),
    ),
    CollectionLevelViewCollationRulesCase(
        "count_without_collation_uses_view_collation",
        docs=[
            {"_id": 1, "a": "Abc"},
            {"_id": 2, "a": "abc"},
            {"_id": 3, "a": "ABC"},
            {"_id": 4, "a": "b"},
        ],
        steps=(
            lambda c: {
                "create": c + "_v",
                "viewOn": c,
                "pipeline": [],
                "collation": {"locale": "en", "strength": 2},
            },
        ),
        command=lambda c: {"count": c + "_v", "query": {"a": "abc"}},
        raw=True,
        post=lambda r: r["n"],
        expected=3,
        msg=(
            "Should run count on a strength-2 view with the view's collation when " "none is given"
        ),
    ),
    CollectionLevelViewCollationRulesCase(
        "count_with_same_collation_accepted",
        docs=[
            {"_id": 1, "a": "Abc"},
            {"_id": 2, "a": "abc"},
            {"_id": 3, "a": "ABC"},
            {"_id": 4, "a": "b"},
        ],
        steps=(
            lambda c: {
                "create": c + "_v",
                "viewOn": c,
                "pipeline": [],
                "collation": {"locale": "en", "strength": 2},
            },
        ),
        command=lambda c: {
            "count": c + "_v",
            "query": {"a": "abc"},
            "collation": {"locale": "en", "strength": 2},
        },
        raw=True,
        post=lambda r: r["n"],
        expected=3,
        msg="Should accept count on a view with the view's own collation",
    ),
    CollectionLevelViewCollationRulesCase(
        "count_with_other_collation_rejected",
        docs=[
            {"_id": 1, "a": "Abc"},
            {"_id": 2, "a": "abc"},
            {"_id": 3, "a": "ABC"},
            {"_id": 4, "a": "b"},
        ],
        steps=(
            lambda c: {
                "create": c + "_v",
                "viewOn": c,
                "pipeline": [],
                "collation": {"locale": "en", "strength": 2},
            },
        ),
        command=lambda c: {"count": c + "_v", "query": {"a": "abc"}, "collation": {"locale": "fr"}},
        error_code=OPTION_NOT_SUPPORTED_ON_VIEW_ERROR,
        msg="Should reject count on a view with a different collation",
    ),
    CollectionLevelViewCollationRulesCase(
        "count_with_simple_collation_rejected",
        docs=[
            {"_id": 1, "a": "Abc"},
            {"_id": 2, "a": "abc"},
            {"_id": 3, "a": "ABC"},
            {"_id": 4, "a": "b"},
        ],
        steps=(
            lambda c: {
                "create": c + "_v",
                "viewOn": c,
                "pipeline": [],
                "collation": {"locale": "en", "strength": 2},
            },
        ),
        command=lambda c: {
            "count": c + "_v",
            "query": {"a": "abc"},
            "collation": {"locale": "simple"},
        },
        error_code=OPTION_NOT_SUPPORTED_ON_VIEW_ERROR,
        msg="Should reject count on a collated view with the simple collation",
    ),
    CollectionLevelViewCollationRulesCase(
        "count_on_simple_view_without_collation_accepted",
        docs=[
            {"_id": 1, "a": "Abc"},
            {"_id": 2, "a": "abc"},
            {"_id": 3, "a": "ABC"},
            {"_id": 4, "a": "b"},
        ],
        steps=(lambda c: {"create": c + "_s", "viewOn": c, "pipeline": []},),
        command=lambda c: {"count": c + "_s", "query": {"a": "abc"}},
        raw=True,
        post=lambda r: r["n"],
        expected=1,
        msg=("Should accept count on a view without collation when no collation is " "given"),
    ),
    CollectionLevelViewCollationRulesCase(
        "count_on_simple_view_with_other_collation_rejected",
        docs=[
            {"_id": 1, "a": "Abc"},
            {"_id": 2, "a": "abc"},
            {"_id": 3, "a": "ABC"},
            {"_id": 4, "a": "b"},
        ],
        steps=(lambda c: {"create": c + "_s", "viewOn": c, "pipeline": []},),
        command=lambda c: {"count": c + "_s", "query": {"a": "abc"}, "collation": {"locale": "fr"}},
        error_code=OPTION_NOT_SUPPORTED_ON_VIEW_ERROR,
        msg=("Should reject count on a view without collation when another collation " "is given"),
    ),
    CollectionLevelViewCollationRulesCase(
        "count_on_simple_view_with_simple_collation_accepted",
        docs=[
            {"_id": 1, "a": "Abc"},
            {"_id": 2, "a": "abc"},
            {"_id": 3, "a": "ABC"},
            {"_id": 4, "a": "b"},
        ],
        steps=(lambda c: {"create": c + "_s", "viewOn": c, "pipeline": []},),
        command=lambda c: {
            "count": c + "_s",
            "query": {"a": "abc"},
            "collation": {"locale": "simple"},
        },
        raw=True,
        post=lambda r: r["n"],
        expected=1,
        msg=(
            "Should accept count on a view without collation when the simple " "collation is given"
        ),
    ),
    CollectionLevelViewCollationRulesCase(
        "explain_count_reports_view_collation_strength",
        docs=[
            {"_id": 1, "a": "Abc"},
            {"_id": 2, "a": "abc"},
            {"_id": 3, "a": "ABC"},
            {"_id": 4, "a": "b"},
        ],
        steps=(
            lambda c: {
                "create": c + "_v",
                "viewOn": c,
                "pipeline": [],
                "collation": {"locale": "en", "strength": 2},
            },
        ),
        command=lambda c: {
            "explain": {"count": c + "_v", "query": {"a": "abc"}},
            "verbosity": "queryPlanner",
        },
        raw=True,
        post=lambda r: ((r.get("stages") or [{}])[0].get("$cursor") or {})
        .get("queryPlanner", {})
        .get("collation", {})
        .get("strength", "absent"),
        expected=2,
        msg=("Should report the view collation strength in the explain of count on a " "view"),
    ),
    CollectionLevelViewCollationRulesCase(
        "explain_count_with_same_collation_accepted",
        docs=[
            {"_id": 1, "a": "Abc"},
            {"_id": 2, "a": "abc"},
            {"_id": 3, "a": "ABC"},
            {"_id": 4, "a": "b"},
        ],
        steps=(
            lambda c: {
                "create": c + "_v",
                "viewOn": c,
                "pipeline": [],
                "collation": {"locale": "en", "strength": 2},
            },
        ),
        command=lambda c: {
            "explain": {
                "count": c + "_v",
                "query": {"a": "abc"},
                "collation": {"locale": "en", "strength": 2},
            },
            "verbosity": "queryPlanner",
        },
        raw=True,
        post=lambda r: r["ok"],
        expected=1.0,
        msg=("Should accept the explain of count on a view with the view's own " "collation"),
    ),
    CollectionLevelViewCollationRulesCase(
        "explain_count_with_other_collation_rejected",
        docs=[
            {"_id": 1, "a": "Abc"},
            {"_id": 2, "a": "abc"},
            {"_id": 3, "a": "ABC"},
            {"_id": 4, "a": "b"},
        ],
        steps=(
            lambda c: {
                "create": c + "_v",
                "viewOn": c,
                "pipeline": [],
                "collation": {"locale": "en", "strength": 2},
            },
        ),
        command=lambda c: {
            "explain": {"count": c + "_v", "query": {"a": "abc"}, "collation": {"locale": "fr"}},
            "verbosity": "queryPlanner",
        },
        error_code=OPTION_NOT_SUPPORTED_ON_VIEW_ERROR,
        msg="Should reject the explain of count on a view with a different collation",
    ),
    CollectionLevelViewCollationRulesCase(
        "explain_count_with_simple_collation_rejected",
        docs=[
            {"_id": 1, "a": "Abc"},
            {"_id": 2, "a": "abc"},
            {"_id": 3, "a": "ABC"},
            {"_id": 4, "a": "b"},
        ],
        steps=(
            lambda c: {
                "create": c + "_v",
                "viewOn": c,
                "pipeline": [],
                "collation": {"locale": "en", "strength": 2},
            },
        ),
        command=lambda c: {
            "explain": {
                "count": c + "_v",
                "query": {"a": "abc"},
                "collation": {"locale": "simple"},
            },
            "verbosity": "queryPlanner",
        },
        error_code=OPTION_NOT_SUPPORTED_ON_VIEW_ERROR,
        msg=("Should reject the explain of count on a collated view with the simple " "collation"),
    ),
    CollectionLevelViewCollationRulesCase(
        "distinct_without_collation_uses_view_collation",
        docs=[
            {"_id": 1, "a": "Abc"},
            {"_id": 2, "a": "abc"},
            {"_id": 3, "a": "ABC"},
            {"_id": 4, "a": "b"},
        ],
        steps=(
            lambda c: {
                "create": c + "_v",
                "viewOn": c,
                "pipeline": [],
                "collation": {"locale": "en", "strength": 2},
            },
        ),
        command=lambda c: {"distinct": c + "_v", "key": "a"},
        raw=True,
        post=lambda r: len(r["values"]),
        expected=2,
        msg=(
            "Should run distinct on a strength-2 view with the view's collation when "
            "none is given"
        ),
    ),
    CollectionLevelViewCollationRulesCase(
        "distinct_with_same_collation_accepted",
        docs=[
            {"_id": 1, "a": "Abc"},
            {"_id": 2, "a": "abc"},
            {"_id": 3, "a": "ABC"},
            {"_id": 4, "a": "b"},
        ],
        steps=(
            lambda c: {
                "create": c + "_v",
                "viewOn": c,
                "pipeline": [],
                "collation": {"locale": "en", "strength": 2},
            },
        ),
        command=lambda c: {
            "distinct": c + "_v",
            "key": "a",
            "collation": {"locale": "en", "strength": 2},
        },
        raw=True,
        post=lambda r: len(r["values"]),
        expected=2,
        msg="Should accept distinct on a view with the view's own collation",
    ),
    CollectionLevelViewCollationRulesCase(
        "distinct_with_other_collation_rejected",
        docs=[
            {"_id": 1, "a": "Abc"},
            {"_id": 2, "a": "abc"},
            {"_id": 3, "a": "ABC"},
            {"_id": 4, "a": "b"},
        ],
        steps=(
            lambda c: {
                "create": c + "_v",
                "viewOn": c,
                "pipeline": [],
                "collation": {"locale": "en", "strength": 2},
            },
        ),
        command=lambda c: {"distinct": c + "_v", "key": "a", "collation": {"locale": "fr"}},
        error_code=OPTION_NOT_SUPPORTED_ON_VIEW_ERROR,
        msg="Should reject distinct on a view with a different collation",
    ),
    CollectionLevelViewCollationRulesCase(
        "distinct_with_simple_collation_rejected",
        docs=[
            {"_id": 1, "a": "Abc"},
            {"_id": 2, "a": "abc"},
            {"_id": 3, "a": "ABC"},
            {"_id": 4, "a": "b"},
        ],
        steps=(
            lambda c: {
                "create": c + "_v",
                "viewOn": c,
                "pipeline": [],
                "collation": {"locale": "en", "strength": 2},
            },
        ),
        command=lambda c: {"distinct": c + "_v", "key": "a", "collation": {"locale": "simple"}},
        error_code=OPTION_NOT_SUPPORTED_ON_VIEW_ERROR,
        msg="Should reject distinct on a collated view with the simple collation",
    ),
    CollectionLevelViewCollationRulesCase(
        "distinct_on_simple_view_without_collation_accepted",
        docs=[
            {"_id": 1, "a": "Abc"},
            {"_id": 2, "a": "abc"},
            {"_id": 3, "a": "ABC"},
            {"_id": 4, "a": "b"},
        ],
        steps=(lambda c: {"create": c + "_s", "viewOn": c, "pipeline": []},),
        command=lambda c: {"distinct": c + "_s", "key": "a"},
        raw=True,
        post=lambda r: len(r["values"]),
        expected=4,
        msg=("Should accept distinct on a view without collation when no collation is " "given"),
    ),
    CollectionLevelViewCollationRulesCase(
        "distinct_on_simple_view_with_other_collation_rejected",
        docs=[
            {"_id": 1, "a": "Abc"},
            {"_id": 2, "a": "abc"},
            {"_id": 3, "a": "ABC"},
            {"_id": 4, "a": "b"},
        ],
        steps=(lambda c: {"create": c + "_s", "viewOn": c, "pipeline": []},),
        command=lambda c: {"distinct": c + "_s", "key": "a", "collation": {"locale": "fr"}},
        error_code=OPTION_NOT_SUPPORTED_ON_VIEW_ERROR,
        msg=(
            "Should reject distinct on a view without collation when another " "collation is given"
        ),
    ),
    CollectionLevelViewCollationRulesCase(
        "distinct_on_simple_view_with_simple_collation_accepted",
        docs=[
            {"_id": 1, "a": "Abc"},
            {"_id": 2, "a": "abc"},
            {"_id": 3, "a": "ABC"},
            {"_id": 4, "a": "b"},
        ],
        steps=(lambda c: {"create": c + "_s", "viewOn": c, "pipeline": []},),
        command=lambda c: {"distinct": c + "_s", "key": "a", "collation": {"locale": "simple"}},
        raw=True,
        post=lambda r: len(r["values"]),
        expected=4,
        msg=(
            "Should accept distinct on a view without collation when the simple "
            "collation is given"
        ),
    ),
    CollectionLevelViewCollationRulesCase(
        "explain_distinct_reports_view_collation_strength",
        docs=[
            {"_id": 1, "a": "Abc"},
            {"_id": 2, "a": "abc"},
            {"_id": 3, "a": "ABC"},
            {"_id": 4, "a": "b"},
        ],
        steps=(
            lambda c: {
                "create": c + "_v",
                "viewOn": c,
                "pipeline": [],
                "collation": {"locale": "en", "strength": 2},
            },
        ),
        command=lambda c: {
            "explain": {"distinct": c + "_v", "key": "a"},
            "verbosity": "queryPlanner",
        },
        raw=True,
        post=lambda r: ((r.get("stages") or [{}])[0].get("$cursor") or {})
        .get("queryPlanner", {})
        .get("collation", {})
        .get("strength", "absent"),
        expected=2,
        msg=("Should report the view collation strength in the explain of distinct on " "a view"),
    ),
    CollectionLevelViewCollationRulesCase(
        "explain_distinct_with_same_collation_accepted",
        docs=[
            {"_id": 1, "a": "Abc"},
            {"_id": 2, "a": "abc"},
            {"_id": 3, "a": "ABC"},
            {"_id": 4, "a": "b"},
        ],
        steps=(
            lambda c: {
                "create": c + "_v",
                "viewOn": c,
                "pipeline": [],
                "collation": {"locale": "en", "strength": 2},
            },
        ),
        command=lambda c: {
            "explain": {
                "distinct": c + "_v",
                "key": "a",
                "collation": {"locale": "en", "strength": 2},
            },
            "verbosity": "queryPlanner",
        },
        raw=True,
        post=lambda r: r["ok"],
        expected=1.0,
        msg=("Should accept the explain of distinct on a view with the view's own " "collation"),
    ),
    CollectionLevelViewCollationRulesCase(
        "explain_distinct_with_other_collation_rejected",
        docs=[
            {"_id": 1, "a": "Abc"},
            {"_id": 2, "a": "abc"},
            {"_id": 3, "a": "ABC"},
            {"_id": 4, "a": "b"},
        ],
        steps=(
            lambda c: {
                "create": c + "_v",
                "viewOn": c,
                "pipeline": [],
                "collation": {"locale": "en", "strength": 2},
            },
        ),
        command=lambda c: {
            "explain": {"distinct": c + "_v", "key": "a", "collation": {"locale": "fr"}},
            "verbosity": "queryPlanner",
        },
        error_code=OPTION_NOT_SUPPORTED_ON_VIEW_ERROR,
        msg=("Should reject the explain of distinct on a view with a different " "collation"),
    ),
    CollectionLevelViewCollationRulesCase(
        "explain_distinct_with_simple_collation_rejected",
        docs=[
            {"_id": 1, "a": "Abc"},
            {"_id": 2, "a": "abc"},
            {"_id": 3, "a": "ABC"},
            {"_id": 4, "a": "b"},
        ],
        steps=(
            lambda c: {
                "create": c + "_v",
                "viewOn": c,
                "pipeline": [],
                "collation": {"locale": "en", "strength": 2},
            },
        ),
        command=lambda c: {
            "explain": {"distinct": c + "_v", "key": "a", "collation": {"locale": "simple"}},
            "verbosity": "queryPlanner",
        },
        error_code=OPTION_NOT_SUPPORTED_ON_VIEW_ERROR,
        msg=(
            "Should reject the explain of distinct on a collated view with the simple " "collation"
        ),
    ),
    CollectionLevelViewCollationRulesCase(
        "view_collation_applied_to_sort",
        docs=[
            {"_id": 1, "a": "b"},
            {"_id": 2, "a": "B"},
            {"_id": 3, "a": "a"},
            {"_id": 4, "a": "A"},
        ],
        steps=(
            lambda c: {
                "create": c + "_v",
                "viewOn": c,
                "pipeline": [],
                "collation": {"locale": "en", "strength": 2},
            },
        ),
        command=lambda c: {"find": c + "_v", "filter": {}, "sort": {"a": 1, "_id": 1}},
        expected=[
            {"_id": 3, "a": "a"},
            {"_id": 4, "a": "A"},
            {"_id": 1, "a": "b"},
            {"_id": 2, "a": "B"},
        ],
        msg="Should sort a strength-2 view without regard to letter case",
    ),
    CollectionLevelViewCollationRulesCase(
        "view_without_collation_on_collated_collection_has_no_collation_option",
        docs=[
            {"_id": 1, "a": "Abc"},
            {"_id": 2, "a": "abc"},
            {"_id": 3, "a": "ABC"},
            {"_id": 4, "a": "b"},
        ],
        steps=(
            lambda c: {"create": c + "_b", "collation": {"locale": "en", "strength": 2}},
            lambda c: {"create": c + "_v", "viewOn": c + "_b", "pipeline": []},
        ),
        command=lambda c: {"listCollections": 1, "filter": {"name": c + "_v"}},
        post=lambda r: [("collation" in d["options"]) for d in r],
        expected=[False],
        msg=(
            "Should list no collation option for a view created without one over a "
            "collated collection"
        ),
    ),
    CollectionLevelViewCollationRulesCase(
        "view_created_with_collation_lists_it",
        steps=(
            lambda c: {
                "create": c + "_v",
                "viewOn": c + "_missing",
                "pipeline": [],
                "collation": {"locale": "en", "strength": 2},
            },
        ),
        command=lambda c: {"listCollections": 1, "filter": {"name": c + "_v"}},
        post=lambda r: [d["options"]["collation"]["locale"] for d in r],
        expected=["en"],
        msg=(
            "Should keep the collation of a view created over a collection that does "
            "not exist yet"
        ),
    ),
    CollectionLevelViewCollationRulesCase(
        "view_on_view_with_other_collation_rejected",
        docs=[
            {"_id": 1, "a": "Abc"},
            {"_id": 2, "a": "abc"},
            {"_id": 3, "a": "ABC"},
            {"_id": 4, "a": "b"},
        ],
        steps=(
            lambda c: {
                "create": c + "_v",
                "viewOn": c,
                "pipeline": [],
                "collation": {"locale": "en", "strength": 2},
            },
        ),
        command=lambda c: {
            "create": c + "_v2",
            "viewOn": c + "_v",
            "pipeline": [],
            "collation": {"locale": "fr"},
        },
        error_code=OPTION_NOT_SUPPORTED_ON_VIEW_ERROR,
        msg="Should reject a view whose collation differs from the view it reads",
    ),
    CollectionLevelViewCollationRulesCase(
        "view_recreated_with_other_collation_while_depended_on_rejected",
        docs=[
            {"_id": 1, "a": "Abc"},
            {"_id": 2, "a": "abc"},
            {"_id": 3, "a": "ABC"},
            {"_id": 4, "a": "b"},
        ],
        steps=(
            lambda c: {
                "create": c + "_v",
                "viewOn": c,
                "pipeline": [],
                "collation": {"locale": "en", "strength": 2},
            },
            lambda c: {
                "create": c + "_v2",
                "viewOn": c + "_v",
                "pipeline": [],
                "collation": {"locale": "en", "strength": 2},
            },
            lambda c: {"drop": c + "_v"},
        ),
        command=lambda c: {
            "create": c + "_v",
            "viewOn": c,
            "pipeline": [],
            "collation": {"locale": "fr"},
        },
        error_code=OPTION_NOT_SUPPORTED_ON_VIEW_ERROR,
        msg=(
            "Should reject recreating a view with another collation while a view " "depends on it"
        ),
    ),
    CollectionLevelViewCollationRulesCase(
        "collmod_view_to_other_collation_source_rejected",
        docs=[
            {"_id": 1, "a": "Abc"},
            {"_id": 2, "a": "abc"},
            {"_id": 3, "a": "ABC"},
            {"_id": 4, "a": "b"},
        ],
        steps=(
            lambda c: {
                "create": c + "_v",
                "viewOn": c,
                "pipeline": [],
                "collation": {"locale": "en", "strength": 2},
            },
            lambda c: {
                "create": c + "_x",
                "viewOn": c,
                "pipeline": [],
                "collation": {"locale": "fr"},
            },
        ),
        command=lambda c: {"collMod": c + "_v", "viewOn": c + "_x", "pipeline": []},
        error_code=OPTION_NOT_SUPPORTED_ON_VIEW_ERROR,
        msg="Should reject collMod of a view to read a source with another collation",
    ),
    CollectionLevelViewCollationRulesCase(
        "collmod_view_to_same_collation_source_accepted",
        docs=[
            {"_id": 1, "a": "Abc"},
            {"_id": 2, "a": "abc"},
            {"_id": 3, "a": "ABC"},
            {"_id": 4, "a": "b"},
        ],
        steps=(
            lambda c: {
                "create": c + "_v",
                "viewOn": c,
                "pipeline": [],
                "collation": {"locale": "en", "strength": 2},
            },
            lambda c: {
                "create": c + "_y",
                "viewOn": c,
                "pipeline": [],
                "collation": {"locale": "en", "strength": 2},
            },
        ),
        command=lambda c: {"collMod": c + "_v", "viewOn": c + "_y", "pipeline": []},
        raw=True,
        post=lambda r: r["ok"],
        expected=1.0,
        msg="Should accept collMod of a view to read a source with the same collation",
    ),
]


@pytest.mark.parametrize("test", pytest_params(TESTS))
def test_collection_level_view_collation_rules(collection, test):
    """
    A view applies its own collation to every read command and rejects reads and sources with
    another collation.
    """
    if test.docs:
        collection.insert_many(test.docs)
    for step in test.steps:
        execute_command(collection, step(collection.name))
    result = execute_command(collection, test.command(collection.name))
    if test.check and test.error_code is None:
        result = execute_command(collection, test.check(collection.name))
    assertResult(
        result,
        expected=test.expected,
        error_code=test.error_code,
        msg=test.msg,
        raw_res=test.raw,
        properties=test.props,
        transform=test.post,
    )
