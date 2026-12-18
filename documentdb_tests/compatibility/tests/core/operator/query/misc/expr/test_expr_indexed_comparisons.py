"""Tests for $expr comparisons on a field that has an index: operand order, null, undefined and
$and.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import pytest
from bson.raw_bson import RawBSONDocument

from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_case import BaseTestCase


@dataclass(frozen=True)
class IndexedExprCase(BaseTestCase):
    """A find on the indexed field `val` with an $expr filter or an undefined operand."""

    expr: Any = None
    undefined_op: str | None = None
    docs: list[dict[str, Any]] | None = None


def _undefined_operand_filter(op: str) -> RawBSONDocument:
    """Build {"$expr": {op: ["$val", undefined]}} as raw BSON; undefined has no Python value."""

    def document(elements: list[bytes]) -> bytes:
        body = b"".join(elements) + b"\x00"
        return (len(body) + 4).to_bytes(4, "little") + body

    path = b"$val\x00"
    operands = document([b"\x020\x00" + len(path).to_bytes(4, "little") + path, b"\x061\x00"])
    comparison = document([b"\x04" + op.encode() + b"\x00" + operands])
    return RawBSONDocument(document([b"\x03$expr\x00" + comparison]))


DOCS: list[dict[str, Any]] = [
    {"_id": 1, "val": 4},
    {"_id": 2, "val": 11},
    {"_id": 3, "val": None},
    {"_id": 4},
    {"_id": 5, "val": 8},
]

# Property [Operand Order]: a constant on the left of a comparison gives the mirrored
# comparison.
OPERAND_ORDER_TESTS: list[IndexedExprCase] = [
    IndexedExprCase(
        "ex_gt_literal_left",
        expr={"$gt": [8, "$val"]},
        expected=[{"_id": 1, "val": 4}, {"_id": 3, "val": None}, {"_id": 4}],
        msg="Should return the documents where 8 is greater than the field",
    ),
    IndexedExprCase(
        "ex_gte_literal_left",
        expr={"$gte": [8, "$val"]},
        expected=[{"_id": 1, "val": 4}, {"_id": 3, "val": None}, {"_id": 4}, {"_id": 5, "val": 8}],
        msg="Should return the documents where 8 is at least the field",
    ),
    IndexedExprCase(
        "ex_lt_literal_left",
        expr={"$lt": [8, "$val"]},
        expected=[{"_id": 2, "val": 11}],
        msg="Should return the documents where 8 is less than the field",
    ),
    IndexedExprCase(
        "ex_lte_literal_left",
        expr={"$lte": [8, "$val"]},
        expected=[{"_id": 2, "val": 11}, {"_id": 5, "val": 8}],
        msg="Should return the documents where 8 is at most the field",
    ),
]

# Property [Null and Missing]: null on the left compares by BSON order against null and missing
# fields.
NULL_AND_MISSING_TESTS: list[IndexedExprCase] = [
    IndexedExprCase(
        "ex_gt_null_left",
        expr={"$gt": [None, "$val"]},
        expected=[{"_id": 4}],
        msg="Should order null against null and missing fields for $gt",
    ),
    IndexedExprCase(
        "ex_gte_null_left",
        expr={"$gte": [None, "$val"]},
        expected=[{"_id": 3, "val": None}, {"_id": 4}],
        msg="Should order null against null and missing fields for $gte",
    ),
    IndexedExprCase(
        "ex_lt_null_left",
        expr={"$lt": [None, "$val"]},
        expected=[{"_id": 1, "val": 4}, {"_id": 2, "val": 11}, {"_id": 5, "val": 8}],
        msg="Should order null against null and missing fields for $lt",
    ),
    IndexedExprCase(
        "ex_lte_null_left",
        expr={"$lte": [None, "$val"]},
        expected=[
            {"_id": 1, "val": 4},
            {"_id": 2, "val": 11},
            {"_id": 3, "val": None},
            {"_id": 5, "val": 8},
        ],
        msg="Should order null against null and missing fields for $lte",
    ),
]

# Property [Logical Combination]: an $and with one indexable child returns the same documents.
LOGICAL_COMBINATION_TESTS: list[IndexedExprCase] = [
    IndexedExprCase(
        "ex_and_single_child",
        expr={"$and": [{"$lt": [8, "$val"]}]},
        expected=[{"_id": 2, "val": 11}],
        msg="Should return the documents its single child keeps",
    ),
    IndexedExprCase(
        "ex_and_one_indexable",
        expr={"$and": [{"$gte": ["$val", 6]}, {"$eq": [{"$type": "$val"}, "int"]}]},
        docs=DOCS + [{"_id": 6, "val": 9.5}],
        expected=[{"_id": 2, "val": 11}, {"_id": 5, "val": 8}],
        msg=(
            "Should return the documents both children keep, so the non-indexable child "
            "excludes the double"
        ),
    ),
]

# Property [BSON Type Distinction]: an undefined or removed operand compares like a missing value.
BSON_TYPE_DISTINCTION_TESTS: list[IndexedExprCase] = [
    IndexedExprCase(
        "ex_undefined_eq",
        undefined_op="$eq",
        expected=[{"_id": 4}],
        msg="Should compare the field with an undefined constant like a missing value for $eq",
    ),
    IndexedExprCase(
        "ex_undefined_gt",
        undefined_op="$gt",
        expected=[
            {"_id": 1, "val": 4},
            {"_id": 2, "val": 11},
            {"_id": 3, "val": None},
            {"_id": 5, "val": 8},
        ],
        msg="Should compare the field with an undefined constant like a missing value for $gt",
    ),
    IndexedExprCase(
        "ex_undefined_gte",
        undefined_op="$gte",
        expected=[
            {"_id": 1, "val": 4},
            {"_id": 2, "val": 11},
            {"_id": 3, "val": None},
            {"_id": 4},
            {"_id": 5, "val": 8},
        ],
        msg="Should compare the field with an undefined constant like a missing value for $gte",
    ),
    IndexedExprCase(
        "ex_undefined_lt",
        undefined_op="$lt",
        expected=[],
        msg="Should compare the field with an undefined constant like a missing value for $lt",
    ),
    IndexedExprCase(
        "ex_undefined_lte",
        undefined_op="$lte",
        expected=[{"_id": 4}],
        msg="Should compare the field with an undefined constant like a missing value for $lte",
    ),
    IndexedExprCase(
        "ex_remove_eq",
        expr={"$eq": ["$val", "$$REMOVE"]},
        expected=[{"_id": 4}],
        msg="Should compare the field with a removed value like a missing value for $eq",
    ),
    IndexedExprCase(
        "ex_remove_gt",
        expr={"$gt": ["$val", "$$REMOVE"]},
        expected=[
            {"_id": 1, "val": 4},
            {"_id": 2, "val": 11},
            {"_id": 3, "val": None},
            {"_id": 5, "val": 8},
        ],
        msg="Should compare the field with a removed value like a missing value for $gt",
    ),
    IndexedExprCase(
        "ex_remove_gte",
        expr={"$gte": ["$val", "$$REMOVE"]},
        expected=[
            {"_id": 1, "val": 4},
            {"_id": 2, "val": 11},
            {"_id": 3, "val": None},
            {"_id": 4},
            {"_id": 5, "val": 8},
        ],
        msg="Should compare the field with a removed value like a missing value for $gte",
    ),
    IndexedExprCase(
        "ex_remove_lt",
        expr={"$lt": ["$val", "$$REMOVE"]},
        expected=[],
        msg="Should compare the field with a removed value like a missing value for $lt",
    ),
    IndexedExprCase(
        "ex_remove_lte",
        expr={"$lte": ["$val", "$$REMOVE"]},
        expected=[{"_id": 4}],
        msg="Should compare the field with a removed value like a missing value for $lte",
    ),
]

ALL_TESTS = (
    OPERAND_ORDER_TESTS
    + NULL_AND_MISSING_TESTS
    + LOGICAL_COMBINATION_TESTS
    + BSON_TYPE_DISTINCTION_TESTS
)


@pytest.mark.find
@pytest.mark.parametrize("test_case", pytest_params(ALL_TESTS))
def test_expr_indexed_comparisons(collection, test_case: IndexedExprCase):
    """Test $expr comparisons on an indexed field."""
    collection.insert_many(test_case.docs or DOCS)
    collection.create_index("val")
    query: dict[str, Any] | RawBSONDocument
    if test_case.undefined_op:
        query = _undefined_operand_filter(test_case.undefined_op)
    else:
        query = {"$expr": test_case.expr}
    result = execute_command(
        collection,
        {"find": collection.name, "filter": query, "hint": {"val": 1}, "sort": {"_id": 1}},
    )
    assertResult(result, expected=test_case.expected, msg=test_case.msg)
