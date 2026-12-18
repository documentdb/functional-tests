"""Tests for $graphLookup followed by $unwind of its output field."""

from __future__ import annotations

from typing import Any

import pytest
from bson import Int64

from documentdb_tests.compatibility.tests.core.operator.stages.lookup.utils.lookup_common import (
    FOREIGN,
    LookupTestCase,
    build_lookup_command,
    setup_lookup,
)
from documentdb_tests.framework.assertions import assertSuccess
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

_GL_LEFT_DOCS_2: list[dict[str, Any]] = [
    {"_id": 1, "start": "n1"},
    {"_id": 2, "start": "n2", "m": "old"},
]

_GL_NODES_DOCS: list[dict[str, Any]] = [
    {"_id": 201, "name": "n1", "next": "none"},
    {"_id": 202, "name": "n2", "next": "none"},
]

_GL_CHAIN_DOCS: list[dict[str, Any]] = [
    {"_id": 301, "name": "n1", "next": "n2"},
    {"_id": 302, "name": "n2", "next": "n3"},
    {"_id": 303, "name": "n3", "next": "none"},
]

_GL_LEFT_DOCS: list[dict[str, Any]] = [
    {"_id": 1, "start": "n1"},
    {"_id": 2, "start": "n2"},
    {"_id": 3, "start": "zz"},
]

# Property [Stage interaction: $graphLookup followed by $unwind of its output]: a $graphLookup
# followed by an $unwind of its output field gives one document per reached node, for every
# $unwind option.
GRAPHLOOKUP_FOLLOWED_BY_UNWIND_OF_ITS_OUTPUT_TESTS: list[LookupTestCase] = [
    LookupTestCase(
        "graphLookup_plain",
        docs=_GL_LEFT_DOCS,
        foreign_docs=_GL_NODES_DOCS,
        pipeline=[
            {
                "$graphLookup": {
                    "from": FOREIGN,
                    "startWith": "$start",
                    "connectFromField": "next",
                    "connectToField": "name",
                    "as": "m",
                }
            },
            {"$unwind": {"path": "$m"}},
            {"$sort": {"_id": 1}},
        ],
        expected=[
            {"_id": 1, "start": "n1", "m": {"_id": 201, "name": "n1", "next": "none"}},
            {"_id": 2, "start": "n2", "m": {"_id": 202, "name": "n2", "next": "none"}},
        ],
        msg="Should emit one document per joined document and drop unmatched input",
    ),
    LookupTestCase(
        "graphLookup_preserve_empty_arrays",
        docs=_GL_LEFT_DOCS,
        foreign_docs=_GL_NODES_DOCS,
        pipeline=[
            {
                "$graphLookup": {
                    "from": FOREIGN,
                    "startWith": "$start",
                    "connectFromField": "next",
                    "connectToField": "name",
                    "as": "m",
                }
            },
            {"$unwind": {"path": "$m", "preserveNullAndEmptyArrays": True}},
            {"$sort": {"_id": 1}},
        ],
        expected=[
            {"_id": 1, "start": "n1", "m": {"_id": 201, "name": "n1", "next": "none"}},
            {"_id": 2, "start": "n2", "m": {"_id": 202, "name": "n2", "next": "none"}},
            {"_id": 3, "start": "zz"},
        ],
        msg="Should keep unmatched input without the output field",
    ),
    LookupTestCase(
        "graphLookup_dotted_as_path",
        docs=_GL_LEFT_DOCS,
        foreign_docs=_GL_NODES_DOCS,
        pipeline=[
            {
                "$graphLookup": {
                    "from": FOREIGN,
                    "startWith": "$start",
                    "connectFromField": "next",
                    "connectToField": "name",
                    "as": "out.m",
                }
            },
            {"$unwind": "$out.m"},
            {"$sort": {"_id": 1}},
        ],
        expected=[
            {"_id": 1, "start": "n1", "out": {"m": {"_id": 201, "name": "n1", "next": "none"}}},
            {"_id": 2, "start": "n2", "out": {"m": {"_id": 202, "name": "n2", "next": "none"}}},
        ],
        msg="Should unwind the dotted output path into one document per node",
    ),
    LookupTestCase(
        "graphLookup_depth_field",
        docs=[{"_id": 1, "start": "n1"}],
        foreign_docs=_GL_CHAIN_DOCS,
        pipeline=[
            {
                "$graphLookup": {
                    "from": FOREIGN,
                    "startWith": "$start",
                    "connectFromField": "next",
                    "connectToField": "name",
                    "as": "m",
                    "depthField": "d",
                }
            },
            {"$unwind": "$m"},
            {"$sort": {"m.d": 1}},
        ],
        expected=[
            {"_id": 1, "start": "n1", "m": {"_id": 301, "name": "n1", "next": "n2", "d": Int64(0)}},
            {"_id": 1, "start": "n1", "m": {"_id": 302, "name": "n2", "next": "n3", "d": Int64(1)}},
            {
                "_id": 1,
                "start": "n1",
                "m": {"_id": 303, "name": "n3", "next": "none", "d": Int64(2)},
            },
        ],
        msg="Should keep the traversal depth of each unwound node along a chain",
    ),
    LookupTestCase(
        "graphLookup_as_path_collides_with_field",
        docs=_GL_LEFT_DOCS_2,
        foreign_docs=_GL_NODES_DOCS,
        pipeline=[
            {
                "$graphLookup": {
                    "from": FOREIGN,
                    "startWith": "$start",
                    "connectFromField": "next",
                    "connectToField": "name",
                    "as": "m",
                }
            },
            {"$unwind": "$m"},
            {"$sort": {"_id": 1}},
        ],
        expected=[
            {"_id": 1, "start": "n1", "m": {"_id": 201, "name": "n1", "next": "none"}},
            {"_id": 2, "start": "n2", "m": {"_id": 202, "name": "n2", "next": "none"}},
        ],
        msg="Should replace the existing field with the unwound traversal result",
    ),
]

STAGES_COMBINATION_GRAPHLOOKUP_UNWIND_ALL_TESTS = GRAPHLOOKUP_FOLLOWED_BY_UNWIND_OF_ITS_OUTPUT_TESTS


@pytest.mark.aggregate
@pytest.mark.parametrize("test", pytest_params(STAGES_COMBINATION_GRAPHLOOKUP_UNWIND_ALL_TESTS))
def test_stages_combination_graphLookup_unwind_access_paths(collection, test):
    """Test $graphLookup followed by $unwind of its output field."""
    with setup_lookup(collection, test) as foreign_name:
        result = execute_command(collection, build_lookup_command(collection, test, foreign_name))
    assertSuccess(result, test.expected, msg=test.msg)
