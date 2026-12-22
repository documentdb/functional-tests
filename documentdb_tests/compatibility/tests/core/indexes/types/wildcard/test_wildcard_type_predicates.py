"""Tests $type predicates through a wildcard index for each type alias, numeric codes, type arrays,
multikey and scoped paths."""

from datetime import datetime, timezone

import pytest
from bson import Decimal128, Int64, MaxKey, MinKey, ObjectId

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
    {"_id": 1, "v": "s1"},
    {"_id": 2, "v": 41},
    {"_id": 3, "v": True},
    {"_id": 4, "v": 2.25},
    {"_id": 5, "v": Int64(7)},
    {"_id": 6, "v": Decimal128("3.75")},
    {"_id": 7, "v": None},
    {"_id": 8},
    {"_id": 9, "v": {"p": 1}},
    {"_id": 10, "v": [3, 4]},
    {"_id": 11, "v": datetime(2011, 3, 4, tzinfo=timezone.utc)},
    {"_id": 12, "v": ObjectId("64a0000000000000000000d4")},
    {"_id": 13, "v": MinKey()},
    {"_id": 14, "v": MaxKey()},
    {"_id": 15, "v": ["t9", 5, False]},
)

_INDEXES_1 = ({"key": {"$**": 1}, "name": "wc"},)


