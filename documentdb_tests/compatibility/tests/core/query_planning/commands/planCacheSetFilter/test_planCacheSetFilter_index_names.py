"""Tests for planCacheSetFilter with indexes given by name, read back through explain and
planCacheListFilters.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional

import pytest

from documentdb_tests.framework.assertions import assertProperties
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.property_checks import Eq
from documentdb_tests.framework.test_case import BaseTestCase

pytestmark = pytest.mark.admin

IDX_A = {"key": {"a": 1}, "name": "a_idx"}
IDX_B = {"key": {"b": 1}, "name": "b_idx"}
IDX_C = {"key": {"c": 1}, "name": "c_idx"}
EN = {"locale": "en_US"}
IDX_A_PLAIN = {"key": {"a": 1}, "name": "a_plain"}
IDX_A_EN = {"key": {"a": 1}, "name": "a_plain:en_US", "collation": EN}


@dataclass(frozen=True)
class FilterExplainCase(BaseTestCase):
    """Test case: indexes to create, the filter command, and the query that is explained."""

    documents: Optional[list] = None
    indexes: Optional[list] = None
    set_filter: Any = None
    query: Any = None
    explain_collation: Optional[dict] = None
    expected_index: Optional[str] = None
    expected_stage: Optional[str] = None


NUMBERS = [{"_id": i, "a": i, "b": i, "c": i} for i in range(10)]

# Property [Index Name Selection]: an index named in the filter is the only candidate, and a name
# that matches no index leaves no candidate.
INDEX_NAME_TESTS: list[FilterExplainCase] = [
    FilterExplainCase(
        "name_selects_the_named_index",
        documents=NUMBERS,
        indexes=[IDX_A, IDX_B],
        set_filter={"query": {"a": 2, "b": 2}, "indexes": ["b_idx"]},
        query={"a": 2, "b": 2},
        expected_index="b_idx",
        msg="Should plan the query on the index that the filter names",
    ),
    FilterExplainCase(
        "other_name_selects_the_other_index",
        documents=NUMBERS,
        indexes=[IDX_A, IDX_B],
        set_filter={"query": {"a": 2, "b": 2}, "indexes": ["a_idx"]},
        query={"a": 2, "b": 2},
        expected_index="a_idx",
        msg="Should plan the query on the other index when the filter names that one",
    ),
    FilterExplainCase(
        "name_of_no_index_falls_back_to_collection_scan",
        documents=NUMBERS,
        indexes=[IDX_A, IDX_B],
        set_filter={"query": {"a": 2, "b": 2}, "indexes": ["no_such_name"]},
        query={"a": 2, "b": 2},
        expected_stage="COLLSCAN",
        msg="Should scan the collection when the filter names no existing index",
    ),
    FilterExplainCase(
        "name_and_key_pattern_together_exclude_the_rest",
        documents=NUMBERS,
        indexes=[IDX_A, IDX_B, IDX_C],
        set_filter={"query": {"a": 2, "b": 2, "c": 2}, "indexes": ["a_idx", {"c": 1}]},
        query={"a": 2, "b": 2, "c": 2},
        expected_index="a_idx|c_idx",
        msg="Should choose only among the index named and the index matching the key pattern",
    ),
    FilterExplainCase(
        "key_pattern_with_two_same_key_indexes_uses_an_index",
        documents=[{"_id": 1, "a": "a"}],
        indexes=[IDX_A_EN, IDX_A_PLAIN],
        set_filter={"query": {"a": "a"}, "indexes": [{"a": 1}]},
        query={"a": "a"},
        expected_stage="IXSCAN",
        msg="Should use an index scan when the key pattern matches two indexes",
    ),
    FilterExplainCase(
        "key_pattern_with_collation_uses_an_index",
        documents=[{"_id": 1, "a": "a"}],
        indexes=[IDX_A_EN, IDX_A_PLAIN],
        set_filter={"query": {"a": "a"}, "collation": EN, "indexes": [{"a": 1}]},
        query={"a": "a"},
        explain_collation=EN,
        expected_stage="IXSCAN",
        msg="Should use an index scan when a collated filter names a key pattern",
    ),
    FilterExplainCase(
        "name_of_index_without_collation_cannot_serve_collated_query",
        documents=[{"_id": 1, "a": "a"}],
        indexes=[IDX_A_EN, IDX_A_PLAIN],
        set_filter={"query": {"a": "a"}, "collation": EN, "indexes": ["a_plain"]},
        query={"a": "a"},
        explain_collation=EN,
        expected_stage="COLLSCAN",
        msg="Should scan the collection when the only named index has another collation",
    ),
]


def _plan_summary(explain_result):
    """Return the filter flag, the first index scanned and the stage chain of a winning plan."""
    qp = explain_result["queryPlanner"]
    node = qp["winningPlan"]
    stages = []
    index_name = None
    while node:
        stages.append(node.get("stage"))
        if node.get("stage") in ("IXSCAN", "COUNT_SCAN", "DISTINCT_SCAN") and index_name is None:
            index_name = node.get("indexName")
        node = node.get("inputStage")
    return qp.get("indexFilterSet"), index_name, stages


@pytest.mark.parametrize("test", pytest_params(INDEX_NAME_TESTS))
def test_planCacheSetFilter_index_names(collection, test):
    """Test the winning plan of a query after a filter that names indexes."""
    collection.insert_many(test.documents)
    execute_command(collection, {"createIndexes": collection.name, "indexes": test.indexes})
    execute_command(collection, {"planCacheSetFilter": collection.name, **test.set_filter})
    find = {"find": collection.name, "filter": test.query}
    if test.explain_collation:
        find["collation"] = test.explain_collation
    result = execute_command(collection, {"explain": find, "verbosity": "queryPlanner"})

    filter_set, index_name, stages = _plan_summary(result)
    expected = {"indexFilterSet": Eq(True)}
    actual = {"indexFilterSet": filter_set}
    if test.expected_index:
        allowed = test.expected_index.split("|")
        actual["indexInAllowedSet"] = index_name in allowed
        expected["indexInAllowedSet"] = Eq(True)
        if len(allowed) == 1:
            actual["index"] = index_name
            expected["index"] = Eq(test.expected_index)
    if test.expected_stage:
        actual["usesStage"] = test.expected_stage in stages
        expected["usesStage"] = Eq(True)
        if test.expected_stage == "COLLSCAN":
            actual["usesIndexScan"] = "IXSCAN" in stages
            expected["usesIndexScan"] = Eq(False)
    assertProperties(actual, expected, msg=test.msg, raw_res=True)
