"""Tests comparisons with an empty object through a wildcard index whose wildcardProjection removes
a subfield."""

import pytest

from documentdb_tests.compatibility.tests.core.indexes.commands.utils.index_test_case import (
    IndexQueryTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

pytestmark = pytest.mark.index


def _ids(*ids):
    """Build the expected result: documents projected to _id, in _id order."""
    return [{"_id": i} for i in ids]


_DOCS_1 = (
    {"_id": 1, "a": {"x": 1, "z": 1}},
    {"_id": 2, "a": {}},
    {"_id": 3, "a": {"z": 2}},
    {"_id": 4, "b": 1},
    {"_id": 5, "a": [{}]},
    {"_id": 6, "a": [4, {}]},
    {"_id": 7, "a": 3},
    {"_id": 8, "a": {"b": {}}},
    {"_id": 9, "a": [0, {"b": {}}]},
    {"_id": 10, "a": None},
)

_INDEXES_1 = ({"key": {"$**": 1}, "name": "wc", "wildcardProjection": {"a.x": 0}},)


# Property [Wildcard Projection Empty Object]: a projected-out subfield does not make an object
# equal to {}.
WILDCARD_PROJECTION_EMPTY_OBJECT_TESTS: list[IndexQueryTestCase] = [
    IndexQueryTestCase(
        id="equality_empty_object",
        indexes=_INDEXES_1,
        doc=_DOCS_1,
        filter={"a": {}},
        expected=_ids(2, 5, 6),
        msg="Should return only the documents holding {} directly or as an element",
    ),
    IndexQueryTestCase(
        id="in_empty_object",
        indexes=_INDEXES_1,
        doc=_DOCS_1,
        filter={"a": {"$in": [{}]}},
        expected=_ids(2, 5, 6),
        msg="Should return only the documents holding {}",
    ),
    IndexQueryTestCase(
        id="all_empty_object",
        indexes=_INDEXES_1,
        doc=_DOCS_1,
        filter={"a": {"$all": [{}]}},
        expected=_ids(2, 5, 6),
        msg="Should return only the documents holding {}",
    ),
    IndexQueryTestCase(
        id="lte_empty_object",
        indexes=_INDEXES_1,
        doc=_DOCS_1,
        filter={"a": {"$lte": {}}},
        expected=_ids(2, 5, 6),
        msg="Should return the documents holding {}",
    ),
    IndexQueryTestCase(
        id="gte_empty_object",
        indexes=_INDEXES_1,
        doc=_DOCS_1,
        filter={"a": {"$gte": {}}},
        expected=_ids(1, 2, 3, 5, 6, 8, 9),
        msg="Should return every document holding an object",
    ),
    IndexQueryTestCase(
        id="in_scalar_and_empty_object",
        indexes=_INDEXES_1,
        doc=_DOCS_1,
        filter={"a": {"$in": [3, {}]}},
        expected=_ids(2, 5, 6, 7),
        msg="Should return the documents holding {} or the scalar",
    ),
    IndexQueryTestCase(
        id="dotted_equality_empty_object",
        indexes=_INDEXES_1,
        doc=_DOCS_1,
        filter={"a.b": {"$eq": {}}},
        expected=_ids(8, 9),
        msg="Should return the documents whose subfield is {}",
    ),
    IndexQueryTestCase(
        id="compound_wildcard_emptied_object",
        indexes=(
            {"key": {"k": 1, "$**": 1}, "name": "cwc", "wildcardProjection": {"k": 0, "a.x": 0}},
        ),
        doc=(
            {"_id": 1, "k": 1, "a": {"x": 2}},
            {"_id": 2, "k": 1, "a": {}},
            {"_id": 3, "k": 2, "a": {}},
        ),
        filter={"k": 1, "a": {}},
        expected=_ids(2),
        msg="Should return only the document holding {} with the matching regular field",
    ),
]

ALL_TESTS = WILDCARD_PROJECTION_EMPTY_OBJECT_TESTS


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_wildcard_projection_empty_object(collection, test):
    """Test empty-object predicates through projected wildcard indexes."""
    collection.insert_many(list(test.doc))
    collection.database.command({"createIndexes": collection.name, "indexes": list(test.indexes)})
    if test.command_options:
        pipeline = list(test.command_options["pipeline"]) + [{"$sort": {"_id": 1}}]
        cmd = {"aggregate": collection.name, "pipeline": pipeline, "cursor": {}}
    else:
        cmd = {
            "find": collection.name,
            "filter": test.filter,
            "projection": {"_id": 1},
            "sort": {"_id": 1},
        }
        if test.hint is not None:
            cmd["hint"] = test.hint
    if test.collation:
        cmd["collation"] = test.collation
    result = execute_command(collection, cmd)
    assertResult(result, expected=test.expected, error_code=test.error_code, msg=test.msg)
