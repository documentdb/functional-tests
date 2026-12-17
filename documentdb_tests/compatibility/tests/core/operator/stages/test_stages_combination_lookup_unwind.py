"""Tests for $lookup followed by $unwind of its output field."""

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

_RIGHT_DOCS: list[dict[str, Any]] = [
    {"_id": 101, "j": 1, "n": "p"},
    {"_id": 102, "j": 1, "n": "q"},
    {"_id": 103, "j": 2, "n": "r"},
]

_LEFT_DOCS: list[dict[str, Any]] = [{"_id": 1, "j": 1}, {"_id": 2, "j": 2}, {"_id": 3, "j": 7}]

# Property [Stage interaction: $lookup followed by $unwind of its output]: a $lookup followed by
# an $unwind of its output field gives one document per joined document, for every $lookup form
# and $unwind option.
LOOKUP_FOLLOWED_BY_UNWIND_OF_ITS_OUTPUT_TESTS: list[LookupTestCase] = [
    LookupTestCase(
        "local_foreign_plain",
        docs=_LEFT_DOCS,
        foreign_docs=_RIGHT_DOCS,
        pipeline=[
            {"$lookup": {"from": FOREIGN, "localField": "j", "foreignField": "j", "as": "m"}},
            {"$unwind": {"path": "$m"}},
            {"$sort": {"_id": 1, "m._id": 1}},
        ],
        expected=[
            {"_id": 1, "j": 1, "m": {"_id": 101, "j": 1, "n": "p"}},
            {"_id": 1, "j": 1, "m": {"_id": 102, "j": 1, "n": "q"}},
            {"_id": 2, "j": 2, "m": {"_id": 103, "j": 2, "n": "r"}},
        ],
        msg="Should emit one document per joined document and drop unmatched input",
    ),
    LookupTestCase(
        "local_foreign_include_array_index",
        docs=_LEFT_DOCS,
        foreign_docs=_RIGHT_DOCS,
        pipeline=[
            {"$lookup": {"from": FOREIGN, "localField": "j", "foreignField": "j", "as": "m"}},
            {"$unwind": {"path": "$m", "includeArrayIndex": "ix"}},
            {"$sort": {"_id": 1, "m._id": 1}},
        ],
        expected=[
            {"_id": 1, "j": 1, "m": {"_id": 101, "j": 1, "n": "p"}, "ix": Int64(0)},
            {"_id": 1, "j": 1, "m": {"_id": 102, "j": 1, "n": "q"}, "ix": Int64(1)},
            {"_id": 2, "j": 2, "m": {"_id": 103, "j": 2, "n": "r"}, "ix": Int64(0)},
        ],
        msg="Should emit one document per joined document with its array index",
    ),
    LookupTestCase(
        "local_foreign_preserve_null_and_empty",
        docs=_LEFT_DOCS,
        foreign_docs=_RIGHT_DOCS,
        pipeline=[
            {"$lookup": {"from": FOREIGN, "localField": "j", "foreignField": "j", "as": "m"}},
            {"$unwind": {"path": "$m", "preserveNullAndEmptyArrays": True}},
            {"$sort": {"_id": 1, "m._id": 1}},
        ],
        expected=[
            {"_id": 1, "j": 1, "m": {"_id": 101, "j": 1, "n": "p"}},
            {"_id": 1, "j": 1, "m": {"_id": 102, "j": 1, "n": "q"}},
            {"_id": 2, "j": 2, "m": {"_id": 103, "j": 2, "n": "r"}},
            {"_id": 3, "j": 7},
        ],
        msg="Should keep unmatched input without the output field",
    ),
    LookupTestCase(
        "local_foreign_index_and_preserve",
        docs=_LEFT_DOCS,
        foreign_docs=_RIGHT_DOCS,
        pipeline=[
            {"$lookup": {"from": FOREIGN, "localField": "j", "foreignField": "j", "as": "m"}},
            {
                "$unwind": {
                    "path": "$m",
                    "includeArrayIndex": "ix",
                    "preserveNullAndEmptyArrays": True,
                }
            },
            {"$sort": {"_id": 1, "m._id": 1}},
        ],
        expected=[
            {"_id": 1, "j": 1, "m": {"_id": 101, "j": 1, "n": "p"}, "ix": Int64(0)},
            {"_id": 1, "j": 1, "m": {"_id": 102, "j": 1, "n": "q"}, "ix": Int64(1)},
            {"_id": 2, "j": 2, "m": {"_id": 103, "j": 2, "n": "r"}, "ix": Int64(0)},
            {"_id": 3, "j": 7, "ix": None},
        ],
        msg="Should keep unmatched input with a null array index",
    ),
    LookupTestCase(
        "uncorrelated_pipeline_plain",
        docs=_LEFT_DOCS,
        foreign_docs=_RIGHT_DOCS,
        pipeline=[
            {"$lookup": {"from": FOREIGN, "pipeline": [{"$match": {"n": "r"}}], "as": "m"}},
            {"$unwind": {"path": "$m"}},
            {"$sort": {"_id": 1, "m._id": 1}},
        ],
        expected=[
            {"_id": 1, "j": 1, "m": {"_id": 103, "j": 2, "n": "r"}},
            {"_id": 2, "j": 2, "m": {"_id": 103, "j": 2, "n": "r"}},
            {"_id": 3, "j": 7, "m": {"_id": 103, "j": 2, "n": "r"}},
        ],
        msg="Should emit one document per joined document and drop unmatched input",
    ),
    LookupTestCase(
        "uncorrelated_pipeline_include_array_index",
        docs=_LEFT_DOCS,
        foreign_docs=_RIGHT_DOCS,
        pipeline=[
            {"$lookup": {"from": FOREIGN, "pipeline": [{"$match": {"n": "r"}}], "as": "m"}},
            {"$unwind": {"path": "$m", "includeArrayIndex": "ix"}},
            {"$sort": {"_id": 1, "m._id": 1}},
        ],
        expected=[
            {"_id": 1, "j": 1, "m": {"_id": 103, "j": 2, "n": "r"}, "ix": Int64(0)},
            {"_id": 2, "j": 2, "m": {"_id": 103, "j": 2, "n": "r"}, "ix": Int64(0)},
            {"_id": 3, "j": 7, "m": {"_id": 103, "j": 2, "n": "r"}, "ix": Int64(0)},
        ],
        msg="Should emit one document per joined document with its array index",
    ),
    LookupTestCase(
        "uncorrelated_pipeline_preserve_null_and_empty",
        docs=_LEFT_DOCS,
        foreign_docs=_RIGHT_DOCS,
        pipeline=[
            {"$lookup": {"from": FOREIGN, "pipeline": [{"$match": {"n": "r"}}], "as": "m"}},
            {"$unwind": {"path": "$m", "preserveNullAndEmptyArrays": True}},
            {"$sort": {"_id": 1, "m._id": 1}},
        ],
        expected=[
            {"_id": 1, "j": 1, "m": {"_id": 103, "j": 2, "n": "r"}},
            {"_id": 2, "j": 2, "m": {"_id": 103, "j": 2, "n": "r"}},
            {"_id": 3, "j": 7, "m": {"_id": 103, "j": 2, "n": "r"}},
        ],
        msg="Should keep unmatched input without the output field",
    ),
    LookupTestCase(
        "uncorrelated_pipeline_index_and_preserve",
        docs=_LEFT_DOCS,
        foreign_docs=_RIGHT_DOCS,
        pipeline=[
            {"$lookup": {"from": FOREIGN, "pipeline": [{"$match": {"n": "r"}}], "as": "m"}},
            {
                "$unwind": {
                    "path": "$m",
                    "includeArrayIndex": "ix",
                    "preserveNullAndEmptyArrays": True,
                }
            },
            {"$sort": {"_id": 1, "m._id": 1}},
        ],
        expected=[
            {"_id": 1, "j": 1, "m": {"_id": 103, "j": 2, "n": "r"}, "ix": Int64(0)},
            {"_id": 2, "j": 2, "m": {"_id": 103, "j": 2, "n": "r"}, "ix": Int64(0)},
            {"_id": 3, "j": 7, "m": {"_id": 103, "j": 2, "n": "r"}, "ix": Int64(0)},
        ],
        msg="Should keep unmatched input with a null array index",
    ),
    LookupTestCase(
        "correlated_let_plain",
        docs=_LEFT_DOCS,
        foreign_docs=_RIGHT_DOCS,
        pipeline=[
            {
                "$lookup": {
                    "from": FOREIGN,
                    "let": {"lj": "$j"},
                    "pipeline": [{"$match": {"$expr": {"$eq": ["$j", "$$lj"]}}}],
                    "as": "m",
                }
            },
            {"$unwind": {"path": "$m"}},
            {"$sort": {"_id": 1, "m._id": 1}},
        ],
        expected=[
            {"_id": 1, "j": 1, "m": {"_id": 101, "j": 1, "n": "p"}},
            {"_id": 1, "j": 1, "m": {"_id": 102, "j": 1, "n": "q"}},
            {"_id": 2, "j": 2, "m": {"_id": 103, "j": 2, "n": "r"}},
        ],
        msg="Should emit one document per joined document and drop unmatched input",
    ),
    LookupTestCase(
        "correlated_let_include_array_index",
        docs=_LEFT_DOCS,
        foreign_docs=_RIGHT_DOCS,
        pipeline=[
            {
                "$lookup": {
                    "from": FOREIGN,
                    "let": {"lj": "$j"},
                    "pipeline": [{"$match": {"$expr": {"$eq": ["$j", "$$lj"]}}}],
                    "as": "m",
                }
            },
            {"$unwind": {"path": "$m", "includeArrayIndex": "ix"}},
            {"$sort": {"_id": 1, "m._id": 1}},
        ],
        expected=[
            {"_id": 1, "j": 1, "m": {"_id": 101, "j": 1, "n": "p"}, "ix": Int64(0)},
            {"_id": 1, "j": 1, "m": {"_id": 102, "j": 1, "n": "q"}, "ix": Int64(1)},
            {"_id": 2, "j": 2, "m": {"_id": 103, "j": 2, "n": "r"}, "ix": Int64(0)},
        ],
        msg="Should emit one document per joined document with its array index",
    ),
    LookupTestCase(
        "correlated_let_preserve_null_and_empty",
        docs=_LEFT_DOCS,
        foreign_docs=_RIGHT_DOCS,
        pipeline=[
            {
                "$lookup": {
                    "from": FOREIGN,
                    "let": {"lj": "$j"},
                    "pipeline": [{"$match": {"$expr": {"$eq": ["$j", "$$lj"]}}}],
                    "as": "m",
                }
            },
            {"$unwind": {"path": "$m", "preserveNullAndEmptyArrays": True}},
            {"$sort": {"_id": 1, "m._id": 1}},
        ],
        expected=[
            {"_id": 1, "j": 1, "m": {"_id": 101, "j": 1, "n": "p"}},
            {"_id": 1, "j": 1, "m": {"_id": 102, "j": 1, "n": "q"}},
            {"_id": 2, "j": 2, "m": {"_id": 103, "j": 2, "n": "r"}},
            {"_id": 3, "j": 7},
        ],
        msg="Should keep unmatched input without the output field",
    ),
    LookupTestCase(
        "correlated_let_index_and_preserve",
        docs=_LEFT_DOCS,
        foreign_docs=_RIGHT_DOCS,
        pipeline=[
            {
                "$lookup": {
                    "from": FOREIGN,
                    "let": {"lj": "$j"},
                    "pipeline": [{"$match": {"$expr": {"$eq": ["$j", "$$lj"]}}}],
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
            {"$sort": {"_id": 1, "m._id": 1}},
        ],
        expected=[
            {"_id": 1, "j": 1, "m": {"_id": 101, "j": 1, "n": "p"}, "ix": Int64(0)},
            {"_id": 1, "j": 1, "m": {"_id": 102, "j": 1, "n": "q"}, "ix": Int64(1)},
            {"_id": 2, "j": 2, "m": {"_id": 103, "j": 2, "n": "r"}, "ix": Int64(0)},
            {"_id": 3, "j": 7, "ix": None},
        ],
        msg="Should keep unmatched input with a null array index",
    ),
    LookupTestCase(
        "uncorrelated_pipeline_no_match_preserve",
        docs=_LEFT_DOCS,
        foreign_docs=_RIGHT_DOCS,
        pipeline=[
            {"$lookup": {"from": FOREIGN, "pipeline": [{"$match": {"n": "none"}}], "as": "m"}},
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
            {"_id": 1, "j": 1, "ix": None},
            {"_id": 2, "j": 2, "ix": None},
            {"_id": 3, "j": 7, "ix": None},
        ],
        msg="Should keep every document with a null array index when nothing joins",
    ),
    LookupTestCase(
        "local_foreign_index_path_collides_with_field",
        docs=_LEFT_DOCS,
        foreign_docs=_RIGHT_DOCS,
        pipeline=[
            {"$lookup": {"from": FOREIGN, "localField": "j", "foreignField": "j", "as": "m"}},
            {"$unwind": {"path": "$m", "includeArrayIndex": "j"}},
            {"$sort": {"_id": 1, "m._id": 1}},
        ],
        expected=[
            {"_id": 1, "j": Int64(0), "m": {"_id": 101, "j": 1, "n": "p"}},
            {"_id": 1, "j": Int64(1), "m": {"_id": 102, "j": 1, "n": "q"}},
            {"_id": 2, "j": Int64(0), "m": {"_id": 103, "j": 2, "n": "r"}},
        ],
        msg="Should overwrite the existing field with the array index",
    ),
    LookupTestCase(
        "local_foreign_then_match_on_unwound_field",
        docs=_LEFT_DOCS,
        foreign_docs=_RIGHT_DOCS,
        pipeline=[
            {"$lookup": {"from": FOREIGN, "localField": "j", "foreignField": "j", "as": "m"}},
            {"$unwind": "$m"},
            {"$match": {"m.n": {"$in": ["q", "r"]}}},
            {"$sort": {"_id": 1}},
        ],
        expected=[
            {"_id": 1, "j": 1, "m": {"_id": 102, "j": 1, "n": "q"}},
            {"_id": 2, "j": 2, "m": {"_id": 103, "j": 2, "n": "r"}},
        ],
        msg="Should merged $lookup+$unwind followed by a $match on the unwound field",
    ),
]

STAGES_COMBINATION_LOOKUP_UNWIND_ALL_TESTS = LOOKUP_FOLLOWED_BY_UNWIND_OF_ITS_OUTPUT_TESTS


@pytest.mark.aggregate
@pytest.mark.parametrize("test", pytest_params(STAGES_COMBINATION_LOOKUP_UNWIND_ALL_TESTS))
def test_stages_combination_lookup_unwind(collection, test):
    """Test $lookup followed by $unwind of its output field."""
    with setup_lookup(collection, test) as foreign_name:
        result = execute_command(collection, build_lookup_command(collection, test, foreign_name))
    assertSuccess(result, test.expected, msg=test.msg)
