"""Tests for $sampleRate core behavior."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import pytest
from bson import Decimal128, Int64

from documentdb_tests.framework.assertions import assertResult, assertSuccessPartial
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_case import BaseTestCase
from documentdb_tests.framework.test_constants import (
    DECIMAL128_NEGATIVE_ZERO,
    DECIMAL128_ZERO,
    DOUBLE_NEGATIVE_ZERO,
)

DOCS = [{"_id": 1, "k": 3}, {"_id": 2, "k": 8}]

# Stands for the collection name; the test puts the real name in its place.
_NAME = "<collection>"


@dataclass(frozen=True)
class RateCase(BaseTestCase):
    """A command built from the collection name, with partial expected output."""

    command: dict[str, Any] = field(default_factory=dict)


def _aggregate(match: dict[str, Any]) -> dict[str, Any]:
    return {"aggregate": _NAME, "pipeline": [{"$match": match}], "cursor": {}}


def _find(filter_: dict[str, Any]) -> dict[str, Any]:
    return {"find": _NAME, "filter": filter_}


def _bind(command: dict[str, Any], name: str) -> dict[str, Any]:
    """Return the command with the collection name in place of the placeholder."""
    return {k: (name if v == _NAME else v) for k, v in command.items()}


# Property [Zero Rate]: a rate of zero in any numeric type, including negative
# zero, selects no documents.
SAMPLE_RATE_ZERO_TESTS: list[RateCase] = [
    RateCase(
        "boundary_int_zero",
        command=_aggregate({"$sampleRate": 0}),
        expected=[],
        msg="$sampleRate of int 0 should select no documents",
    ),
    RateCase(
        "boundary_long_zero",
        command=_aggregate({"$sampleRate": Int64(0)}),
        expected=[],
        msg="$sampleRate of long 0 should select no documents",
    ),
    RateCase(
        "boundary_decimal128_zero",
        command=_aggregate({"$sampleRate": DECIMAL128_ZERO}),
        expected=[],
        msg="$sampleRate of Decimal128 0 should select no documents",
    ),
    RateCase(
        "boundary_double_negative_zero",
        command=_aggregate({"$sampleRate": DOUBLE_NEGATIVE_ZERO}),
        expected=[],
        msg="$sampleRate of double negative zero should select no documents",
    ),
    RateCase(
        "boundary_decimal128_negative_zero",
        command=_aggregate({"$sampleRate": DECIMAL128_NEGATIVE_ZERO}),
        expected=[],
        msg="$sampleRate of Decimal128 negative zero should select no documents",
    ),
]

# Property [With Field Predicate]: $sampleRate combines with a field condition
# in the same filter, in aggregate and in find.
SAMPLE_RATE_PREDICATE_TESTS: list[RateCase] = [
    RateCase(
        "rate_one_with_field_predicate",
        command=_aggregate({"$sampleRate": 1, "k": {"$lt": 4}}),
        expected=[{"_id": 1, "k": 3}],
        msg="$sampleRate of 1 should keep every document the field condition matches",
    ),
    RateCase(
        "rate_zero_with_field_predicate",
        command=_aggregate({"$sampleRate": 0, "k": {"$lt": 4}}),
        expected=[],
        msg="$sampleRate of 0 should select nothing even when the field condition matches",
    ),
    RateCase(
        "find_rate_one_with_field_predicate",
        command=_find({"$sampleRate": 1, "k": {"$lt": 4}}),
        expected=[{"_id": 1, "k": 3}],
        msg="find should keep every document the field condition matches at rate 1",
    ),
    RateCase(
        "find_int_one_returns_all",
        command=_find({"$sampleRate": 1}),
        expected=DOCS,
        msg="find with $sampleRate of 1 should return every document",
    ),
]

# Property [Write Command Filter]: the write commands read $sampleRate in their
# filter the same way.
SAMPLE_RATE_WRITE_TESTS: list[RateCase] = [
    RateCase(
        "update_rate_one_modifies_every_match",
        command={
            "update": _NAME,
            "updates": [{"q": {"$sampleRate": 1}, "u": {"$set": {"t": 1}}, "multi": True}],
        },
        expected={"n": 2, "nModified": 2, "ok": 1.0},
        msg="update at rate 1 should modify every matching document",
    ),
    RateCase(
        "update_rate_one_with_field_predicate",
        command={
            "update": _NAME,
            "updates": [
                {
                    "q": {"$sampleRate": Int64(1), "k": {"$gte": 8}},
                    "u": {"$set": {"t": 1}},
                    "multi": True,
                }
            ],
        },
        expected={"n": 1, "nModified": 1, "ok": 1.0},
        msg="update at rate 1 should modify only the documents the field condition matches",
    ),
    RateCase(
        "delete_rate_one_deletes_every_match",
        command={
            "delete": _NAME,
            "deletes": [{"q": {"$sampleRate": Decimal128("1")}, "limit": 0}],
        },
        expected={"n": 2, "ok": 1.0},
        msg="delete at rate 1 should delete every matching document",
    ),
    RateCase(
        "delete_rate_zero_deletes_none",
        command={
            "delete": _NAME,
            "deletes": [{"q": {"$sampleRate": Int64(0)}, "limit": 0}],
        },
        expected={"n": 0, "ok": 1.0},
        msg="delete at rate 0 should delete no document",
    ),
    RateCase(
        "findAndModify_rate_one_with_equality",
        command={
            "findAndModify": _NAME,
            "query": {"$sampleRate": 1, "k": 8},
            "update": {"$set": {"t": 1}},
        },
        expected={"value": {"_id": 2, "k": 8}},
        msg="findAndModify at rate 1 should return the document the equality matches",
    ),
]

SAMPLE_RATE_CORE_TESTS = SAMPLE_RATE_ZERO_TESTS + SAMPLE_RATE_PREDICATE_TESTS


@pytest.mark.aggregate
@pytest.mark.parametrize("test_case", pytest_params(SAMPLE_RATE_CORE_TESTS))
def test_sampleRate_core(collection, test_case: RateCase):
    """Test $sampleRate selection in aggregate and find."""
    collection.insert_many(DOCS)
    result = execute_command(collection, _bind(test_case.command, collection.name))
    assertResult(result, expected=test_case.expected, msg=test_case.msg, ignore_doc_order=True)


@pytest.mark.parametrize("test_case", pytest_params(SAMPLE_RATE_WRITE_TESTS))
def test_sampleRate_write_commands(collection, test_case: RateCase):
    """Test $sampleRate in the filter of update, delete and findAndModify."""
    collection.insert_many(DOCS)
    result = execute_command(collection, _bind(test_case.command, collection.name))
    assertSuccessPartial(result, test_case.expected, msg=test_case.msg)


# Property [Fraction]: a rate between 0 and 1 keeps about that share of the
# documents.
_FRACTION_DOC_COUNT = 10000
_FRACTION_MEAN = 5000
_FRACTION_TOLERANCE = 500  # ten standard deviations of a binomial(10000, 0.5)


@pytest.mark.aggregate
def test_sampleRate_rate_half_returns_about_half(collection):
    """Test that a rate of 0.5 keeps about half of the documents."""
    collection.insert_many([{"_id": i} for i in range(_FRACTION_DOC_COUNT)])
    result = execute_command(
        collection,
        {
            "aggregate": collection.name,
            "pipeline": [
                {"$match": {"$sampleRate": 0.5}},
                {"$count": "n"},
                {
                    "$project": {
                        "_id": 0,
                        "ok": {
                            "$and": [
                                {"$gte": ["$n", _FRACTION_MEAN - _FRACTION_TOLERANCE]},
                                {"$lte": ["$n", _FRACTION_MEAN + _FRACTION_TOLERANCE]},
                            ]
                        },
                    }
                },
            ],
            "cursor": {},
        },
    )
    assertResult(
        result,
        expected=[{"ok": True}],
        msg="$sampleRate of 0.5 should keep about half of the documents",
    )
