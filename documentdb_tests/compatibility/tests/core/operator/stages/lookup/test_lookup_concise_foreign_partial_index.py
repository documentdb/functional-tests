"""Tests for concise $lookup whose sub-pipeline $match implies a partial index on the foreign
collection.
"""

from __future__ import annotations

from typing import Any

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

DOCS_1: list[dict[str, Any]] = lazy(lambda: [{"_id": i, "k": (i * 37) % 1000} for i in range(20)])
FOREIGN_DOCS_1: list[dict[str, Any]] = lazy(
    lambda: [{"_id": 100000 + i, "k": i % 997, "w": i % 991, "v": i} for i in range(20000)]
)
FOREIGN_INDEXES_1: list[IndexModel] = [
    IndexModel(
        [("k", ASCENDING)], name="k_v_exists", partialFilterExpression={"v": {"$exists": True}}
    ),
    IndexModel([("w", ASCENDING)]),
]

# Property [Foreign Partial Index]: a concise $lookup returns the same joined documents when the
# foreign collection has a partial index that its sub-pipeline $match implies.
LOOKUP_FOREIGN_PARTIAL_INDEX_TESTS_0: list[LookupTestCase] = [
    LookupTestCase(
        "concise_match_implies_partial",
        docs=DOCS_1,
        foreign_docs=FOREIGN_DOCS_1,
        foreign_indexes=FOREIGN_INDEXES_1,
        pipeline=[
            {
                "$lookup": {
                    "from": FOREIGN,
                    "localField": "k",
                    "foreignField": "k",
                    "pipeline": [
                        {"$match": {"v": {"$exists": True}, "w": 5}},
                        {"$project": {"_id": 1}},
                        {"$sort": {"_id": 1}},
                    ],
                    "as": "j",
                }
            },
            {"$sort": {"_id": 1}},
        ],
        expected=[
            {"_id": 0, "k": 0, "j": []},
            {"_id": 1, "k": 37, "j": []},
            {"_id": 2, "k": 74, "j": []},
            {"_id": 3, "k": 111, "j": []},
            {"_id": 4, "k": 148, "j": []},
            {"_id": 5, "k": 185, "j": []},
            {"_id": 6, "k": 222, "j": []},
            {"_id": 7, "k": 259, "j": []},
            {"_id": 8, "k": 296, "j": []},
            {"_id": 9, "k": 333, "j": []},
            {"_id": 10, "k": 370, "j": []},
            {"_id": 11, "k": 407, "j": []},
            {"_id": 12, "k": 444, "j": []},
            {"_id": 13, "k": 481, "j": []},
            {"_id": 14, "k": 518, "j": []},
            {"_id": 15, "k": 555, "j": []},
            {"_id": 16, "k": 592, "j": []},
            {"_id": 17, "k": 629, "j": []},
            {"_id": 18, "k": 666, "j": []},
            {"_id": 19, "k": 703, "j": []},
        ],
        msg="Should join only the foreign documents with the key and w 5",
    ),
    LookupTestCase(
        "concise_range_match_implies_partial",
        docs=DOCS_1,
        foreign_docs=FOREIGN_DOCS_1,
        foreign_indexes=FOREIGN_INDEXES_1,
        pipeline=[
            {
                "$lookup": {
                    "from": FOREIGN,
                    "localField": "k",
                    "foreignField": "k",
                    "pipeline": [{"$match": {"v": {"$exists": True}}}, {"$project": {"_id": 1}}],
                    "as": "j",
                }
            },
            {"$project": {"n": {"$size": "$j"}}},
            {"$sort": {"_id": 1}},
        ],
        expected=[
            {"_id": 0, "n": 21},
            {"_id": 1, "n": 21},
            {"_id": 2, "n": 20},
            {"_id": 3, "n": 20},
            {"_id": 4, "n": 20},
            {"_id": 5, "n": 20},
            {"_id": 6, "n": 20},
            {"_id": 7, "n": 20},
            {"_id": 8, "n": 20},
            {"_id": 9, "n": 20},
            {"_id": 10, "n": 20},
            {"_id": 11, "n": 20},
            {"_id": 12, "n": 20},
            {"_id": 13, "n": 20},
            {"_id": 14, "n": 20},
            {"_id": 15, "n": 20},
            {"_id": 16, "n": 20},
            {"_id": 17, "n": 20},
            {"_id": 18, "n": 20},
            {"_id": 19, "n": 20},
        ],
        msg=(
            "Should join every foreign document with the key when the $match is the partial "
            "filter itself"
        ),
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
