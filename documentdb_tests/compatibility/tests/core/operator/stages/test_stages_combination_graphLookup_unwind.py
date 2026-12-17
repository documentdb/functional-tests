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
        "graphLookup_include_array_index",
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
            {"$unwind": {"path": "$m", "includeArrayIndex": "ix"}},
            {"$sort": {"_id": 1}},
        ],
        expected=[
            {
                "_id": 1,
                "start": "n1",
                "m": {"_id": 201, "name": "n1", "next": "none"},
                "ix": Int64(0),
            },
            {
                "_id": 2,
                "start": "n2",
                "m": {"_id": 202, "name": "n2", "next": "none"},
                "ix": Int64(0),
            },
        ],
        msg="Should emit one document per joined document with its array index",
    ),
    LookupTestCase(
        "graphLookup_preserve_null_and_empty",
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
        "graphLookup_index_and_preserve",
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
            {
                "$unwind": {
                    "path": "$m",
                    "includeArrayIndex": "ix",
                    "preserveNullAndEmptyArrays": True,
                }
            },
            {"$sort": {"_id": 1}},
        ],
        expected=[
            {
                "_id": 1,
                "start": "n1",
                "m": {"_id": 201, "name": "n1", "next": "none"},
                "ix": Int64(0),
            },
            {
                "_id": 2,
                "start": "n2",
                "m": {"_id": 202, "name": "n2", "next": "none"},
                "ix": Int64(0),
            },
            {"_id": 3, "start": "zz", "ix": None},
        ],
        msg="Should keep unmatched input with a null array index",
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
                    "depthField": "d",
                }
            },
            {"$unwind": "$m"},
            {"$sort": {"_id": 1}},
        ],
        expected=[
            {
                "_id": 1,
                "start": "n1",
                "m": {"_id": 201, "name": "n1", "next": "none", "d": Int64(0)},
            },
            {
                "_id": 2,
                "start": "n2",
                "m": {"_id": 202, "name": "n2", "next": "none", "d": Int64(0)},
            },
        ],
        msg="Should keep the depth of each unwound node",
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
def test_stages_combination_graphLookup_unwind(collection, test):
    """Test $graphLookup followed by $unwind of its output field."""
    with setup_lookup(collection, test) as foreign_name:
        result = execute_command(collection, build_lookup_command(collection, test, foreign_name))
    assertSuccess(result, test.expected, msg=test.msg)