# Property [Wildcard Type Predicates]: $type through a wildcard index returns exactly the
# documents holding the type, as a collection scan does.
WILDCARD_TYPE_PREDICATES_TESTS: list[IndexQueryTestCase] = [
    IndexQueryTestCase(
        id="type_string",
        indexes=_INDEXES_1,
        doc=_DOCS_1,
        filter={"v": {"$type": "string"}},
        expected=_ids(1, 15),
        msg="Should return only the documents holding a string",
    ),
    IndexQueryTestCase(
        id="type_number_alias",
        indexes=_INDEXES_1,
        doc=_DOCS_1,
        filter={"v": {"$type": "number"}},
        expected=_ids(2, 4, 5, 6, 10, 15),
        msg="Should return the documents holding any numeric type",
    ),
    IndexQueryTestCase(
        id="type_bool",
        indexes=_INDEXES_1,
        doc=_DOCS_1,
        filter={"v": {"$type": "bool"}},
        expected=_ids(3, 15),
        msg="Should return the documents holding a boolean",
    ),
    IndexQueryTestCase(
        id="type_null_not_missing",
        indexes=_INDEXES_1,
        doc=_DOCS_1,
        filter={"v": {"$type": "null"}},
        expected=_ids(7),
        msg="Should return the explicit null and not the missing field",
    ),
    IndexQueryTestCase(
        id="type_object",
        indexes=_INDEXES_1,
        doc=_DOCS_1,
        filter={"v": {"$type": "object"}},
        expected=_ids(9),
        msg="Should return the document holding an object",
    ),
    IndexQueryTestCase(
        id="type_flat_array",
        indexes=_INDEXES_1,
        doc=_DOCS_1,
        filter={"v": {"$type": "array"}},
        expected=_ids(10, 15),
        msg="Should return the documents holding an array",
    ),
    IndexQueryTestCase(
        id="type_int",
        indexes=_INDEXES_1,
        doc=_DOCS_1,
        filter={"v": {"$type": "int"}},
        expected=_ids(2, 10, 15),
        msg="Should return the documents holding an int, array elements included",
    ),
    IndexQueryTestCase(
        id="type_double",
        indexes=_INDEXES_1,
        doc=_DOCS_1,
        filter={"v": {"$type": "double"}},
        expected=_ids(4),
        msg="Should return the document holding a double",
    ),
    IndexQueryTestCase(
        id="type_numeric_code",
        indexes=_INDEXES_1,
        doc=_DOCS_1,
        filter={"v": {"$type": 2}},
        expected=_ids(1, 15),
        msg="Should return the documents holding a string, by numeric code",
    ),
    IndexQueryTestCase(
        id="type_date",
        indexes=_INDEXES_1,
        doc=_DOCS_1,
        filter={"v": {"$type": "date"}},
        expected=_ids(11),
        msg="Should return the document holding a date",
    ),
    IndexQueryTestCase(
        id="type_objectid",
        indexes=_INDEXES_1,
        doc=_DOCS_1,
        filter={"v": {"$type": "objectId"}},
        expected=_ids(12),
        msg="Should return the document holding an ObjectId",
    ),
    IndexQueryTestCase(
        id="type_minkey",
        indexes=_INDEXES_1,
        doc=_DOCS_1,
        filter={"v": {"$type": "minKey"}},
        expected=_ids(13),
        msg="Should return the document holding MinKey",
    ),
    IndexQueryTestCase(
        id="type_maxkey",
        indexes=_INDEXES_1,
        doc=_DOCS_1,
        filter={"v": {"$type": "maxKey"}},
        expected=_ids(14),
        msg="Should return the document holding MaxKey",
    ),
    IndexQueryTestCase(
        id="type_on_multikey",
        indexes=_INDEXES_1,
        doc=(
            {"_id": 1, "v": [2, "t1", True]},
            {"_id": 2, "v": [2, 3]},
            {"_id": 3, "v": ["t2", "t3"]},
        ),
        filter={"v": {"$type": "string"}},
        expected=_ids(1, 3),
        msg="Should return the arrays holding a string element",
    ),
    IndexQueryTestCase(
        id="type_scoped_in_scope",
        indexes=({"key": {"s.$**": 1}, "name": "ws"},),
        doc=(
            {"_id": 1, "s": {"n": "t1"}, "o": 4},
            {"_id": 2, "s": {"n": 5}, "o": "t2"},
        ),
        filter={"s.n": {"$type": "string"}},
        expected=_ids(1),
        msg="Should return the document whose in-scope field is a string",
    ),
    IndexQueryTestCase(
        id="type_array_of_types_string_bool",
        indexes=_INDEXES_1,
        doc=_DOCS_1,
        filter={"v": {"$type": ["string", "bool"]}},
        expected=_ids(1, 3, 15),
        msg="Should return the documents holding either type",
    ),
    IndexQueryTestCase(
        id="type_array_of_types_int_long",
        indexes=_INDEXES_1,
        doc=_DOCS_1,
        filter={"v": {"$type": ["int", "long"]}},
        expected=_ids(2, 5, 10, 15),
        msg="Should return the documents holding either integer type",
    ),
    IndexQueryTestCase(
        id="type_array_of_types_int_string",
        indexes=_INDEXES_1,
        doc=_DOCS_1,
        filter={"v": {"$type": ["int", "string"]}},
        expected=_ids(1, 2, 10, 15),
        msg="Should return the documents holding either type",
    ),
    IndexQueryTestCase(
        id="type_array_of_types_four",
        indexes=_INDEXES_1,
        doc=_DOCS_1,
        filter={"v": {"$type": ["string", "bool", "int", "date"]}},
        expected=_ids(1, 2, 3, 10, 11, 15),
        msg="Should return the documents holding any listed type",
    ),
    IndexQueryTestCase(
        id="type_and_range_same_field",
        indexes=_INDEXES_1,
        doc=_DOCS_1,
        filter={"v": {"$type": "string", "$gt": "s"}},
        expected=_ids(1, 15),
        msg="Should return the strings above the bound",
    ),
    IndexQueryTestCase(
        id="type_and_range_two_paths",
        indexes=_INDEXES_1,
        doc=(
            {"_id": 1, "p": "t1", "q": 9},
            {"_id": 2, "p": "t2", "q": 2},
            {"_id": 3, "p": 6, "q": 8},
        ),
        filter={"p": {"$type": "string"}, "q": {"$gt": 4}},
        expected=_ids(1),
        msg="Should return the document matching both predicates",
    ),
]

ALL_TESTS = WILDCARD_TYPE_PREDICATES_TESTS


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_wildcard_type_predicates(collection, test):
    """Test $type results through wildcard indexes."""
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
