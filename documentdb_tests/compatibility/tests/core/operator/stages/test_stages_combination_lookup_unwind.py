"""Tests for $lookup followed by $unwind with includeArrayIndex and preserve."""

from __future__ import annotations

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

# Property [Absorbed $unwind Options]:
# the $unwind that follows a $lookup adds a zero-based Int64 index per joined
# document, a null index for a preserved unmatched document, and honours collisions
# between the joined path and the index path.
LOOKUP_UNWIND_TESTS: list[LookupTestCase] = [
    LookupTestCase(
        "single_match_index_zero",
        docs=[{"_id": "o1", "cid": 1}],
        foreign_docs=[{"_id": "c1", "cid": 1}],
        pipeline=[
            {
                "$lookup": {
                    "from": FOREIGN,
                    "as": "cust",
                    "localField": "cid",
                    "foreignField": "cid",
                    "pipeline": [{"$sort": {"_id": 1}}],
                }
            },
            {"$unwind": {"path": "$cust", "includeArrayIndex": "pos"}},
            {"$sort": {"_id": 1, "pos": 1}},
        ],
        expected=[{"_id": "o1", "cid": 1, "cust": {"_id": "c1", "cid": 1}, "pos": Int64(0)}],
        msg="Absorbed unwind should add a zero-based index for a single match",
    ),
    LookupTestCase(
        "index_per_match",
        docs=[{"_id": "o1", "cid": 1}],
        foreign_docs=[{"_id": "c1", "cid": 1}, {"_id": "c2", "cid": 1}],
        pipeline=[
            {
                "$lookup": {
                    "from": FOREIGN,
                    "as": "cust",
                    "localField": "cid",
                    "foreignField": "cid",
                    "pipeline": [{"$sort": {"_id": 1}}],
                }
            },
            {"$unwind": {"path": "$cust", "includeArrayIndex": "pos"}},
            {"$sort": {"_id": 1, "pos": 1}},
        ],
        expected=[
            {"_id": "o1", "cid": 1, "cust": {"_id": "c1", "cid": 1}, "pos": Int64(0)},
            {"_id": "o1", "cid": 1, "cust": {"_id": "c2", "cid": 1}, "pos": Int64(1)},
        ],
        msg="Absorbed unwind should number each match in order",
    ),
    LookupTestCase(
        "unmatched_preserved_index_null",
        docs=[{"_id": "o2", "cid": 5}],
        foreign_docs=[{"_id": "c1", "cid": 1}],
        pipeline=[
            {
                "$lookup": {
                    "from": FOREIGN,
                    "as": "cust",
                    "localField": "cid",
                    "foreignField": "cid",
                }
            },
            {
                "$unwind": {
                    "path": "$cust",
                    "includeArrayIndex": "pos",
                    "preserveNullAndEmptyArrays": True,
                }
            },
            {"$sort": {"_id": 1, "pos": 1}},
        ],
        expected=[{"_id": "o2", "cid": 5, "pos": None}],
        msg="Preserved unmatched document should get a null index and no joined field",
    ),
    LookupTestCase(
        "unmatched_dropped_without_preserve",
        docs=[{"_id": "o2", "cid": 5}],
        foreign_docs=[{"_id": "c1", "cid": 1}],
        pipeline=[
            {
                "$lookup": {
                    "from": FOREIGN,
                    "as": "cust",
                    "localField": "cid",
                    "foreignField": "cid",
                }
            },
            {
                "$unwind": {
                    "path": "$cust",
                    "includeArrayIndex": "pos",
                    "preserveNullAndEmptyArrays": False,
                }
            },
            {"$sort": {"_id": 1, "pos": 1}},
        ],
        expected=[],
        msg="Unmatched document should be dropped when empty arrays are not preserved",
    ),
    LookupTestCase(
        "mixed_matched_and_unmatched",
        docs=[{"_id": "o1", "cid": 1}, {"_id": "o2", "cid": 5}],
        foreign_docs=[{"_id": "c1", "cid": 1}, {"_id": "c2", "cid": 1}],
        pipeline=[
            {
                "$lookup": {
                    "from": FOREIGN,
                    "as": "cust",
                    "localField": "cid",
                    "foreignField": "cid",
                    "pipeline": [{"$sort": {"_id": 1}}],
                }
            },
            {
                "$unwind": {
                    "path": "$cust",
                    "includeArrayIndex": "pos",
                    "preserveNullAndEmptyArrays": True,
                }
            },
            {"$sort": {"_id": 1, "pos": 1}},
        ],
        expected=[
            {"_id": "o1", "cid": 1, "cust": {"_id": "c1", "cid": 1}, "pos": Int64(0)},
            {"_id": "o1", "cid": 1, "cust": {"_id": "c2", "cid": 1}, "pos": Int64(1)},
            {"_id": "o2", "cid": 5, "pos": None},
        ],
        msg="Matched and unmatched documents should each get their own index values",
    ),
    LookupTestCase(
        "unmatched_first_then_matched",
        docs=[{"_id": "o1", "cid": 1}, {"_id": "o2", "cid": 5}],
        foreign_docs=[{"_id": "c1", "cid": 1}, {"_id": "c2", "cid": 1}],
        pipeline=[
            {"$sort": {"_id": -1}},
            {
                "$lookup": {
                    "from": FOREIGN,
                    "as": "cust",
                    "localField": "cid",
                    "foreignField": "cid",
                    "pipeline": [{"$sort": {"_id": 1}}],
                }
            },
            {
                "$unwind": {
                    "path": "$cust",
                    "includeArrayIndex": "pos",
                    "preserveNullAndEmptyArrays": True,
                }
            },
            {"$sort": {"_id": -1, "pos": 1}},
        ],
        expected=[
            {"_id": "o2", "cid": 5, "pos": None},
            {"_id": "o1", "cid": 1, "cust": {"_id": "c1", "cid": 1}, "pos": Int64(0)},
            {"_id": "o1", "cid": 1, "cust": {"_id": "c2", "cid": 1}, "pos": Int64(1)},
        ],
        msg="An unmatched document processed first should not affect later indexes",
    ),
    LookupTestCase(
        "index_resets_per_local_document",
        docs=[{"_id": "o1", "cid": 1}, {"_id": "o3", "cid": 2}],
        foreign_docs=[
            {"_id": "c1", "cid": 1},
            {"_id": "c2", "cid": 1},
            {"_id": "c3", "cid": 2},
            {"_id": "c4", "cid": 2},
        ],
        pipeline=[
            {
                "$lookup": {
                    "from": FOREIGN,
                    "as": "cust",
                    "localField": "cid",
                    "foreignField": "cid",
                    "pipeline": [{"$sort": {"_id": 1}}],
                }
            },
            {"$unwind": {"path": "$cust", "includeArrayIndex": "pos"}},
            {"$sort": {"_id": 1, "pos": 1}},
            {"$project": {"pos": 1}},
        ],
        expected=[
            {"_id": "o1", "pos": Int64(0)},
            {"_id": "o1", "pos": Int64(1)},
            {"_id": "o3", "pos": Int64(0)},
            {"_id": "o3", "pos": Int64(1)},
        ],
        msg="The index should restart at zero for each local document",
    ),
    LookupTestCase(
        "index_field_same_as_as_field",
        docs=[{"_id": "o1", "cid": 1}],
        foreign_docs=[{"_id": "c1", "cid": 1}, {"_id": "c2", "cid": 1}],
        pipeline=[
            {
                "$lookup": {
                    "from": FOREIGN,
                    "as": "cust",
                    "localField": "cid",
                    "foreignField": "cid",
                    "pipeline": [{"$sort": {"_id": 1}}],
                }
            },
            {"$unwind": {"path": "$cust", "includeArrayIndex": "cust"}},
            {"$sort": {"_id": 1, "cust": 1}},
        ],
        expected=[
            {"_id": "o1", "cid": 1, "cust": Int64(0)},
            {"_id": "o1", "cid": 1, "cust": Int64(1)},
        ],
        msg="An index field equal to the joined field should hold the index",
    ),
    LookupTestCase(
        "existing_fields_overwritten",
        docs=[{"_id": "o1", "cid": 1, "cust": "old", "pos": "oldpos"}],
        foreign_docs=[{"_id": "c1", "cid": 1}, {"_id": "c2", "cid": 1}],
        pipeline=[
            {
                "$lookup": {
                    "from": FOREIGN,
                    "as": "cust",
                    "localField": "cid",
                    "foreignField": "cid",
                    "pipeline": [{"$sort": {"_id": 1}}],
                }
            },
            {
                "$unwind": {
                    "path": "$cust",
                    "includeArrayIndex": "pos",
                    "preserveNullAndEmptyArrays": False,
                }
            },
            {"$sort": {"_id": 1, "pos": 1}},
        ],
        expected=[
            {"_id": "o1", "cid": 1, "cust": {"_id": "c1", "cid": 1}, "pos": Int64(0)},
            {"_id": "o1", "cid": 1, "cust": {"_id": "c2", "cid": 1}, "pos": Int64(1)},
        ],
        msg="Existing joined and index fields should be replaced",
    ),
    LookupTestCase(
        "sub_pipeline_form",
        docs=[{"_id": "o1", "cid": 1}],
        foreign_docs=[{"_id": "c1", "cid": 1}, {"_id": "c2", "cid": 1}],
        pipeline=[
            {
                "$lookup": {
                    "from": FOREIGN,
                    "as": "cust",
                    "let": {"c": "$cid"},
                    "pipeline": [
                        {"$match": {"$expr": {"$eq": ["$cid", "$$c"]}}},
                        {"$sort": {"_id": 1}},
                    ],
                }
            },
            {"$unwind": {"path": "$cust", "includeArrayIndex": "pos"}},
            {"$sort": {"_id": 1, "pos": 1}},
        ],
        expected=[
            {"_id": "o1", "cid": 1, "cust": {"_id": "c1", "cid": 1}, "pos": Int64(0)},
            {"_id": "o1", "cid": 1, "cust": {"_id": "c2", "cid": 1}, "pos": Int64(1)},
        ],
        msg="Absorbed unwind should number matches of a lookup with a sub-pipeline",
    ),
    LookupTestCase(
        "index_path_parent_of_as_path",
        docs=[{"_id": "o1", "cid": 1}],
        foreign_docs=[{"_id": "c1", "cid": 1}, {"_id": "c2", "cid": 1}],
        pipeline=[
            {
                "$lookup": {
                    "from": FOREIGN,
                    "as": "out.c",
                    "localField": "cid",
                    "foreignField": "cid",
                    "pipeline": [{"$sort": {"_id": 1}}],
                }
            },
            {"$unwind": {"path": "$out.c", "includeArrayIndex": "out"}},
            {"$sort": {"_id": 1, "out": 1}},
        ],
        expected=[
            {"_id": "o1", "cid": 1, "out": Int64(0)},
            {"_id": "o1", "cid": 1, "out": Int64(1)},
        ],
        msg="An index path that is the parent of the joined path should replace it",
    ),
    LookupTestCase(
        "as_path_parent_of_index_path",
        docs=[{"_id": "o1", "cid": 1}],
        foreign_docs=[{"_id": "c1", "cid": 1}, {"_id": "c2", "cid": 1}],
        pipeline=[
            {
                "$lookup": {
                    "from": FOREIGN,
                    "as": "out",
                    "localField": "cid",
                    "foreignField": "cid",
                    "pipeline": [{"$sort": {"_id": 1}}],
                }
            },
            {"$unwind": {"path": "$out", "includeArrayIndex": "out.pos"}},
            {"$sort": {"_id": 1, "out.pos": 1}},
        ],
        expected=[
            {"_id": "o1", "cid": 1, "out": {"_id": "c1", "cid": 1, "pos": Int64(0)}},
            {"_id": "o1", "cid": 1, "out": {"_id": "c2", "cid": 1, "pos": Int64(1)}},
        ],
        msg="An index path below the joined path should be added to the match",
    ),
    LookupTestCase(
        "index_and_as_sibling_paths",
        docs=[{"_id": "o1", "cid": 1}],
        foreign_docs=[{"_id": "c1", "cid": 1}, {"_id": "c2", "cid": 1}],
        pipeline=[
            {
                "$lookup": {
                    "from": FOREIGN,
                    "as": "out.cust",
                    "localField": "cid",
                    "foreignField": "cid",
                    "pipeline": [{"$sort": {"_id": 1}}],
                }
            },
            {"$unwind": {"path": "$out.cust", "includeArrayIndex": "out.pos"}},
            {"$sort": {"_id": 1, "out.pos": 1}},
        ],
        expected=[
            {"_id": "o1", "cid": 1, "out": {"cust": {"_id": "c1", "cid": 1}, "pos": Int64(0)}},
            {"_id": "o1", "cid": 1, "out": {"cust": {"_id": "c2", "cid": 1}, "pos": Int64(1)}},
        ],
        msg="Sibling joined and index paths should both be set under one parent",
    ),
    LookupTestCase(
        "deep_distinct_nested_paths",
        docs=[{"_id": "o1", "cid": 1}],
        foreign_docs=[{"_id": "c1", "cid": 1}, {"_id": "c2", "cid": 1}],
        pipeline=[
            {
                "$lookup": {
                    "from": FOREIGN,
                    "as": "p.q.cust",
                    "localField": "cid",
                    "foreignField": "cid",
                    "pipeline": [{"$sort": {"_id": 1}}],
                }
            },
            {"$unwind": {"path": "$p.q.cust", "includeArrayIndex": "p.r.s.pos"}},
            {"$sort": {"_id": 1, "p.r.s.pos": 1}},
        ],
        expected=[
            {
                "_id": "o1",
                "cid": 1,
                "p": {"q": {"cust": {"_id": "c1", "cid": 1}}, "r": {"s": {"pos": Int64(0)}}},
            },
            {
                "_id": "o1",
                "cid": 1,
                "p": {"q": {"cust": {"_id": "c2", "cid": 1}}, "r": {"s": {"pos": Int64(1)}}},
            },
        ],
        msg="Deep joined and index paths in separate branches should both be set",
    ),
    LookupTestCase(
        "sub_pipeline_unmatched_preserved",
        docs=[{"_id": "o2", "cid": 5}],
        foreign_docs=[{"_id": "c1", "cid": 1}, {"_id": "c2", "cid": 1}],
        pipeline=[
            {
                "$lookup": {
                    "from": FOREIGN,
                    "as": "cust",
                    "let": {"c": "$cid"},
                    "pipeline": [
                        {"$match": {"$expr": {"$eq": ["$cid", "$$c"]}}},
                        {"$sort": {"_id": 1}},
                    ],
                }
            },
            {
                "$unwind": {
                    "path": "$cust",
                    "includeArrayIndex": "pos",
                    "preserveNullAndEmptyArrays": True,
                }
            },
            {"$sort": {"_id": 1, "pos": 1}},
        ],
        expected=[{"_id": "o2", "cid": 5, "pos": None}],
        msg="Preserved unmatched document of a sub-pipeline lookup should get a null index",
    ),
    LookupTestCase(
        "sub_pipeline_index_parent_of_as_path",
        docs=[{"_id": "o1", "cid": 1}],
        foreign_docs=[{"_id": "c1", "cid": 1}, {"_id": "c2", "cid": 1}],
        pipeline=[
            {
                "$lookup": {
                    "from": FOREIGN,
                    "as": "out.c",
                    "let": {"c": "$cid"},
                    "pipeline": [
                        {"$match": {"$expr": {"$eq": ["$cid", "$$c"]}}},
                        {"$sort": {"_id": 1}},
                    ],
                }
            },
            {"$unwind": {"path": "$out.c", "includeArrayIndex": "out"}},
            {"$sort": {"_id": 1, "out": 1}},
        ],
        expected=[
            {"_id": "o1", "cid": 1, "out": Int64(0)},
            {"_id": "o1", "cid": 1, "out": Int64(1)},
        ],
        msg="Sub-pipeline lookup with an index path above the joined path should hold the index",
    ),
    LookupTestCase(
        "match_on_as_subfield_after_unwind",
        docs=[{"_id": "v1", "placeKey": 1}, {"_id": "v2", "placeKey": 2}, {"_id": "v3"}],
        foreign_docs=[{"_id": 1, "kind": "park"}, {"_id": 2, "kind": "mall"}],
        pipeline=[
            {
                "$lookup": {
                    "from": FOREIGN,
                    "localField": "placeKey",
                    "foreignField": "_id",
                    "as": "place",
                }
            },
            {"$unwind": "$place"},
            {"$match": {"place.kind": "park"}},
            {"$sort": {"_id": 1}},
        ],
        expected=[{"_id": "v1", "placeKey": 1, "place": {"_id": 1, "kind": "park"}}],
        msg="A match on a joined subfield after the unwind should keep only the matching row",
    ),
    LookupTestCase(
        "match_on_index_field_after_unwind",
        docs=[{"_id": "p1", "cid": 1}],
        foreign_docs=[{"_id": "c1", "cid": 1}, {"_id": "c2", "cid": 1}, {"_id": "c3", "cid": 1}],
        pipeline=[
            {
                "$lookup": {
                    "from": FOREIGN,
                    "localField": "cid",
                    "foreignField": "cid",
                    "as": "cust",
                }
            },
            {"$unwind": {"path": "$cust", "includeArrayIndex": "pos"}},
            {"$match": {"pos": 1}},
            {"$project": {"pos": 1}},
        ],
        expected=[{"_id": "p1", "pos": Int64(1)}],
        msg="A match on the index field after the unwind should keep only that match",
    ),
]


@pytest.mark.aggregate
@pytest.mark.parametrize("test_case", pytest_params(LOOKUP_UNWIND_TESTS))
def test_stages_combination_lookup_unwind(collection, test_case: LookupTestCase):
    """Test $lookup followed by $unwind with includeArrayIndex and preserve."""
    with setup_lookup(collection, test_case) as foreign_name:
        command = build_lookup_command(collection, test_case, foreign_name)
        result = execute_command(collection, command)
        assertResult(
            result,
            expected=test_case.expected,
            error_code=test_case.error_code,
            msg=test_case.msg,
        )
