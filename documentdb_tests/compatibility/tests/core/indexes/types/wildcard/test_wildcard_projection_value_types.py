"""Tests for wildcardProjection values of numeric or boolean types not covered by the projection
spelling tests (NaN, infinity, true and a long zero): the index is created and a hinted query is
served."""

import pytest
from bson import Int64

from documentdb_tests.compatibility.tests.core.indexes.commands.utils.index_test_case import (
    IndexQueryTestCase,
)
from documentdb_tests.framework.assertions import assertSuccess
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_constants import FLOAT_INFINITY, FLOAT_NAN

pytestmark = pytest.mark.index

_DOCS = (
    {"_id": 1, "a": 1, "b": 1},
    {"_id": 2, "a": 2, "b": 2},
)


def _inclusion(case_id, value, type_name):
    return IndexQueryTestCase(
        id=case_id,
        indexes=({"key": {"$**": 1}, "name": "wc_value", "wildcardProjection": {"a": value}},),
        doc=_DOCS,
        filter={"a": 2},
        hint="wc_value",
        expected=[{"_id": 2, "a": 2, "b": 2}],
        msg=f"A {type_name} inclusion value should create the index and serve a query on a",
    )


def _exclusion(case_id, value, type_name):
    return IndexQueryTestCase(
        id=case_id,
        indexes=({"key": {"$**": 1}, "name": "wc_value", "wildcardProjection": {"a": value}},),
        doc=_DOCS,
        filter={"b": 2},
        hint="wc_value",
        expected=[{"_id": 2, "a": 2, "b": 2}],
        msg=f"A {type_name} exclusion value should create the index and serve a query on b",
    )


# Property [Projection Value Types]: a numeric or boolean projection value is accepted whatever
# its BSON type, non-zero or true as inclusion and zero as exclusion.
WILDCARD_PROJECTION_VALUE_TYPE_TESTS: list[IndexQueryTestCase] = [
    _inclusion("include_double_nan", FLOAT_NAN, "double NaN"),
    _inclusion("include_double_infinity", FLOAT_INFINITY, "double infinity"),
    _inclusion("include_bool_true", True, "boolean true"),
    _exclusion("exclude_long_zero", Int64(0), "long zero"),
]


@pytest.mark.parametrize("test", pytest_params(WILDCARD_PROJECTION_VALUE_TYPE_TESTS))
def test_wildcard_projection_value_types(collection, test):
    """Verify a wildcardProjection value of each numeric or boolean type is accepted."""
    execute_command(
        collection,
        {"createIndexes": collection.name, "indexes": list(test.indexes)},
    )
    collection.insert_many(list(test.doc))
    result = execute_command(
        collection, {"find": collection.name, "filter": test.filter, "hint": test.hint}
    )
    assertSuccess(result, test.expected, msg=test.msg)
