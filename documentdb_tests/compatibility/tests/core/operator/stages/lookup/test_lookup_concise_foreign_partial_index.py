"""Tests for concise $lookup whose sub-pipeline $match implies a partial index on the foreign
collection.
"""

from __future__ import annotations

from typing import Any, Callable

import pytest
from pymongo import ASCENDING, IndexModel

from documentdb_tests.compatibility.tests.core.operator.stages.lookup.utils.lookup_common import (
    FOREIGN,
    LookupTestCase,
    build_lookup_command,
    setup_lookup,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.lazy_payload import lazy
from documentdb_tests.framework.parametrize import pytest_params

LOCAL_KEYS: list[int] = [(i * 37) % 1000 for i in range(20)]
DOCS_1: list[dict[str, Any]] = lazy(lambda: [{"_id": i, "k": k} for i, k in enumerate(LOCAL_KEYS)])


def _foreign_docs() -> list[dict[str, Any]]:
    """Bulk documents plus, for the first five local keys, documents with and without `v`."""
    docs: list[dict[str, Any]] = [
        {"_id": 100000 + i, "k": i % 997, "w": i % 991, "v": i} for i in range(20000)
    ]
    for j, key in enumerate(LOCAL_KEYS[:5]):
        docs.append({"_id": 200000 + j, "k": key, "w": 5, "v": 1})
        docs.append({"_id": 300000 + j, "k": key, "w": 5})
        docs.append({"_id": 400000 + j, "k": key, "w": 6, "v": 1})
        docs.append({"_id": 500000 + j, "k": key, "w": 6})
    return docs


FOREIGN_DOCS_1: list[dict[str, Any]] = lazy(_foreign_docs)
FOREIGN_INDEXES_1: list[IndexModel] = [
    IndexModel(
        [("k", ASCENDING)], name="k_v_exists", partialFilterExpression={"v": {"$exists": True}}
    ),
    IndexModel([("w", ASCENDING)]),
]


def _expected_ids(predicate: Callable[[dict[str, Any]], bool]) -> list[dict[str, Any]]:
    """Local documents, each with the sorted _ids of the foreign documents it joins."""
    foreign = _foreign_docs()
    return [
        {
            "_id": i,
            "k": k,
            "j": sorted(
                ({"_id": d["_id"]} for d in foreign if d["k"] == k and predicate(d)),
                key=lambda d: d["_id"],
            ),
        }
        for i, k in enumerate(LOCAL_KEYS)
    ]


def _expected_counts(predicate: Callable[[dict[str, Any]], bool]) -> list[dict[str, Any]]:
    """Local documents, each with the count of the foreign documents it joins."""
    foreign = _foreign_docs()
    return [
        {
            "_id": i,
            "k": k,
            "j": [{"n": sum(1 for d in foreign if d["k"] == k and predicate(d))}],
        }
        for i, k in enumerate(LOCAL_KEYS)
    ]


def _lookup(sub_pipeline: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [
        {
            "$lookup": {
                "from": FOREIGN,
                "localField": "k",
                "foreignField": "k",
                "pipeline": sub_pipeline,
                "as": "j",
            }
        },
        {"$sort": {"_id": 1}},
    ]


# Property [Foreign Partial Index]: a concise $lookup joins the same documents whether or not its
# sub-pipeline $match implies the foreign collection's partial index filter: documents missing
# the partial filter field are excluded when the $match requires it and included when it does not.
LOOKUP_FOREIGN_PARTIAL_INDEX_TESTS_0: list[LookupTestCase] = [
    LookupTestCase(
        "concise_match_implies_partial",
        docs=DOCS_1,
        foreign_docs=FOREIGN_DOCS_1,
        foreign_indexes=FOREIGN_INDEXES_1,
        pipeline=_lookup(
            [
                {"$match": {"v": {"$exists": True}, "w": 5}},
                {"$project": {"_id": 1}},
                {"$sort": {"_id": 1}},
            ]
        ),
        expected=_expected_ids(lambda d: "v" in d and d["w"] == 5),
        msg="Should join only the foreign documents with the key, a v field and w 5",
    ),
    LookupTestCase(
        "concise_match_not_implying_partial",
        docs=DOCS_1,
        foreign_docs=FOREIGN_DOCS_1,
        foreign_indexes=FOREIGN_INDEXES_1,
        pipeline=_lookup([{"$match": {"w": 5}}, {"$project": {"_id": 1}}, {"$sort": {"_id": 1}}]),
        expected=_expected_ids(lambda d: d["w"] == 5),
        msg="Should also join the foreign documents without a v field when the $match allows them",
    ),
    LookupTestCase(
        "concise_exists_match_equals_partial_filter",
        docs=DOCS_1,
        foreign_docs=FOREIGN_DOCS_1,
        foreign_indexes=FOREIGN_INDEXES_1,
        pipeline=_lookup([{"$match": {"v": {"$exists": True}}}, {"$count": "n"}]),
        expected=_expected_counts(lambda d: "v" in d),
        msg="Should join every foreign document with the key and a v field, and none without it",
    ),
]


LOOKUP_FOREIGN_PARTIAL_INDEX_TESTS = LOOKUP_FOREIGN_PARTIAL_INDEX_TESTS_0


@pytest.mark.aggregate
@pytest.mark.parametrize("test_case", pytest_params(LOOKUP_FOREIGN_PARTIAL_INDEX_TESTS))
def test_lookup_concise_foreign_partial_index(collection, test_case: LookupTestCase):
    """Test concise $lookup results over a foreign partial index."""
    with setup_lookup(collection, test_case) as foreign_name:
        command = build_lookup_command(collection, test_case, foreign_name)
        result = execute_command(collection, command)
        assertResult(
            result,
            expected=test_case.expected,
            error_code=test_case.error_code,
            msg=test_case.msg,
        )
