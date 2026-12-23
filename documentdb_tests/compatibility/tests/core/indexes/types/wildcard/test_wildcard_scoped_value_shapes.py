"""Tests for the value shapes a wildcard index keys: a scoped ("a.$**") index over a scalar,
string, null, empty document, array, empty array, missing path, a path through a scalar and an
array holding an empty document, the full "$**" index over arrays holding an empty document, and
an update that turns a scoped scalar into an array."""

import pytest

from documentdb_tests.compatibility.tests.core.indexes.commands.utils.index_test_case import (
    IndexQueryTestCase,
)
from documentdb_tests.framework.assertions import assertSuccess
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

pytestmark = pytest.mark.index

SCOPED = ({"key": {"a.$**": 1}, "name": "ix"},)
FULL = ({"key": {"$**": 1}, "name": "ix"},)
ARRAY_WITH_EMPTY_DOC = ({"_id": 1, "a": [{"b": 5}, {}]}, {"_id": 2, "a": [{"b": 6}]})

# Property [Scoped Wildcard Value Shapes]: a scoped wildcard index keys the value at its path
# whatever its shape, and a hinted query returns the same documents a collection scan does.
SCOPED_VALUE_SHAPE_TESTS: list[IndexQueryTestCase] = [
    IndexQueryTestCase(
        id="scoped_scalar_value",
        indexes=SCOPED,
        doc=({"_id": 1, "a": 5}, {"_id": 2, "a": 7}),
        filter={"a": 5},
        hint="ix",
        expected=[{"_id": 1, "a": 5}],
        msg="Scoped wildcard index should serve equality on a scalar at its own path",
    ),
    IndexQueryTestCase(
        id="scoped_string_value",
        indexes=SCOPED,
        doc=({"_id": 1, "a": "x"}, {"_id": 2, "a": "y"}),
        filter={"a": "y"},
        hint="ix",
        expected=[{"_id": 2, "a": "y"}],
        msg="Scoped wildcard index should serve equality on a string at its own path",
    ),
    IndexQueryTestCase(
        id="scoped_null_value_exists",
        indexes=SCOPED,
        doc=({"_id": 1, "a": None}, {"_id": 2, "b": 1}),
        filter={"a": {"$exists": True}},
        hint="ix",
        expected=[{"_id": 1, "a": None}],
        msg="Scoped wildcard index should key a null at its path and skip a document without it",
    ),
    IndexQueryTestCase(
        id="scoped_empty_object_value",
        indexes=SCOPED,
        doc=({"_id": 1, "a": {}}, {"_id": 2, "a": {"b": 1}}),
        filter={"a": {}},
        hint="ix",
        expected=[{"_id": 1, "a": {}}],
        msg="Scoped wildcard index should match an empty document at its path only",
    ),
    IndexQueryTestCase(
        id="scoped_array_value",
        indexes=SCOPED,
        doc=({"_id": 1, "a": [5, 6]}, {"_id": 2, "a": 7}),
        filter={"a": 6},
        hint="ix",
        expected=[{"_id": 1, "a": [5, 6]}],
        msg="Scoped wildcard index should key each element of an array at its path",
    ),
    IndexQueryTestCase(
        id="scoped_empty_array_value",
        indexes=SCOPED,
        doc=({"_id": 1, "a": []}, {"_id": 2, "a": [1]}),
        filter={"a": []},
        hint="ix",
        expected=[{"_id": 1, "a": []}],
        msg="Scoped wildcard index should match an empty array at its path only",
    ),
    IndexQueryTestCase(
        id="scoped_path_missing_exists",
        indexes=SCOPED,
        doc=({"_id": 1, "a": 5}, {"_id": 2, "b": 5}),
        filter={"a": {"$exists": True}},
        hint="ix",
        expected=[{"_id": 1, "a": 5}],
        msg="Scoped wildcard index should return no document that lacks its path",
    ),
    IndexQueryTestCase(
        id="scoped_path_through_scalar_exists",
        indexes=({"key": {"a.b.$**": 1}, "name": "ix"},),
        doc=({"_id": 1, "a": 1}, {"_id": 2, "a": {"b": 2}}),
        filter={"a.b": {"$exists": True}},
        hint="ix",
        expected=[{"_id": 2, "a": {"b": 2}}],
        msg="Scoped wildcard index should return no document whose path crosses a scalar",
    ),
    IndexQueryTestCase(
        id="scoped_array_with_empty_object",
        indexes=SCOPED,
        doc=ARRAY_WITH_EMPTY_DOC,
        filter={"a": {}},
        hint="ix",
        expected=[{"_id": 1, "a": [{"b": 5}, {}]}],
        msg="Scoped wildcard index should match an empty document held in an array at its path",
    ),
    IndexQueryTestCase(
        id="scoped_array_with_empty_object_leaf",
        indexes=SCOPED,
        doc=ARRAY_WITH_EMPTY_DOC,
        filter={"a.b": 5},
        hint="ix",
        expected=[{"_id": 1, "a": [{"b": 5}, {}]}],
        msg="Scoped wildcard index should key a leaf of a document held in an array at its path",
    ),
    IndexQueryTestCase(
        id="full_array_holding_empty_object",
        indexes=FULL,
        doc=({"_id": 1, "a": [{}]}, {"_id": 2, "a": [1]}),
        filter={"a": {}},
        hint="ix",
        expected=[{"_id": 1, "a": [{}]}],
        msg="Wildcard index should match an empty document held in an array",
    ),
    IndexQueryTestCase(
        id="full_array_holding_empty_object_and_scalar",
        indexes=FULL,
        doc=({"_id": 1, "a": [{}, 3]}, {"_id": 2, "a": [3]}),
        filter={"a": {}},
        hint="ix",
        expected=[{"_id": 1, "a": [{}, 3]}],
        msg="Wildcard index should match an array holding an empty document and a scalar",
    ),
]


@pytest.mark.parametrize("test", pytest_params(SCOPED_VALUE_SHAPE_TESTS))
def test_wildcard_scoped_value_shape(collection, test):
    """Verify a wildcard index serves queries on every value shape at its path."""
    execute_command(collection, {"createIndexes": collection.name, "indexes": list(test.indexes)})
    collection.insert_many(list(test.doc))
    result = execute_command(
        collection,
        {"find": collection.name, "filter": test.filter, "hint": test.hint, "sort": {"_id": 1}},
    )
    assertSuccess(result, test.expected, msg=test.msg)


def test_wildcard_scoped_update_scalar_to_array(collection):
    """Verify a scoped wildcard index keys the elements an update writes in place of a scalar."""
    execute_command(collection, {"createIndexes": collection.name, "indexes": list(SCOPED)})
    collection.insert_many([{"_id": 1, "a": 5}, {"_id": 2, "a": 7}])
    execute_command(
        collection,
        {"update": collection.name, "updates": [{"q": {"_id": 2}, "u": {"$set": {"a": [9, 8]}}}]},
    )
    result = execute_command(
        collection, {"find": collection.name, "filter": {"a": 9}, "hint": "ix"}
    )
    assertSuccess(
        result,
        [{"_id": 2, "a": [9, 8]}],
        msg="Scoped wildcard index should match an element of an array written by an update",
    )
