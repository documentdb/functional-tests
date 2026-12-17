"""
Tests for $setWindowFields with a partitionBy that is a computed expression.

Covers: numeric and string computed keys, a key that is missing for every
document, a key that evaluates to an array, and a key read from a variable.
"""

from documentdb_tests.framework.assertions import assertFailureCode, assertSuccess
from documentdb_tests.framework.error_codes import TYPE_MISMATCH_ERROR
from documentdb_tests.framework.executor import execute_command

DOCS = [
    {"_id": 1, "v": 1, "arr": [1, 2], "name": "Red"},
    {"_id": 2, "v": 2, "arr": [3], "name": "red"},
    {"_id": 3, "v": 3, "name": "Blue"},
    {"_id": 4, "v": 4, "arr": [], "name": "blue"},
]


def _running_total(collection, partition_by, **extra):
    collection.insert_many(DOCS)
    return execute_command(
        collection,
        {
            "aggregate": collection.name,
            "pipeline": [
                {
                    "$setWindowFields": {
                        "partitionBy": partition_by,
                        "sortBy": {"_id": 1},
                        "output": {
                            "total": {
                                "$sum": "$v",
                                "window": {"documents": ["unbounded", "current"]},
                            }
                        },
                    }
                }
            ],
            "cursor": {},
            **extra,
        },
    )


def _with_totals(totals):
    return [{**doc, "total": total} for doc, total in zip(DOCS, totals)]


# Property [Expression Partition Key]: documents are grouped by the computed key.


def test_partitionBy_numeric_expression(collection):
    """A numeric computed key splits documents into one partition per value."""
    result = _running_total(collection, {"$mod": ["$v", 2]})
    assertSuccess(
        result,
        _with_totals([1, 2, 4, 6]),
        ignore_doc_order=True,
        msg="Running totals should restart for each value of the computed key",
    )


def test_partitionBy_string_expression(collection):
    """A string computed key groups values that compute to the same string."""
    result = _running_total(collection, {"$toLower": "$name"})
    assertSuccess(
        result,
        _with_totals([1, 3, 3, 7]),
        ignore_doc_order=True,
        msg="Names that lower-case to the same string should share one partition",
    )


def test_partitionBy_missing_valued_expression(collection):
    """A key that is missing for every document puts all documents in one partition."""
    result = _running_total(collection, {"$arrayElemAt": ["$arr", 10]})
    assertSuccess(
        result,
        _with_totals([1, 3, 6, 10]),
        ignore_doc_order=True,
        msg="A key that evaluates to missing should put every document in one partition",
    )


def test_partitionBy_variable_expression(collection):
    """A key read from a command variable puts all documents in one partition."""
    result = _running_total(collection, "$$p.k", let={"p": {"k": 1}})
    assertSuccess(
        result,
        _with_totals([1, 3, 6, 10]),
        ignore_doc_order=True,
        msg="A key read from a variable should put every document in one partition",
    )


def test_partitionBy_array_valued_expression(collection):
    """A computed key that evaluates to an array is rejected."""
    result = _running_total(collection, {"$concatArrays": ["$arr", []]})
    assertFailureCode(
        result,
        TYPE_MISMATCH_ERROR,
        msg="A partition key that evaluates to an array should fail with error 14",
    )
