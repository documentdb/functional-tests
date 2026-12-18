"""Tests for $lookup into a foreign field whose values are unevenly distributed.

Covers the localField form and the let/pipeline form joining on an indexed foreign
field where one value is held by most documents and the rest are distinct. The
index only shapes the query plan; the assertions check the joined result.
"""

from dataclasses import dataclass, field
from typing import Any

import pytest

from documentdb_tests.framework.assertions import assertSuccess
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_case import BaseTestCase

pytestmark = pytest.mark.aggregate

_FOREIGN_DOCS = [{"_id": i, "s": 5 if i < 900 else i} for i in range(1000)]
_LOCAL_DOCS = [{"_id": 1, "k": 950}, {"_id": 2, "k": 6}, {"_id": 3, "k": 5}]


@dataclass(frozen=True)
class IndexedForeignCase(BaseTestCase):
    """A $lookup stage; the literal FOREIGN stands for the foreign collection's name."""

    lookup: dict[str, Any] = field(default_factory=dict)
    project: dict[str, Any] = field(default_factory=dict)


FOREIGN = "__foreign__"

# Property [Skewed Foreign Field]: $lookup into a foreign field returns
# every foreign document with an equal value, however common the value is.
INDEXED_FOREIGN_TESTS: list[IndexedForeignCase] = [
    IndexedForeignCase(
        "lookup_into_skewed_field",
        lookup={"from": FOREIGN, "localField": "k", "foreignField": "s", "as": "m"},
        project={"n": {"$size": "$m"}},
        expected=[{"_id": 1, "n": 1}, {"_id": 2, "n": 0}, {"_id": 3, "n": 900}],
        msg="Should join one rare match, none for a missing value and all 900 for the common value",
    ),
    IndexedForeignCase(
        "lookup_expr_into_skewed_field",
        lookup={
            "from": FOREIGN,
            "let": {"kk": "$k"},
            "pipeline": [{"$match": {"$expr": {"$eq": ["$s", "$$kk"]}}}, {"$project": {"_id": 1}}],
            "as": "m",
        },
        project={"n": {"$size": "$m"}},
        expected=[{"_id": 1, "n": 1}, {"_id": 2, "n": 0}, {"_id": 3, "n": 900}],
        msg="Should join one rare match, none for a missing value and all 900 through a pipeline",
    ),
]


@pytest.mark.parametrize("test", pytest_params(INDEXED_FOREIGN_TESTS))
def test_lookup_indexed_foreign_field(database_client, collection, test):
    """Test $lookup into a foreign field with one dominant value."""
    foreign = database_client[f"{collection.name}_foreign"]
    try:
        foreign.insert_many(_FOREIGN_DOCS)
        foreign.create_index("s")
        collection.insert_many(_LOCAL_DOCS)
        lookup = {k: (foreign.name if v == FOREIGN else v) for k, v in test.lookup.items()}
        cmd = {
            "aggregate": collection.name,
            "pipeline": [{"$lookup": lookup}, {"$project": test.project}, {"$sort": {"_id": 1}}],
            "cursor": {},
        }
        result = execute_command(collection, cmd)
        assertSuccess(result, test.expected, msg=test.msg)
    finally:
        foreign.drop()
