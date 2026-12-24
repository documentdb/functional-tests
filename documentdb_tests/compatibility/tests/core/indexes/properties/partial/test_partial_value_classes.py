"""Tests for partialFilterExpression values of types whose text form the server keeps in the
index predicate: ObjectId, dates before 1970, negative longs and special Decimal128 values."""

from datetime import datetime, timezone

import pytest
from bson import Decimal128, Int64, ObjectId

from documentdb_tests.compatibility.tests.core.indexes.commands.utils.index_test_case import (
    IndexQueryTestCase,
)
from documentdb_tests.framework.assertions import assertSuccess
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_constants import (
    DECIMAL128_INFINITY,
    DECIMAL128_NAN,
)

pytestmark = pytest.mark.index

_DATE_1960 = datetime(1960, 1, 1, tzinfo=timezone.utc)
_DATE_1950 = datetime(1950, 1, 1, tzinfo=timezone.utc)
_DATE_1965 = datetime(1965, 1, 1, tzinfo=timezone.utc)
_DATE_1961 = datetime(1961, 1, 1, tzinfo=timezone.utc)
_OID = ObjectId("0123456789abcdef01234567")
_OTHER_OID = ObjectId("0123456789abcdef01234568")


def _case(case_id, operator, value, matching, other, msg):
    return IndexQueryTestCase(
        id=case_id,
        indexes=(
            {
                "key": {"b": 1},
                "name": "idx_partial_value",
                "partialFilterExpression": {"a": {operator: value}},
            },
        ),
        doc=(
            {"_id": 1, "a": matching, "b": 1},
            {"_id": 2, "a": other, "b": 2},
        ),
        filter={"a": {operator: value}},
        hint="idx_partial_value",
        expected=[{"_id": 1, "a": matching, "b": 1}],
        msg=msg,
    )


# Property [Partial Predicate Values]: a predicate on a value of each of these types is kept
# in the index definition, and the hinted query returns only the documents that satisfy it.
PARTIAL_VALUE_CLASS_TESTS: list[IndexQueryTestCase] = [
    _case(
        "eq_objectid",
        "$eq",
        _OID,
        _OID,
        _OTHER_OID,
        "A partial index on an ObjectId equality should return only the matching document",
    ),
    _case(
        "eq_date_before_epoch",
        "$eq",
        _DATE_1960,
        _DATE_1960,
        _DATE_1961,
        "A partial index on an equality with a date before 1970 should return only the "
        "matching document",
    ),
    _case(
        "eq_long_negative",
        "$eq",
        Int64(-5),
        Int64(-5),
        Int64(-6),
        "A partial index on an equality with a negative long should return only the "
        "matching document",
    ),
    _case(
        "eq_decimal_nan",
        "$eq",
        DECIMAL128_NAN,
        DECIMAL128_NAN,
        Decimal128("1"),
        "A partial index on a Decimal128 NaN equality should return only the NaN document",
    ),
    _case(
        "eq_decimal_infinity",
        "$eq",
        DECIMAL128_INFINITY,
        DECIMAL128_INFINITY,
        Decimal128("1"),
        "A partial index on a Decimal128 infinity equality should return only the infinite "
        "document",
    ),
    _case(
        "gt_date_before_epoch",
        "$gt",
        _DATE_1960,
        _DATE_1965,
        _DATE_1950,
        "A partial index on a range above a date before 1970 should return only the later "
        "document",
    ),
]


@pytest.mark.parametrize("test", pytest_params(PARTIAL_VALUE_CLASS_TESTS))
def test_partial_value_classes(collection, test):
    """Verify a hinted partial index serves predicates on values of each type."""
    execute_command(
        collection,
        {"createIndexes": collection.name, "indexes": list(test.indexes)},
    )
    collection.insert_many(list(test.doc))
    result = execute_command(
        collection, {"find": collection.name, "filter": test.filter, "hint": test.hint}
    )
    assertSuccess(result, test.expected, msg=test.msg)
