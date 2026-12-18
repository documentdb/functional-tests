"""Tests for $graphLookup followed by $unwind of its output field or by $match."""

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
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_constants import INT64_ZERO

LOCAL_DOCS: list[dict[str, Any]] = [
    {"_id": 1, "label": "m1", "parent": "m2", "marks": [6, 7]},
    {"_id": 2, "label": "m2", "parent": "m3", "marks": [8]},
    {"_id": 3, "label": "m9", "parent": "none", "marks": []},
]
FOREIGN_DOCS: list[dict[str, Any]] = [
    {"_id": 21, "label": "m2", "parent": "m3"},
    {"_id": 22, "label": "m3", "parent": "m4"},
    {"_id": 23, "label": "m4"},
]

# Property [GraphLookup → Unwind Merged Pair]: a $graphLookup followed by an $unwind of its
# output field returns one document per reached node, with each $unwind option applied.
GRAPHLOOKUP_UNWIND_MERGED_PAIR_TESTS: list[LookupTestCase] = [
    LookupTestCase(
        "gl_unwind_as",
        docs=LOCAL_DOCS,
        foreign_docs=FOREIGN_DOCS,
        pipeline=[
            {
                "$graphLookup": {
                    "from": FOREIGN,
                    "startWith": "$parent",
                    "connectFromField": "parent",
                    "connectToField": "label",
                    "as": "tree",
                }
            },
            {"$unwind": "$tree"},
            {"$project": {"node": "$tree.label"}},
        ],
        expected=[
            {"_id": 1, "node": "m3"},
            {"_id": 1, "node": "m2"},
            {"_id": 1, "node": "m4"},
            {"_id": 2, "node": "m3"},
            {"_id": 2, "node": "m4"},
        ],
        msg="Should return one document per reached node",
    ),
    LookupTestCase(
        "gl_unwind_as_index",
        docs=LOCAL_DOCS,
        foreign_docs=FOREIGN_DOCS,
        pipeline=[
            {
                "$graphLookup": {
                    "from": FOREIGN,
                    "startWith": "$parent",
                    "connectFromField": "parent",
                    "connectToField": "label",
                    "as": "tree",
                    "maxDepth": 0,
                }
            },
            {"$unwind": {"path": "$tree", "includeArrayIndex": "step"}},
            {"$project": {"node": "$tree.label", "step": 1}},
        ],
        expected=[
            {"_id": 1, "step": INT64_ZERO, "node": "m2"},
            {"_id": 2, "step": INT64_ZERO, "node": "m3"},
        ],
        msg="Should add a zero index to each node when only one node is reached",
    ),
    LookupTestCase(
        "gl_unwind_preserve_unmatched",
        docs=LOCAL_DOCS,
        foreign_docs=FOREIGN_DOCS,
        pipeline=[
            {
                "$graphLookup": {
                    "from": FOREIGN,
                    "startWith": "$parent",
                    "connectFromField": "parent",
                    "connectToField": "label",
                    "as": "tree",
                }
            },
            {"$unwind": {"path": "$tree", "preserveNullAndEmptyArrays": True}},
            {"$project": {"node": "$tree.label"}},
        ],
        expected=[
            {"_id": 1, "node": "m3"},
            {"_id": 1, "node": "m2"},
            {"_id": 1, "node": "m4"},
            {"_id": 2, "node": "m3"},
            {"_id": 2, "node": "m4"},
            {"_id": 3},
        ],
        msg="Should keep a start document that reaches no node once without the field",
    ),
    LookupTestCase(
        "gl_unwind_dotted_as",
        docs=LOCAL_DOCS,
        foreign_docs=FOREIGN_DOCS,
        pipeline=[
            {
                "$graphLookup": {
                    "from": FOREIGN,
                    "startWith": "$parent",
                    "connectFromField": "parent",
                    "connectToField": "label",
                    "as": "graph.tree",
                }
            },
            {"$unwind": "$graph.tree"},
            {"$project": {"node": "$graph.tree.label"}},
        ],
        expected=[
            {"_id": 1, "node": "m3"},
            {"_id": 1, "node": "m2"},
            {"_id": 1, "node": "m4"},
            {"_id": 2, "node": "m3"},
            {"_id": 2, "node": "m4"},
        ],
        msg="Should unwind a nested output path one document per node",
    ),
    LookupTestCase(
        "gl_unwind_depth_field",
        docs=LOCAL_DOCS,
        foreign_docs=FOREIGN_DOCS,
        pipeline=[
            {
                "$graphLookup": {
                    "from": FOREIGN,
                    "startWith": "$parent",
                    "connectFromField": "parent",
                    "connectToField": "label",
                    "as": "tree",
                    "depthField": "hops",
                }
            },
            {"$unwind": "$tree"},
            {"$project": {"node": "$tree.label", "hops": "$tree.hops"}},
        ],
        expected=[
            {"_id": 1, "node": "m3", "hops": Int64(1)},
            {"_id": 1, "node": "m2", "hops": INT64_ZERO},
            {"_id": 1, "node": "m4", "hops": Int64(2)},
            {"_id": 2, "node": "m4", "hops": Int64(1)},
            {"_id": 2, "node": "m3", "hops": INT64_ZERO},
        ],
        msg="Should carry each node's depth into its unwound document",
    ),
    LookupTestCase(
        "gl_unwind_other_path",
        docs=LOCAL_DOCS,
        foreign_docs=FOREIGN_DOCS,
        pipeline=[
            {
                "$graphLookup": {
                    "from": FOREIGN,
                    "startWith": "$parent",
                    "connectFromField": "parent",
                    "connectToField": "label",
                    "as": "tree",
                }
            },
            {"$unwind": "$marks"},
            {"$project": {"marks": 1, "n": {"$size": "$tree"}}},
        ],
        expected=[
            {"_id": 1, "marks": 6, "n": 3},
            {"_id": 1, "marks": 7, "n": 3},
            {"_id": 2, "marks": 8, "n": 2},
        ],
        msg="Should keep the output array whole when $unwind names another path",
    ),
]

