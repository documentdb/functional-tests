"""Tests for $match after a reshaping stage: predicates on written and unwritten fields and
overlapping paths.
"""

from __future__ import annotations

from typing import Any

import pytest

from documentdb_tests.compatibility.tests.core.operator.stages.utils.stage_test_case import (
    StageTestCase,
    populate_collection,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

DOCS: list[dict[str, Any]] = [
    {"_id": 1, "n": 3, "tag": "red", "items": [{"q": 7}, {"q": 8}], "sub": {"p": 1}},
    {"_id": 2, "n": 6, "tag": "blue", "items": [{"q": 9}], "sub": {"p": 2}},
    {"_id": 3, "n": None, "tag": "red", "items": [], "sub": {"p": 3}},
    {"_id": 4},
]

# Property [Reshape → Match Split]: a $match after a reshaping stage returns the same documents
# whether its parts read fields the stage writes or not.
RESHAPE_MATCH_SPLIT_TESTS: list[StageTestCase] = [
    StageTestCase(
        "ms_or_mixed",
        docs=DOCS,
        pipeline=[
            {"$addFields": {"f": {"$add": ["$n", 10]}}},
            {"$match": {"$or": [{"f": 16}, {"tag": "red"}]}},
            {"$project": {"_id": 1}},
        ],
        ignore_doc_order=True,
        expected=[{"_id": 1}, {"_id": 2}, {"_id": 3}],
        msg=(
            "Should keep documents meeting an $or branch on a written field or one "
            "on an unwritten field"
        ),
    ),
    StageTestCase(
        "ms_or_unwritten",
        docs=DOCS,
        pipeline=[
            {"$addFields": {"f": {"$add": ["$n", 10]}}},
            {"$match": {"$or": [{"n": 3}, {"tag": "blue"}]}},
            {"$project": {"f": 1}},
        ],
        ignore_doc_order=True,
        expected=[{"_id": 1, "f": 13}, {"_id": 2, "f": 16}],
        msg="Should keep documents meeting an $or over unwritten fields with the written field set",
    ),
    StageTestCase(
        "ms_nor_written",
        docs=DOCS,
        pipeline=[
            {"$addFields": {"f": "$n"}},
            {"$match": {"$nor": [{"f": 3}, {"f": 6}]}},
            {"$project": {"_id": 1}},
        ],
        ignore_doc_order=True,
        expected=[{"_id": 3}, {"_id": 4}],
        msg="Should keep documents meeting no $nor branch on the written field",
    ),
    StageTestCase(
        "ms_nor_unwritten",
        docs=DOCS,
        pipeline=[
            {"$addFields": {"f": 1}},
            {"$match": {"$nor": [{"tag": "red"}, {"n": 6}]}},
            {"$project": {"_id": 1}},
        ],
        ignore_doc_order=True,
        expected=[{"_id": 4}],
        msg="Should keep documents meeting no $nor branch on unwritten fields",
    ),
    StageTestCase(
        "ms_expr_unwritten",
        docs=DOCS,
        pipeline=[
            {"$addFields": {"f": 1}},
            {"$match": {"$expr": {"$gt": ["$n", 4]}}},
            {"$project": {"_id": 1}},
        ],
        ignore_doc_order=True,
        expected=[{"_id": 2}],
        msg="Should keep documents whose unwritten field meets the $expr comparison",
    ),
    StageTestCase(
        "ms_and_expr_written",
        docs=DOCS,
        pipeline=[
            {"$addFields": {"f": "$n"}},
            {"$match": {"$and": [{"$expr": {"$gt": ["$n", 2]}}, {"f": {"$lt": 5}}]}},
            {"$project": {"_id": 1}},
        ],
        ignore_doc_order=True,
        expected=[{"_id": 1}],
        msg=(
            "Should keep documents meeting both an $expr on an unwritten field and "
            "a predicate on the written field"
        ),
    ),
    StageTestCase(
        "ms_jsonschema",
        docs=DOCS,
        pipeline=[
            {"$project": {"n": 1}},
            {"$match": {"$jsonSchema": {"required": ["tag"], "properties": {"n": {"minimum": 4}}}}},
        ],
        ignore_doc_order=True,
        expected=[],
        msg="Should keep no document when the $jsonSchema requires a field the projection dropped",
    ),
    StageTestCase(
        "ms_samplerate_one",
        docs=DOCS,
        pipeline=[{"$project": {"n": 1}}, {"$match": {"$sampleRate": 1.0}}],
        ignore_doc_order=True,
        expected=[{"_id": 1, "n": 3}, {"_id": 2, "n": 6}, {"_id": 3, "n": None}, {"_id": 4}],
        msg="Should keep every projected document for a sample rate of one",
    ),
    StageTestCase(
        "ms_samplerate_zero",
        docs=DOCS,
        pipeline=[{"$project": {"n": 1}}, {"$match": {"$sampleRate": 0.0}}],
        ignore_doc_order=True,
        expected=[],
        msg="Should keep no document for a sample rate of zero",
    ),
    StageTestCase(
        "ms_empty_filter",
        docs=DOCS,
        pipeline=[{"$project": {"n": 1}}, {"$match": {}}],
        ignore_doc_order=True,
        expected=[{"_id": 1, "n": 3}, {"_id": 2, "n": 6}, {"_id": 3, "n": None}, {"_id": 4}],
        msg="Should keep every projected document for an empty predicate",
    ),
    StageTestCase(
        "ms_after_sort",
        docs=DOCS,
        pipeline=[
            {"$sort": {"_id": -1}},
            {"$addFields": {"f": 1}},
            {"$match": {"tag": "red"}},
            {"$project": {"_id": 1}},
        ],
        ignore_doc_order=False,
        expected=[{"_id": 3}, {"_id": 1}],
        msg="Should keep the matching documents in the order an earlier $sort set",
    ),
]

# Property [Reshape → Match Path Overlap]: a $match on a path that overlaps a written path reads
# the value the stage left.
RESHAPE_MATCH_PATH_OVERLAP_TESTS: list[StageTestCase] = [
    StageTestCase(
        "ms_numeric_component_kept",
        docs=DOCS,
        pipeline=[{"$project": {"items": 1}}, {"$match": {"items.0.q": 7}}],
        ignore_doc_order=True,
        expected=[{"_id": 1, "items": [{"q": 7}, {"q": 8}]}],
        msg="Should match on a numeric path component of a kept array",
    ),
    StageTestCase(
        "ms_numeric_component_written",
        docs=DOCS,
        pipeline=[
            {"$addFields": {"items.0": "z"}},
            {"$match": {"items.0": "z"}},
            {"$project": {"_id": 1}},
        ],
        ignore_doc_order=True,
        expected=[{"_id": 1}, {"_id": 2}, {"_id": 4}],
        msg="Should match on the path a reshaping stage wrote under a numeric key",
    ),
    StageTestCase(
        "ms_numeric_component_unwritten",
        docs=DOCS,
        pipeline=[{"$addFields": {"f": 1}}, {"$match": {"items.1.q": 8}}, {"$project": {"_id": 1}}],
        ignore_doc_order=True,
        expected=[{"_id": 1}],
        msg="Should match on a numeric path component of an unwritten array",
    ),
    StageTestCase(
        "ms_parent_written",
        docs=DOCS,
        pipeline=[
            {"$addFields": {"sub": {"p": 5}}},
            {"$match": {"sub.p": 5}},
            {"$project": {"_id": 1}},
        ],
        ignore_doc_order=True,
        expected=[{"_id": 1}, {"_id": 2}, {"_id": 3}, {"_id": 4}],
        msg="Should read a child path from the parent the stage replaced",
    ),
    StageTestCase(
        "ms_sibling_written",
        docs=DOCS,
        pipeline=[{"$addFields": {"sub.r": 5}}, {"$match": {"sub.p": 2}}, {"$project": {"_id": 1}}],
        ignore_doc_order=True,
        expected=[{"_id": 2}],
        msg="Should read a child path next to a written sibling path unchanged",
    ),
    StageTestCase(
        "ms_unset_path_missing",
        docs=DOCS,
        pipeline=[{"$unset": "sub.p"}, {"$match": {"sub.p": None}}, {"$project": {"_id": 1}}],
        ignore_doc_order=True,
        expected=[{"_id": 1}, {"_id": 2}, {"_id": 3}, {"_id": 4}],
        msg="Should treat a path removed by $unset as missing",
    ),
    StageTestCase(
        "ms_include_child",
        docs=DOCS,
        pipeline=[{"$project": {"sub": 1, "n": 1}}, {"$match": {"sub.p": 2}}],
        ignore_doc_order=True,
        expected=[{"_id": 2, "n": 6, "sub": {"p": 2}}],
        msg="Should read a child path of a field an inclusion projection keeps",
    ),
    StageTestCase(
        "ms_include_child_dropped",
        docs=DOCS,
        pipeline=[{"$project": {"sub": 1}}, {"$match": {"items.q": 7}}],
        ignore_doc_order=True,
        expected=[],
        msg="Should find nothing on a child path of a field an inclusion projection drops",
    ),
]

ALL_TESTS = RESHAPE_MATCH_SPLIT_TESTS + RESHAPE_MATCH_PATH_OVERLAP_TESTS


@pytest.mark.aggregate
@pytest.mark.parametrize("test_case", pytest_params(ALL_TESTS))
def test_stages_combination_match_split(collection, test_case: StageTestCase):
    """Test $match after a reshaping stage."""
    coll = populate_collection(collection, test_case)
    result = execute_command(
        coll, {"aggregate": coll.name, "pipeline": test_case.pipeline, "cursor": {}}
    )
    assertResult(
        result,
        expected=test_case.expected,
        msg=test_case.msg,
        ignore_doc_order=test_case.ignore_doc_order,
        ignore_order_in=test_case.ignore_order_in,
    )
