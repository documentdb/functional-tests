"""Tests for queries that several indexes can serve."""

from __future__ import annotations

from typing import Any

import pytest

from documentdb_tests.compatibility.tests.core.indexes.utils.index_access_case import (
    IndexAccessCase,
)
from documentdb_tests.framework.assertions import assertSuccess
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

_LARGER_DOCS: list[dict[str, Any]] = [
    {"_id": i, "x": i % 100, "y": i % 97, "z": i % 89} for i in range(2000)
]

_PAIRS_DOCS_2: list[dict[str, Any]] = [
    {"_id": 1, "x": 1, "y": 1, "z": 1, "w": 1},
    {"_id": 2, "x": 2, "y": 2, "z": 2, "w": 0},
    {"_id": 3, "x": 3, "y": 3, "z": 0, "w": 1},
    {"_id": 4, "x": 4, "y": 4, "z": 1, "w": 0},
    {"_id": 5, "x": 0, "y": 5, "z": 2, "w": 1},
    {"_id": 6, "x": 1, "y": 6, "z": 0, "w": 0},
    {"_id": 100, "x": 4},
]

_DOCS_T_DOCS: list[dict[str, Any]] = [
    {"_id": 1, "body": "red apple", "k": 1},
    {"_id": 2, "body": "green apple", "k": 2},
    {"_id": 3, "body": "red cherry", "k": 1},
    {"_id": 4, "body": "blue sky", "k": 1},
]

_PAIRS_DOCS: list[dict[str, Any]] = [
    {"_id": 1, "x": 1, "y": 1, "z": 1, "w": 1},
    {"_id": 2, "x": 2, "y": 2, "z": 2, "w": 0},
    {"_id": 3, "x": 3, "y": 3, "z": 0, "w": 1},
    {"_id": 4, "x": 4, "y": 4, "z": 1, "w": 0},
    {"_id": 5, "x": 0, "y": 5, "z": 2, "w": 1},
    {"_id": 6, "x": 1, "y": 6, "z": 0, "w": 0},
    {"_id": 7, "x": 2, "y": 0, "z": 1, "w": 1},
    {"_id": 8, "x": 3, "y": 1, "z": 2, "w": 0},
    {"_id": 9, "x": 4, "y": 2, "z": 0, "w": 1},
    {"_id": 10, "x": 0, "y": 3, "z": 1, "w": 0},
    {"_id": 11, "x": 1, "y": 4, "z": 2, "w": 1},
    {"_id": 12, "x": 2, "y": 5, "z": 0, "w": 0},
    {"_id": 13, "x": 3, "y": 6, "z": 1, "w": 1},
    {"_id": 14, "x": 4, "y": 0, "z": 2, "w": 0},
    {"_id": 15, "x": 0, "y": 1, "z": 0, "w": 1},
    {"_id": 16, "x": 1, "y": 2, "z": 1, "w": 0},
    {"_id": 17, "x": 2, "y": 3, "z": 2, "w": 1},
    {"_id": 18, "x": 3, "y": 4, "z": 0, "w": 0},
    {"_id": 19, "x": 4, "y": 5, "z": 1, "w": 1},
    {"_id": 20, "x": 0, "y": 6, "z": 2, "w": 0},
    {"_id": 21, "x": 1, "y": 0, "z": 0, "w": 1},
    {"_id": 22, "x": 2, "y": 1, "z": 1, "w": 0},
    {"_id": 23, "x": 3, "y": 2, "z": 2, "w": 1},
    {"_id": 24, "x": 4, "y": 3, "z": 0, "w": 0},
    {"_id": 25, "x": 0, "y": 4, "z": 1, "w": 1},
    {"_id": 26, "x": 1, "y": 5, "z": 2, "w": 0},
    {"_id": 27, "x": 2, "y": 6, "z": 0, "w": 1},
    {"_id": 28, "x": 3, "y": 0, "z": 1, "w": 0},
    {"_id": 29, "x": 4, "y": 1, "z": 2, "w": 1},
    {"_id": 30, "x": 0, "y": 2, "z": 0, "w": 0},
    {"_id": 31, "x": 1, "y": 3, "z": 1, "w": 1},
    {"_id": 32, "x": 2, "y": 4, "z": 2, "w": 0},
    {"_id": 33, "x": 3, "y": 5, "z": 0, "w": 1},
    {"_id": 34, "x": 4, "y": 6, "z": 1, "w": 0},
    {"_id": 35, "x": 0, "y": 0, "z": 2, "w": 1},
    {"_id": 36, "x": 1, "y": 1, "z": 0, "w": 0},
    {"_id": 37, "x": 2, "y": 2, "z": 1, "w": 1},
    {"_id": 38, "x": 3, "y": 3, "z": 2, "w": 0},
    {"_id": 39, "x": 4, "y": 4, "z": 0, "w": 1},
    {"_id": 40, "x": 0, "y": 5, "z": 1, "w": 0},
    {"_id": 41, "x": 1, "y": 6, "z": 2, "w": 1},
    {"_id": 42, "x": 2, "y": 0, "z": 0, "w": 0},
    {"_id": 43, "x": 3, "y": 1, "z": 1, "w": 1},
    {"_id": 44, "x": 4, "y": 2, "z": 2, "w": 0},
    {"_id": 45, "x": 0, "y": 3, "z": 0, "w": 1},
    {"_id": 46, "x": 1, "y": 4, "z": 1, "w": 0},
    {"_id": 47, "x": 2, "y": 5, "z": 2, "w": 1},
    {"_id": 48, "x": 3, "y": 6, "z": 0, "w": 0},
    {"_id": 49, "x": 4, "y": 0, "z": 1, "w": 1},
    {"_id": 50, "x": 0, "y": 1, "z": 2, "w": 0},
    {"_id": 51, "x": 1, "y": 2, "z": 0, "w": 1},
    {"_id": 52, "x": 2, "y": 3, "z": 1, "w": 0},
    {"_id": 53, "x": 3, "y": 4, "z": 2, "w": 1},
    {"_id": 54, "x": 4, "y": 5, "z": 0, "w": 0},
    {"_id": 55, "x": 0, "y": 6, "z": 1, "w": 1},
    {"_id": 56, "x": 1, "y": 0, "z": 2, "w": 0},
    {"_id": 57, "x": 2, "y": 1, "z": 0, "w": 1},
    {"_id": 58, "x": 3, "y": 2, "z": 1, "w": 0},
    {"_id": 59, "x": 4, "y": 3, "z": 2, "w": 1},
    {"_id": 60, "x": 0, "y": 4, "z": 0, "w": 0},
    {"_id": 61, "x": 1, "y": 5, "z": 1, "w": 1},
    {"_id": 62, "x": 2, "y": 6, "z": 2, "w": 0},
    {"_id": 63, "x": 3, "y": 0, "z": 0, "w": 1},
    {"_id": 64, "x": 4, "y": 1, "z": 1, "w": 0},
    {"_id": 65, "x": 0, "y": 2, "z": 2, "w": 1},
    {"_id": 66, "x": 1, "y": 3, "z": 0, "w": 0},
    {"_id": 67, "x": 2, "y": 4, "z": 1, "w": 1},
    {"_id": 68, "x": 3, "y": 5, "z": 2, "w": 0},
    {"_id": 69, "x": 4, "y": 6, "z": 0, "w": 1},
    {"_id": 70, "x": 0, "y": 0, "z": 1, "w": 0},
]