# Property [GraphLookup → Match]: a $match after $graphLookup filters on start-document fields
# and on the output array.
GRAPHLOOKUP_MATCH_TESTS: list[LookupTestCase] = [
    LookupTestCase(
        "gl_match_start_field",
        docs=LOCAL_DOCS,
        foreign_docs=FOREIGN_DOCS,
        pipeline=[
            {
                "$graphLookup": {
                    "from": FOREIGN,
                    "startWith": "$parent",
                    "connectFromField": "parent",
                    "connectToField": "label",
                    "as": "tree",
                }
            },
            {"$match": {"label": "m1"}},
            {"$project": {"n": {"$size": "$tree"}}},
        ],
        expected=[{"_id": 1, "n": 3}],
        msg="Should keep only the matching start document with its whole output array",
    ),
    LookupTestCase(
        "gl_match_tree_field",
        docs=LOCAL_DOCS,
        foreign_docs=FOREIGN_DOCS,
        pipeline=[
            {
                "$graphLookup": {
                    "from": FOREIGN,
                    "startWith": "$parent",
                    "connectFromField": "parent",
                    "connectToField": "label",
                    "as": "tree",
                }
            },
            {"$match": {"tree.label": "m4"}},
            {"$project": {"_id": 1}},
        ],
        expected=[{"_id": 1}, {"_id": 2}],
        msg="Should keep the start documents whose output array holds the value",
    ),
    LookupTestCase(
        "gl_unwind_index_match",
        docs=LOCAL_DOCS,
        foreign_docs=FOREIGN_DOCS,
        pipeline=[
            {
                "$graphLookup": {
                    "from": FOREIGN,
                    "startWith": "$parent",
                    "connectFromField": "parent",
                    "connectToField": "label",
                    "as": "tree",
                    "maxDepth": 0,
                }
            },
            {"$unwind": {"path": "$tree", "includeArrayIndex": "step"}},
            {"$match": {"step": 0, "label": "m2"}},
            {"$project": {"node": "$tree.label", "step": 1}},
        ],
        expected=[{"_id": 2, "step": INT64_ZERO, "node": "m3"}],
        msg="Should filter the merged pair's output on the index and a start-document field",
    ),
]

ALL_TESTS = GRAPHLOOKUP_UNWIND_MERGED_PAIR_TESTS + GRAPHLOOKUP_MATCH_TESTS


@pytest.mark.aggregate
@pytest.mark.parametrize("test_case", pytest_params(ALL_TESTS))
def test_stages_combination_graphLookup(collection, test_case: LookupTestCase):
    """Test $graphLookup followed by $unwind or $match."""
    with setup_lookup(collection, test_case) as foreign_name:
        if test_case.indexes:
            collection.create_indexes(test_case.indexes)
        command = build_lookup_command(collection, test_case, foreign_name)
        result = execute_command(collection, command)
    assertResult(result, expected=test_case.expected, msg=test_case.msg, ignore_doc_order=True)