# Property [Index-choice independence: several indexes]: when several indexes can serve one
# filter ($and of indexed fields, $or arms, nested $or), the result is the collection-scan
# result.
SEVERAL_INDEXES_TESTS: list[IndexAccessCase] = [
    IndexAccessCase(
        "and_two_single_field_indexes",
        docs=_PAIRS_DOCS,
        indexes=[
            {"key": {"x": 1}, "name": "x"},
            {"key": {"y": 1}, "name": "y"},
            {"key": {"z": 1}, "name": "z"},
            {"key": {"w": 1}, "name": "w"},
        ],
        command_name="find",
        args={"filter": {"x": 1, "y": 2}, "sort": {"_id": 1}},
        expected=[
            {"_id": 16, "x": 1, "y": 2, "z": 1, "w": 0},
            {"_id": 51, "x": 1, "y": 2, "z": 0, "w": 1},
        ],
        msg=(
            "Should return the collection-scan result for equality on two fields "
            "that each have an index"
        ),
    ),
    IndexAccessCase(
        "and_three_single_field_indexes",
        docs=_PAIRS_DOCS,
        indexes=[
            {"key": {"x": 1}, "name": "x"},
            {"key": {"y": 1}, "name": "y"},
            {"key": {"z": 1}, "name": "z"},
            {"key": {"w": 1}, "name": "w"},
        ],
        command_name="find",
        args={"filter": {"x": 2, "y": {"$lt": 3}, "z": 0}, "sort": {"_id": 1}},
        expected=[
            {"_id": 42, "x": 2, "y": 0, "z": 0, "w": 0},
            {"_id": 57, "x": 2, "y": 1, "z": 0, "w": 1},
        ],
        msg=(
            "Should return the collection-scan result for three indexed predicates " "in one $and"
        ),
    ),
    IndexAccessCase(
        "and_indexes_with_same_clauses",
        docs=_PAIRS_DOCS,
        indexes=[
            {"key": {"x": 1}, "name": "x_up"},
            {"key": {"x": -1}, "name": "x_down"},
            {"key": {"x": 1, "y": 1}, "name": "x_y"},
        ],
        command_name="find",
        args={"filter": {"x": 3}, "sort": {"_id": 1}},
        expected=[
            {"_id": 3, "x": 3, "y": 3, "z": 0, "w": 1},
            {"_id": 8, "x": 3, "y": 1, "z": 2, "w": 0},
            {"_id": 13, "x": 3, "y": 6, "z": 1, "w": 1},
            {"_id": 18, "x": 3, "y": 4, "z": 0, "w": 0},
            {"_id": 23, "x": 3, "y": 2, "z": 2, "w": 1},
            {"_id": 28, "x": 3, "y": 0, "z": 1, "w": 0},
            {"_id": 33, "x": 3, "y": 5, "z": 0, "w": 1},
            {"_id": 38, "x": 3, "y": 3, "z": 2, "w": 0},
            {"_id": 43, "x": 3, "y": 1, "z": 1, "w": 1},
            {"_id": 48, "x": 3, "y": 6, "z": 0, "w": 0},
            {"_id": 53, "x": 3, "y": 4, "z": 2, "w": 1},
            {"_id": 58, "x": 3, "y": 2, "z": 1, "w": 0},
            {"_id": 63, "x": 3, "y": 0, "z": 0, "w": 1},
            {"_id": 68, "x": 3, "y": 5, "z": 2, "w": 0},
        ],
        msg=(
            "Should return the collection-scan result for three indexes that serve "
            "the same single predicate"
        ),
    ),
    IndexAccessCase(
        "or_arms_each_indexed",
        docs=_PAIRS_DOCS,
        indexes=[
            {"key": {"x": 1}, "name": "x"},
            {"key": {"y": 1}, "name": "y"},
            {"key": {"z": 1}, "name": "z"},
            {"key": {"w": 1}, "name": "w"},
        ],
        command_name="find",
        args={"filter": {"$or": [{"x": 1}, {"y": 6}]}, "sort": {"_id": 1}},
        expected=[
            {"_id": 1, "x": 1, "y": 1, "z": 1, "w": 1},
            {"_id": 6, "x": 1, "y": 6, "z": 0, "w": 0},
            {"_id": 11, "x": 1, "y": 4, "z": 2, "w": 1},
            {"_id": 13, "x": 3, "y": 6, "z": 1, "w": 1},
            {"_id": 16, "x": 1, "y": 2, "z": 1, "w": 0},
            {"_id": 20, "x": 0, "y": 6, "z": 2, "w": 0},
            {"_id": 21, "x": 1, "y": 0, "z": 0, "w": 1},
            {"_id": 26, "x": 1, "y": 5, "z": 2, "w": 0},
            {"_id": 27, "x": 2, "y": 6, "z": 0, "w": 1},
            {"_id": 31, "x": 1, "y": 3, "z": 1, "w": 1},
            {"_id": 34, "x": 4, "y": 6, "z": 1, "w": 0},
            {"_id": 36, "x": 1, "y": 1, "z": 0, "w": 0},
            {"_id": 41, "x": 1, "y": 6, "z": 2, "w": 1},
            {"_id": 46, "x": 1, "y": 4, "z": 1, "w": 0},
            {"_id": 48, "x": 3, "y": 6, "z": 0, "w": 0},
            {"_id": 51, "x": 1, "y": 2, "z": 0, "w": 1},
            {"_id": 55, "x": 0, "y": 6, "z": 1, "w": 1},
            {"_id": 56, "x": 1, "y": 0, "z": 2, "w": 0},
            {"_id": 61, "x": 1, "y": 5, "z": 1, "w": 1},
            {"_id": 62, "x": 2, "y": 6, "z": 2, "w": 0},
            {"_id": 66, "x": 1, "y": 3, "z": 0, "w": 0},
            {"_id": 69, "x": 4, "y": 6, "z": 0, "w": 1},
        ],
        msg=("Should return the collection-scan result for each $or arm has its own " "index"),
    ),
    IndexAccessCase(
        "or_arm_without_index",
        docs=_PAIRS_DOCS,
        indexes=[{"key": {"x": 1}, "name": "x"}],
        command_name="find",
        args={"filter": {"$or": [{"x": 1}, {"y": 6}]}, "sort": {"_id": 1}},
        expected=[
            {"_id": 1, "x": 1, "y": 1, "z": 1, "w": 1},
            {"_id": 6, "x": 1, "y": 6, "z": 0, "w": 0},
            {"_id": 11, "x": 1, "y": 4, "z": 2, "w": 1},
            {"_id": 13, "x": 3, "y": 6, "z": 1, "w": 1},
            {"_id": 16, "x": 1, "y": 2, "z": 1, "w": 0},
            {"_id": 20, "x": 0, "y": 6, "z": 2, "w": 0},
            {"_id": 21, "x": 1, "y": 0, "z": 0, "w": 1},
            {"_id": 26, "x": 1, "y": 5, "z": 2, "w": 0},
            {"_id": 27, "x": 2, "y": 6, "z": 0, "w": 1},
            {"_id": 31, "x": 1, "y": 3, "z": 1, "w": 1},
            {"_id": 34, "x": 4, "y": 6, "z": 1, "w": 0},
            {"_id": 36, "x": 1, "y": 1, "z": 0, "w": 0},
            {"_id": 41, "x": 1, "y": 6, "z": 2, "w": 1},
            {"_id": 46, "x": 1, "y": 4, "z": 1, "w": 0},
            {"_id": 48, "x": 3, "y": 6, "z": 0, "w": 0},
            {"_id": 51, "x": 1, "y": 2, "z": 0, "w": 1},
            {"_id": 55, "x": 0, "y": 6, "z": 1, "w": 1},
            {"_id": 56, "x": 1, "y": 0, "z": 2, "w": 0},
            {"_id": 61, "x": 1, "y": 5, "z": 1, "w": 1},
            {"_id": 62, "x": 2, "y": 6, "z": 2, "w": 0},
            {"_id": 66, "x": 1, "y": 3, "z": 0, "w": 0},
            {"_id": 69, "x": 4, "y": 6, "z": 0, "w": 1},
        ],
        msg=(
            "Should return the collection-scan result for one $or arm on a field "
            "without an index"
        ),
    ),
    IndexAccessCase(
        "or_arm_always_true",
        docs=_PAIRS_DOCS,
        indexes=[
            {"key": {"x": 1}, "name": "x"},
            {"key": {"y": 1}, "name": "y"},
            {"key": {"z": 1}, "name": "z"},
            {"key": {"w": 1}, "name": "w"},
        ],
        command_name="find",
        args={"filter": {"$or": [{"x": 1}, {}]}, "sort": {"_id": 1}, "limit": 5},
        expected=[
            {"_id": 1, "x": 1, "y": 1, "z": 1, "w": 1},
            {"_id": 2, "x": 2, "y": 2, "z": 2, "w": 0},
            {"_id": 3, "x": 3, "y": 3, "z": 0, "w": 1},
            {"_id": 4, "x": 4, "y": 4, "z": 1, "w": 0},
            {"_id": 5, "x": 0, "y": 5, "z": 2, "w": 1},
        ],
        msg="Should match every document when one $or arm is empty",
    ),
    IndexAccessCase(
        "or_arm_is_indexed_and",
        docs=_PAIRS_DOCS,
        indexes=[
            {"key": {"x": 1}, "name": "x"},
            {"key": {"y": 1}, "name": "y"},
            {"key": {"z": 1}, "name": "z"},
            {"key": {"w": 1}, "name": "w"},
        ],
        command_name="find",
        args={"filter": {"$or": [{"x": 4, "y": 3}, {"z": 2, "w": 0}]}, "sort": {"_id": 1}},
        expected=[
            {"_id": 2, "x": 2, "y": 2, "z": 2, "w": 0},
            {"_id": 8, "x": 3, "y": 1, "z": 2, "w": 0},
            {"_id": 14, "x": 4, "y": 0, "z": 2, "w": 0},
            {"_id": 20, "x": 0, "y": 6, "z": 2, "w": 0},
            {"_id": 24, "x": 4, "y": 3, "z": 0, "w": 0},
            {"_id": 26, "x": 1, "y": 5, "z": 2, "w": 0},
            {"_id": 32, "x": 2, "y": 4, "z": 2, "w": 0},
            {"_id": 38, "x": 3, "y": 3, "z": 2, "w": 0},
            {"_id": 44, "x": 4, "y": 2, "z": 2, "w": 0},
            {"_id": 50, "x": 0, "y": 1, "z": 2, "w": 0},
            {"_id": 56, "x": 1, "y": 0, "z": 2, "w": 0},
            {"_id": 59, "x": 4, "y": 3, "z": 2, "w": 1},
            {"_id": 62, "x": 2, "y": 6, "z": 2, "w": 0},
            {"_id": 68, "x": 3, "y": 5, "z": 2, "w": 0},
        ],
        msg=(
            "Should return the collection-scan result for each $or arm is an $and "
            "of two indexed predicates"
        ),
    ),
    IndexAccessCase(
        "and_with_nested_indexed_or",
        docs=_PAIRS_DOCS,
        indexes=[
            {"key": {"x": 1}, "name": "x"},
            {"key": {"y": 1}, "name": "y"},
            {"key": {"z": 1}, "name": "z"},
            {"key": {"w": 1}, "name": "w"},
        ],
        command_name="find",
        args={"filter": {"w": 1, "$or": [{"x": 0}, {"y": 0}]}, "sort": {"_id": 1}},
        expected=[
            {"_id": 5, "x": 0, "y": 5, "z": 2, "w": 1},
            {"_id": 7, "x": 2, "y": 0, "z": 1, "w": 1},
            {"_id": 15, "x": 0, "y": 1, "z": 0, "w": 1},
            {"_id": 21, "x": 1, "y": 0, "z": 0, "w": 1},
            {"_id": 25, "x": 0, "y": 4, "z": 1, "w": 1},
            {"_id": 35, "x": 0, "y": 0, "z": 2, "w": 1},
            {"_id": 45, "x": 0, "y": 3, "z": 0, "w": 1},
            {"_id": 49, "x": 4, "y": 0, "z": 1, "w": 1},
            {"_id": 55, "x": 0, "y": 6, "z": 1, "w": 1},
            {"_id": 63, "x": 3, "y": 0, "z": 0, "w": 1},
            {"_id": 65, "x": 0, "y": 2, "z": 2, "w": 1},
        ],
        msg=(
            "Should return the collection-scan result for indexed predicate and an "
            "$or of indexed arms"
        ),
    ),
    IndexAccessCase(
        "text_with_indexed_predicate",
        docs=_DOCS_T_DOCS,
        indexes=[{"key": {"body": "text"}, "name": "body_text"}, {"key": {"k": 1}, "name": "k"}],
        command_name="find",
        args={
            "filter": {"$text": {"$search": "red"}, "k": 1},
            "sort": {"_id": 1},
            "projection": {"_id": 1},
        },
        expected=[{"_id": 1}, {"_id": 3}],
        msg=(
            "Should return the collection-scan result for $text together with an "
            "indexed equality"
        ),
    ),
    IndexAccessCase(
        "range_sorted_by_other_indexed_field",
        docs=_PAIRS_DOCS,
        indexes=[
            {"key": {"x": 1}, "name": "x"},
            {"key": {"y": 1}, "name": "y"},
            {"key": {"z": 1}, "name": "z"},
            {"key": {"w": 1}, "name": "w"},
        ],
        command_name="find",
        args={"filter": {"x": {"$lt": 2}}, "sort": {"y": 1, "_id": 1}, "limit": 6},
        expected=[
            {"_id": 21, "x": 1, "y": 0, "z": 0, "w": 1},
            {"_id": 35, "x": 0, "y": 0, "z": 2, "w": 1},
            {"_id": 56, "x": 1, "y": 0, "z": 2, "w": 0},
            {"_id": 70, "x": 0, "y": 0, "z": 1, "w": 0},
            {"_id": 1, "x": 1, "y": 1, "z": 1, "w": 1},
            {"_id": 15, "x": 0, "y": 1, "z": 0, "w": 1},
        ],
        msg=(
            "Should return the collection-scan result for range on one indexed "
            "field, sorted by another indexed field"
        ),
    ),
    IndexAccessCase(
        "or_of_ranges_each_indexed",
        docs=_PAIRS_DOCS,
        indexes=[
            {"key": {"x": 1}, "name": "x"},
            {"key": {"y": 1}, "name": "y"},
            {"key": {"z": 1}, "name": "z"},
            {"key": {"w": 1}, "name": "w"},
        ],
        command_name="find",
        args={
            "filter": {"$or": [{"x": {"$gt": 3}}, {"y": {"$lt": 1}}]},
            "sort": {"z": 1, "_id": 1},
        },
        expected=[
            {"_id": 9, "x": 4, "y": 2, "z": 0, "w": 1},
            {"_id": 21, "x": 1, "y": 0, "z": 0, "w": 1},
            {"_id": 24, "x": 4, "y": 3, "z": 0, "w": 0},
            {"_id": 39, "x": 4, "y": 4, "z": 0, "w": 1},
            {"_id": 42, "x": 2, "y": 0, "z": 0, "w": 0},
            {"_id": 54, "x": 4, "y": 5, "z": 0, "w": 0},
            {"_id": 63, "x": 3, "y": 0, "z": 0, "w": 1},
            {"_id": 69, "x": 4, "y": 6, "z": 0, "w": 1},
            {"_id": 4, "x": 4, "y": 4, "z": 1, "w": 0},
            {"_id": 7, "x": 2, "y": 0, "z": 1, "w": 1},
            {"_id": 19, "x": 4, "y": 5, "z": 1, "w": 1},
            {"_id": 28, "x": 3, "y": 0, "z": 1, "w": 0},
            {"_id": 34, "x": 4, "y": 6, "z": 1, "w": 0},
            {"_id": 49, "x": 4, "y": 0, "z": 1, "w": 1},
            {"_id": 64, "x": 4, "y": 1, "z": 1, "w": 0},
            {"_id": 70, "x": 0, "y": 0, "z": 1, "w": 0},
            {"_id": 14, "x": 4, "y": 0, "z": 2, "w": 0},
            {"_id": 29, "x": 4, "y": 1, "z": 2, "w": 1},
            {"_id": 35, "x": 0, "y": 0, "z": 2, "w": 1},
            {"_id": 44, "x": 4, "y": 2, "z": 2, "w": 0},
            {"_id": 56, "x": 1, "y": 0, "z": 2, "w": 0},
            {"_id": 59, "x": 4, "y": 3, "z": 2, "w": 1},
        ],
        msg=(
            "Should return the collection-scan result for $or of ranges on two "
            "indexed fields, sorted by a third"
        ),
    ),
    IndexAccessCase(
        "projection_sorted_with_missing_values",
        docs=_PAIRS_DOCS_2,
        indexes=[{"key": {"x": 1}, "name": "x"}, {"key": {"w": 1}, "name": "w"}],
        command_name="find",
        args={
            "filter": {"x": {"$gte": 3}},
            "sort": {"w": 1, "_id": 1},
            "projection": {"w": 1, "_id": 0},
        },
        expected=[{}, {"w": 0}, {"w": 1}],
        msg="Should sort a document without the projected key first",
    ),
    IndexAccessCase(
        "and_two_ranges_each_indexed",
        docs=_PAIRS_DOCS,
        indexes=[
            {"key": {"x": 1}, "name": "x"},
            {"key": {"y": 1}, "name": "y"},
            {"key": {"z": 1}, "name": "z"},
            {"key": {"w": 1}, "name": "w"},
        ],
        command_name="find",
        args={"filter": {"x": {"$gt": 2}, "y": {"$gt": 4}}, "sort": {"_id": 1}},
        expected=[
            {"_id": 13, "x": 3, "y": 6, "z": 1, "w": 1},
            {"_id": 19, "x": 4, "y": 5, "z": 1, "w": 1},
            {"_id": 33, "x": 3, "y": 5, "z": 0, "w": 1},
            {"_id": 34, "x": 4, "y": 6, "z": 1, "w": 0},
            {"_id": 48, "x": 3, "y": 6, "z": 0, "w": 0},
            {"_id": 54, "x": 4, "y": 5, "z": 0, "w": 0},
            {"_id": 68, "x": 3, "y": 5, "z": 2, "w": 0},
            {"_id": 69, "x": 4, "y": 6, "z": 0, "w": 1},
        ],
        msg=(
            "Should return the collection-scan result for $and of two ranges, each "
            "on its own index"
        ),
    ),
    IndexAccessCase(
        "or_with_single_arm",
        docs=_PAIRS_DOCS,
        indexes=[
            {"key": {"x": 1}, "name": "x"},
            {"key": {"y": 1}, "name": "y"},
            {"key": {"z": 1}, "name": "z"},
            {"key": {"w": 1}, "name": "w"},
        ],
        command_name="find",
        args={"filter": {"$or": [{"y": {"$gte": 5}}]}, "sort": {"_id": 1}},
        expected=[
            {"_id": 5, "x": 0, "y": 5, "z": 2, "w": 1},
            {"_id": 6, "x": 1, "y": 6, "z": 0, "w": 0},
            {"_id": 12, "x": 2, "y": 5, "z": 0, "w": 0},
            {"_id": 13, "x": 3, "y": 6, "z": 1, "w": 1},
            {"_id": 19, "x": 4, "y": 5, "z": 1, "w": 1},
            {"_id": 20, "x": 0, "y": 6, "z": 2, "w": 0},
            {"_id": 26, "x": 1, "y": 5, "z": 2, "w": 0},
            {"_id": 27, "x": 2, "y": 6, "z": 0, "w": 1},
            {"_id": 33, "x": 3, "y": 5, "z": 0, "w": 1},
            {"_id": 34, "x": 4, "y": 6, "z": 1, "w": 0},
            {"_id": 40, "x": 0, "y": 5, "z": 1, "w": 0},
            {"_id": 41, "x": 1, "y": 6, "z": 2, "w": 1},
            {"_id": 47, "x": 2, "y": 5, "z": 2, "w": 1},
            {"_id": 48, "x": 3, "y": 6, "z": 0, "w": 0},
            {"_id": 54, "x": 4, "y": 5, "z": 0, "w": 0},
            {"_id": 55, "x": 0, "y": 6, "z": 1, "w": 1},
            {"_id": 61, "x": 1, "y": 5, "z": 1, "w": 1},
            {"_id": 62, "x": 2, "y": 6, "z": 2, "w": 0},
            {"_id": 68, "x": 3, "y": 5, "z": 2, "w": 0},
            {"_id": 69, "x": 4, "y": 6, "z": 0, "w": 1},
        ],
        msg=(
            "Should return the collection-scan result for $or with one arm (and the"
            " same arm wrapped in $and) equals the arm alone"
        ),
    ),
    IndexAccessCase(
        "or_arm_and_with_nested_or",
        docs=_PAIRS_DOCS,
        indexes=[
            {"key": {"x": 1}, "name": "x"},
            {"key": {"y": 1}, "name": "y"},
            {"key": {"z": 1}, "name": "z"},
            {"key": {"w": 1}, "name": "w"},
        ],
        command_name="find",
        args={
            "filter": {
                "$or": [
                    {"x": {"$gt": 3}},
                    {"$and": [{"y": {"$lt": 2}}, {"$or": [{"z": 0}, {"w": 1}]}]},
                ]
            },
            "sort": {"_id": 1},
        },
        expected=[
            {"_id": 1, "x": 1, "y": 1, "z": 1, "w": 1},
            {"_id": 4, "x": 4, "y": 4, "z": 1, "w": 0},
            {"_id": 7, "x": 2, "y": 0, "z": 1, "w": 1},
            {"_id": 9, "x": 4, "y": 2, "z": 0, "w": 1},
            {"_id": 14, "x": 4, "y": 0, "z": 2, "w": 0},
            {"_id": 15, "x": 0, "y": 1, "z": 0, "w": 1},
            {"_id": 19, "x": 4, "y": 5, "z": 1, "w": 1},
            {"_id": 21, "x": 1, "y": 0, "z": 0, "w": 1},
            {"_id": 24, "x": 4, "y": 3, "z": 0, "w": 0},
            {"_id": 29, "x": 4, "y": 1, "z": 2, "w": 1},
            {"_id": 34, "x": 4, "y": 6, "z": 1, "w": 0},
            {"_id": 35, "x": 0, "y": 0, "z": 2, "w": 1},
            {"_id": 36, "x": 1, "y": 1, "z": 0, "w": 0},
            {"_id": 39, "x": 4, "y": 4, "z": 0, "w": 1},
            {"_id": 42, "x": 2, "y": 0, "z": 0, "w": 0},
            {"_id": 43, "x": 3, "y": 1, "z": 1, "w": 1},
            {"_id": 44, "x": 4, "y": 2, "z": 2, "w": 0},
            {"_id": 49, "x": 4, "y": 0, "z": 1, "w": 1},
            {"_id": 54, "x": 4, "y": 5, "z": 0, "w": 0},
            {"_id": 57, "x": 2, "y": 1, "z": 0, "w": 1},
            {"_id": 59, "x": 4, "y": 3, "z": 2, "w": 1},
            {"_id": 63, "x": 3, "y": 0, "z": 0, "w": 1},
            {"_id": 64, "x": 4, "y": 1, "z": 1, "w": 0},
            {"_id": 69, "x": 4, "y": 6, "z": 0, "w": 1},
        ],
        msg=(
            "Should return the collection-scan result for an $or arm that is an "
            "$and holding another $or"
        ),
    ),
    IndexAccessCase(
        "or_arms_each_an_indexed_and_on_larger_data",
        docs=_LARGER_DOCS,
        indexes=[
            {"key": {"x": 1}, "name": "x"},
            {"key": {"y": 1}, "name": "y"},
            {"key": {"z": 1}, "name": "z"},
        ],
        command_name="find",
        args={"filter": {"$or": [{"x": 5, "y": 7}, {"z": 3, "x": 9}]}, "sort": {"_id": 1}},
        expected=[],
        msg=(
            "Should return the collection-scan result for $or arms that are each an"
            " $and of two indexed equalities"
        ),
    ),
    IndexAccessCase(
        "or_arms_with_wide_and_narrow_index_on_one_key",
        docs=_LARGER_DOCS,
        indexes=[
            {"key": {"x": 1, "y": 1, "z": 1}, "name": "x_y_z"},
            {"key": {"x": 1}, "name": "x"},
            {"key": {"z": 1}, "name": "z"},
        ],
        command_name="find",
        args={"filter": {"$or": [{"x": 5}, {"z": 3}]}, "sort": {"_id": 1}},
        expected=[
            {"_id": 3, "x": 3, "y": 3, "z": 3},
            {"_id": 5, "x": 5, "y": 5, "z": 5},
            {"_id": 92, "x": 92, "y": 92, "z": 3},
            {"_id": 105, "x": 5, "y": 8, "z": 16},
            {"_id": 181, "x": 81, "y": 84, "z": 3},
            {"_id": 205, "x": 5, "y": 11, "z": 27},
            {"_id": 270, "x": 70, "y": 76, "z": 3},
            {"_id": 305, "x": 5, "y": 14, "z": 38},
            {"_id": 359, "x": 59, "y": 68, "z": 3},
            {"_id": 405, "x": 5, "y": 17, "z": 49},
            {"_id": 448, "x": 48, "y": 60, "z": 3},
            {"_id": 505, "x": 5, "y": 20, "z": 60},
            {"_id": 537, "x": 37, "y": 52, "z": 3},
            {"_id": 605, "x": 5, "y": 23, "z": 71},
            {"_id": 626, "x": 26, "y": 44, "z": 3},
            {"_id": 705, "x": 5, "y": 26, "z": 82},
            {"_id": 715, "x": 15, "y": 36, "z": 3},
            {"_id": 804, "x": 4, "y": 28, "z": 3},
            {"_id": 805, "x": 5, "y": 29, "z": 4},
            {"_id": 893, "x": 93, "y": 20, "z": 3},
            {"_id": 905, "x": 5, "y": 32, "z": 15},
            {"_id": 982, "x": 82, "y": 12, "z": 3},
            {"_id": 1005, "x": 5, "y": 35, "z": 26},
            {"_id": 1071, "x": 71, "y": 4, "z": 3},
            {"_id": 1105, "x": 5, "y": 38, "z": 37},
            {"_id": 1160, "x": 60, "y": 93, "z": 3},
            {"_id": 1205, "x": 5, "y": 41, "z": 48},
            {"_id": 1249, "x": 49, "y": 85, "z": 3},
            {"_id": 1305, "x": 5, "y": 44, "z": 59},
            {"_id": 1338, "x": 38, "y": 77, "z": 3},
            {"_id": 1405, "x": 5, "y": 47, "z": 70},
            {"_id": 1427, "x": 27, "y": 69, "z": 3},
            {"_id": 1505, "x": 5, "y": 50, "z": 81},
            {"_id": 1516, "x": 16, "y": 61, "z": 3},
            {"_id": 1605, "x": 5, "y": 53, "z": 3},
            {"_id": 1694, "x": 94, "y": 45, "z": 3},
            {"_id": 1705, "x": 5, "y": 56, "z": 14},
            {"_id": 1783, "x": 83, "y": 37, "z": 3},
            {"_id": 1805, "x": 5, "y": 59, "z": 25},
            {"_id": 1872, "x": 72, "y": 29, "z": 3},
            {"_id": 1905, "x": 5, "y": 62, "z": 36},
            {"_id": 1961, "x": 61, "y": 21, "z": 3},
        ],
        msg=(
            "Should return the collection-scan result for $or arms where a wide and"
            " a narrow index both serve one arm"
        ),
    ),
]

INDEXES_SELECTION_ALL_TESTS = SEVERAL_INDEXES_TESTS


@pytest.mark.parametrize("test", pytest_params(INDEXES_SELECTION_ALL_TESTS))
def test_indexes_selection(collection, test):
    """Test queries that several indexes can serve."""
    collection.insert_many(test.docs)
    if test.indexes:
        execute_command(collection, {"createIndexes": collection.name, "indexes": test.indexes})
    result = execute_command(collection, {test.command_name: collection.name, **test.args})
    assertSuccess(result, test.expected, msg=test.msg)
