"""Tests for find min and max bounds on compound indexes: every key-direction combination,
a later key deciding the range, special bound values and document shapes."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

import pytest
from bson import Decimal128, Int64, MaxKey, MinKey
from pymongo import IndexModel

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_constants import (
    FLOAT_INFINITY,
    FLOAT_NEGATIVE_INFINITY,
    INT32_MAX,
    INT32_MIN,
)

D2: list[dict[str, Any]] = [
    {"_id": 10 * x + y, "x": x, "y": y} for x in range(1, 4) for y in range(1, 4)
]
D3: list[dict[str, Any]] = [
    {"_id": 100 * x + 10 * y + z, "x": x, "y": y, "z": z}
    for x in range(1, 3)
    for y in range(1, 3)
    for z in range(1, 3)
]
D4: list[dict[str, Any]] = [
    {"_id": 1000 * w + 100 * x + 10 * y + z, "w": w, "x": x, "y": y, "z": z}
    for w in range(1, 3)
    for x in range(1, 3)
    for y in range(1, 3)
    for z in range(1, 3)
]
D5: list[dict[str, Any]] = [
    {"_id": 10000 * v + 1000 * w + 100 * x + 10 * y + z, "v": v, "w": w, "x": x, "y": y, "z": z}
    for v in range(1, 3)
    for w in range(1, 3)
    for x in range(1, 3)
    for y in range(1, 3)
    for z in range(1, 3)
]
INF_DOCS: list[dict[str, Any]] = [
    {"_id": i * 10 + y, "x": x, "y": y}
    for i, x in enumerate([FLOAT_NEGATIVE_INFINITY, -1.5, 0.0, 2.5, FLOAT_INFINITY])
    for y in (1, 2)
]
XTYPE_DOCS: list[dict[str, Any]] = [
    {"_id": i * 10 + j, "x": x, "y": y}
    for i, x in enumerate([1, 2], start=1)
    for j, y in enumerate([1, 2, "m", "n"], start=1)
]
DATE_A = datetime(2020, 1, 1, tzinfo=timezone.utc)
DATE_B = datetime(2021, 1, 1, tzinfo=timezone.utc)
EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)
MIXED3_DOCS: list[dict[str, Any]] = [
    {"_id": 100 * x + 10 * i + j, "x": x, "y": y, "z": z}
    for x in (1, 2)
    for i, y in enumerate(["a", "b"], start=1)
    for j, z in enumerate([DATE_A, DATE_B], start=1)
]
LIMITS3_DOCS: list[dict[str, Any]] = [
    {"_id": 100 * i + 10 * j + k, "x": x, "y": y, "z": z}
    for i, x in enumerate([INT32_MIN, INT32_MAX], start=1)
    for j, y in enumerate(["", "m"], start=1)
    for k, z in enumerate([EPOCH, DATE_B], start=1)
]
NULL3_DOCS: list[dict[str, Any]] = [
    {"_id": 1, "x": 1, "y": None, "z": 1},
    {"_id": 2, "x": 1, "z": 1},
    {"_id": 3, "x": 1, "y": 1},
    {"_id": 4, "x": 1, "y": 1, "z": 1},
    {"_id": 5, "x": 2, "y": 1, "z": 1},
    {"_id": 6, "x": 1, "y": 1, "z": None},
]
NULL2_DOCS: list[dict[str, Any]] = [
    {"_id": 1, "x": 1},
    {"_id": 2, "x": 1, "y": None},
    {"_id": 3, "x": 1, "y": 1},
    {"_id": 4, "y": 1},
    {"_id": 5, "x": 2, "y": 0},
]
MK_MID_DOCS: list[dict[str, Any]] = [
    {"_id": 1, "x": 1, "y": [1, 3], "z": 1},
    {"_id": 2, "x": 1, "y": 2, "z": 2},
    {"_id": 3, "x": 2, "y": [0, 4], "z": 1},
]
MK_FIRST_DOCS: list[dict[str, Any]] = [
    {"_id": 1, "x": [1, 3], "y": 1, "z": 1},
    {"_id": 2, "x": 2, "y": 1, "z": 1},
    {"_id": 3, "x": [0, 4], "y": 2, "z": 2},
]
MK2_DOCS: list[dict[str, Any]] = [
    {"_id": 1, "x": 1, "y": [1, 5]},
    {"_id": 2, "x": 1, "y": 3},
    {"_id": 3, "x": 2, "y": [0, 2]},
]
NESTED2_DOCS: list[dict[str, Any]] = [
    {"_id": 10 * i + j, "a": {"b": i}, "c": {"d": j}} for i in range(1, 4) for j in range(1, 4)
]
NESTED3_DOCS: list[dict[str, Any]] = [
    {"_id": 100 * x + 10 * j + k, "x": x, "a": {"b": j}, "c": {"d": k}}
    for x in range(1, 3)
    for j in range(1, 3)
    for k in range(1, 3)
]
ID_DOCS: list[dict[str, Any]] = [{"_id": i, "x": i % 3} for i in range(1, 7)]

# Property [Key Direction Bounds]: each key's direction sets the order the bounds are read in.
KEY_DIRECTION_BOUNDS_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        "asc2_min",
        docs=D2,
        indexes=[IndexModel([("x", 1), ("y", 1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"x": 1, "y": 1},
            "min": {"x": 2, "y": 2},
        },
        expected=[
            {"_id": 22, "x": 2, "y": 2},
            {"_id": 23, "x": 2, "y": 3},
            {"_id": 31, "x": 3, "y": 1},
            {"_id": 32, "x": 3, "y": 2},
            {"_id": 33, "x": 3, "y": 3},
        ],
        msg=(
            "Min on an ascending two-key index should return the documents from the bound "
            "onward in index order."
        ),
    ),
    CommandTestCase(
        "asc2_max",
        docs=D2,
        indexes=[IndexModel([("x", 1), ("y", 1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"x": 1, "y": 1},
            "max": {"x": 2, "y": 2},
        },
        expected=[
            {"_id": 11, "x": 1, "y": 1},
            {"_id": 12, "x": 1, "y": 2},
            {"_id": 13, "x": 1, "y": 3},
            {"_id": 21, "x": 2, "y": 1},
        ],
        msg=(
            "Max on an ascending two-key index should return the documents before the "
            "bound in index order."
        ),
    ),
    CommandTestCase(
        "asc2_both",
        docs=D2,
        indexes=[IndexModel([("x", 1), ("y", 1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"x": 1, "y": 1},
            "min": {"x": 1, "y": 3},
            "max": {"x": 3, "y": 2},
        },
        expected=[
            {"_id": 13, "x": 1, "y": 3},
            {"_id": 21, "x": 2, "y": 1},
            {"_id": 22, "x": 2, "y": 2},
            {"_id": 23, "x": 2, "y": 3},
            {"_id": 31, "x": 3, "y": 1},
        ],
        msg=(
            "Min and max on an ascending two-key index should return the documents from "
            "min up to but not including max."
        ),
    ),
    CommandTestCase(
        "desc2_min",
        docs=D2,
        indexes=[IndexModel([("x", -1), ("y", -1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"x": -1, "y": -1},
            "min": {"x": 2, "y": 2},
        },
        expected=[
            {"_id": 22, "x": 2, "y": 2},
            {"_id": 21, "x": 2, "y": 1},
            {"_id": 13, "x": 1, "y": 3},
            {"_id": 12, "x": 1, "y": 2},
            {"_id": 11, "x": 1, "y": 1},
        ],
        msg=(
            "Min on a descending two-key index should return the documents from the bound "
            "onward in index order."
        ),
    ),
    CommandTestCase(
        "desc2_max",
        docs=D2,
        indexes=[IndexModel([("x", -1), ("y", -1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"x": -1, "y": -1},
            "max": {"x": 2, "y": 2},
        },
        expected=[
            {"_id": 33, "x": 3, "y": 3},
            {"_id": 32, "x": 3, "y": 2},
            {"_id": 31, "x": 3, "y": 1},
            {"_id": 23, "x": 2, "y": 3},
        ],
        msg=(
            "Max on a descending two-key index should return the documents before the "
            "bound in index order."
        ),
    ),
    CommandTestCase(
        "desc2_both",
        docs=D2,
        indexes=[IndexModel([("x", -1), ("y", -1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"x": -1, "y": -1},
            "min": {"x": 3, "y": 1},
            "max": {"x": 1, "y": 2},
        },
        expected=[
            {"_id": 31, "x": 3, "y": 1},
            {"_id": 23, "x": 2, "y": 3},
            {"_id": 22, "x": 2, "y": 2},
            {"_id": 21, "x": 2, "y": 1},
            {"_id": 13, "x": 1, "y": 3},
        ],
        msg=(
            "Min and max on a descending two-key index should return the documents from "
            "min up to but not including max."
        ),
    ),
    CommandTestCase(
        "mixasc2_min",
        docs=D2,
        indexes=[IndexModel([("x", 1), ("y", -1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"x": 1, "y": -1},
            "min": {"x": 2, "y": 2},
        },
        expected=[
            {"_id": 22, "x": 2, "y": 2},
            {"_id": 21, "x": 2, "y": 1},
            {"_id": 33, "x": 3, "y": 3},
            {"_id": 32, "x": 3, "y": 2},
            {"_id": 31, "x": 3, "y": 1},
        ],
        msg=(
            "Min on a two-key index ascending then descending should return the documents "
            "from the bound onward in index order."
        ),
    ),
    CommandTestCase(
        "mixasc2_max",
        docs=D2,
        indexes=[IndexModel([("x", 1), ("y", -1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"x": 1, "y": -1},
            "max": {"x": 2, "y": 2},
        },
        expected=[
            {"_id": 13, "x": 1, "y": 3},
            {"_id": 12, "x": 1, "y": 2},
            {"_id": 11, "x": 1, "y": 1},
            {"_id": 23, "x": 2, "y": 3},
        ],
        msg=(
            "Max on a two-key index ascending then descending should return the documents "
            "before the bound in index order."
        ),
    ),
    CommandTestCase(
        "mixasc2_both",
        docs=D2,
        indexes=[IndexModel([("x", 1), ("y", -1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"x": 1, "y": -1},
            "min": {"x": 1, "y": 2},
            "max": {"x": 3, "y": 2},
        },
        expected=[
            {"_id": 12, "x": 1, "y": 2},
            {"_id": 11, "x": 1, "y": 1},
            {"_id": 23, "x": 2, "y": 3},
            {"_id": 22, "x": 2, "y": 2},
            {"_id": 21, "x": 2, "y": 1},
            {"_id": 33, "x": 3, "y": 3},
        ],
        msg=(
            "Min and max on a two-key index ascending then descending should return the "
            "documents from min up to but not including max."
        ),
    ),
    CommandTestCase(
        "mixdesc2_min",
        docs=D2,
        indexes=[IndexModel([("x", -1), ("y", 1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"x": -1, "y": 1},
            "min": {"x": 2, "y": 2},
        },
        expected=[
            {"_id": 22, "x": 2, "y": 2},
            {"_id": 23, "x": 2, "y": 3},
            {"_id": 11, "x": 1, "y": 1},
            {"_id": 12, "x": 1, "y": 2},
            {"_id": 13, "x": 1, "y": 3},
        ],
        msg=(
            "Min on a two-key index descending then ascending should return the documents "
            "from the bound onward in index order."
        ),
    ),
    CommandTestCase(
        "mixdesc2_max",
        docs=D2,
        indexes=[IndexModel([("x", -1), ("y", 1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"x": -1, "y": 1},
            "max": {"x": 2, "y": 2},
        },
        expected=[
            {"_id": 31, "x": 3, "y": 1},
            {"_id": 32, "x": 3, "y": 2},
            {"_id": 33, "x": 3, "y": 3},
            {"_id": 21, "x": 2, "y": 1},
        ],
        msg=(
            "Max on a two-key index descending then ascending should return the documents "
            "before the bound in index order."
        ),
    ),
    CommandTestCase(
        "mixdesc2_both",
        docs=D2,
        indexes=[IndexModel([("x", -1), ("y", 1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"x": -1, "y": 1},
            "min": {"x": 3, "y": 2},
            "max": {"x": 1, "y": 2},
        },
        expected=[
            {"_id": 32, "x": 3, "y": 2},
            {"_id": 33, "x": 3, "y": 3},
            {"_id": 21, "x": 2, "y": 1},
            {"_id": 22, "x": 2, "y": 2},
            {"_id": 23, "x": 2, "y": 3},
            {"_id": 11, "x": 1, "y": 1},
        ],
        msg=(
            "Min and max on a two-key index descending then ascending should return the "
            "documents from min up to but not including max."
        ),
    ),
    CommandTestCase(
        "asc3_min",
        docs=D3,
        indexes=[IndexModel([("x", 1), ("y", 1), ("z", 1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"x": 1, "y": 1, "z": 1},
            "min": {"x": 1, "y": 2, "z": 2},
        },
        expected=[
            {"_id": 122, "x": 1, "y": 2, "z": 2},
            {"_id": 211, "x": 2, "y": 1, "z": 1},
            {"_id": 212, "x": 2, "y": 1, "z": 2},
            {"_id": 221, "x": 2, "y": 2, "z": 1},
            {"_id": 222, "x": 2, "y": 2, "z": 2},
        ],
        msg=(
            "Min on an ascending three-key index should return the documents from the "
            "bound onward in index order."
        ),
    ),
    CommandTestCase(
        "asc3_max",
        docs=D3,
        indexes=[IndexModel([("x", 1), ("y", 1), ("z", 1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"x": 1, "y": 1, "z": 1},
            "max": {"x": 2, "y": 1, "z": 2},
        },
        expected=[
            {"_id": 111, "x": 1, "y": 1, "z": 1},
            {"_id": 112, "x": 1, "y": 1, "z": 2},
            {"_id": 121, "x": 1, "y": 2, "z": 1},
            {"_id": 122, "x": 1, "y": 2, "z": 2},
            {"_id": 211, "x": 2, "y": 1, "z": 1},
        ],
        msg=(
            "Max on an ascending three-key index should return the documents before the "
            "bound in index order."
        ),
    ),
    CommandTestCase(
        "asc3_both",
        docs=D3,
        indexes=[IndexModel([("x", 1), ("y", 1), ("z", 1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"x": 1, "y": 1, "z": 1},
            "min": {"x": 1, "y": 1, "z": 2},
            "max": {"x": 2, "y": 2, "z": 1},
        },
        expected=[
            {"_id": 112, "x": 1, "y": 1, "z": 2},
            {"_id": 121, "x": 1, "y": 2, "z": 1},
            {"_id": 122, "x": 1, "y": 2, "z": 2},
            {"_id": 211, "x": 2, "y": 1, "z": 1},
            {"_id": 212, "x": 2, "y": 1, "z": 2},
        ],
        msg=(
            "Min and max on an ascending three-key index should return the documents "
            "between the bounds in index order."
        ),
    ),
    CommandTestCase(
        "desc3_min",
        docs=D3,
        indexes=[IndexModel([("x", -1), ("y", -1), ("z", -1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"x": -1, "y": -1, "z": -1},
            "min": {"x": 2, "y": 1, "z": 1},
        },
        expected=[
            {"_id": 211, "x": 2, "y": 1, "z": 1},
            {"_id": 122, "x": 1, "y": 2, "z": 2},
            {"_id": 121, "x": 1, "y": 2, "z": 1},
            {"_id": 112, "x": 1, "y": 1, "z": 2},
            {"_id": 111, "x": 1, "y": 1, "z": 1},
        ],
        msg=(
            "Min on a descending three-key index should return the documents from the "
            "bound onward in index order."
        ),
    ),
    CommandTestCase(
        "desc3_max",
        docs=D3,
        indexes=[IndexModel([("x", -1), ("y", -1), ("z", -1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"x": -1, "y": -1, "z": -1},
            "max": {"x": 1, "y": 2, "z": 2},
        },
        expected=[
            {"_id": 222, "x": 2, "y": 2, "z": 2},
            {"_id": 221, "x": 2, "y": 2, "z": 1},
            {"_id": 212, "x": 2, "y": 1, "z": 2},
            {"_id": 211, "x": 2, "y": 1, "z": 1},
        ],
        msg=(
            "Max on a descending three-key index should return the documents before the "
            "bound in index order."
        ),
    ),
    CommandTestCase(
        "desc3_both",
        docs=D3,
        indexes=[IndexModel([("x", -1), ("y", -1), ("z", -1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"x": -1, "y": -1, "z": -1},
            "min": {"x": 2, "y": 1, "z": 2},
            "max": {"x": 1, "y": 2, "z": 1},
        },
        expected=[
            {"_id": 212, "x": 2, "y": 1, "z": 2},
            {"_id": 211, "x": 2, "y": 1, "z": 1},
            {"_id": 122, "x": 1, "y": 2, "z": 2},
        ],
        msg=(
            "Min and max on a descending three-key index should return the documents "
            "between the bounds in index order."
        ),
    ),
    CommandTestCase(
        "mix3_mid_desc_min",
        docs=D3,
        indexes=[IndexModel([("x", 1), ("y", -1), ("z", 1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"x": 1, "y": -1, "z": 1},
            "min": {"x": 1, "y": 1, "z": 2},
        },
        expected=[
            {"_id": 112, "x": 1, "y": 1, "z": 2},
            {"_id": 221, "x": 2, "y": 2, "z": 1},
            {"_id": 222, "x": 2, "y": 2, "z": 2},
            {"_id": 211, "x": 2, "y": 1, "z": 1},
            {"_id": 212, "x": 2, "y": 1, "z": 2},
        ],
        msg=(
            "Min on a three-key index with a descending middle key should return the "
            "documents from the bound onward in index order."
        ),
    ),
    CommandTestCase(
        "mix3_mid_desc_max",
        docs=D3,
        indexes=[IndexModel([("x", 1), ("y", -1), ("z", 1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"x": 1, "y": -1, "z": 1},
            "max": {"x": 2, "y": 2, "z": 2},
        },
        expected=[
            {"_id": 121, "x": 1, "y": 2, "z": 1},
            {"_id": 122, "x": 1, "y": 2, "z": 2},
            {"_id": 111, "x": 1, "y": 1, "z": 1},
            {"_id": 112, "x": 1, "y": 1, "z": 2},
            {"_id": 221, "x": 2, "y": 2, "z": 1},
        ],
        msg=(
            "Max on a three-key index with a descending middle key should return the "
            "documents before the bound in index order."
        ),
    ),
    CommandTestCase(
        "mix3_mid_desc_both",
        docs=D3,
        indexes=[IndexModel([("x", 1), ("y", -1), ("z", 1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"x": 1, "y": -1, "z": 1},
            "min": {"x": 1, "y": 1, "z": 2},
            "max": {"x": 2, "y": 1, "z": 2},
        },
        expected=[
            {"_id": 112, "x": 1, "y": 1, "z": 2},
            {"_id": 221, "x": 2, "y": 2, "z": 1},
            {"_id": 222, "x": 2, "y": 2, "z": 2},
            {"_id": 211, "x": 2, "y": 1, "z": 1},
        ],
        msg=(
            "Min and max on a three-key index with a descending middle key should return "
            "the documents between the bounds in index order."
        ),
    ),
    CommandTestCase(
        "mix3_first_desc_both",
        docs=D3,
        indexes=[IndexModel([("x", -1), ("y", 1), ("z", 1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"x": -1, "y": 1, "z": 1},
            "min": {"x": 2, "y": 1, "z": 2},
            "max": {"x": 1, "y": 2, "z": 1},
        },
        expected=[
            {"_id": 212, "x": 2, "y": 1, "z": 2},
            {"_id": 221, "x": 2, "y": 2, "z": 1},
            {"_id": 222, "x": 2, "y": 2, "z": 2},
            {"_id": 111, "x": 1, "y": 1, "z": 1},
            {"_id": 112, "x": 1, "y": 1, "z": 2},
        ],
        msg=(
            "Min and max on a three-key index with a descending first key should return "
            "the documents between the bounds in index order."
        ),
    ),
    CommandTestCase(
        "mix3_last_desc_both",
        docs=D3,
        indexes=[IndexModel([("x", 1), ("y", 1), ("z", -1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"x": 1, "y": 1, "z": -1},
            "min": {"x": 1, "y": 1, "z": 1},
            "max": {"x": 2, "y": 1, "z": 1},
        },
        expected=[
            {"_id": 111, "x": 1, "y": 1, "z": 1},
            {"_id": 122, "x": 1, "y": 2, "z": 2},
            {"_id": 121, "x": 1, "y": 2, "z": 1},
            {"_id": 212, "x": 2, "y": 1, "z": 2},
        ],
        msg=(
            "Min and max on a three-key index with a descending last key should return "
            "the documents between the bounds in index order."
        ),
    ),
    CommandTestCase(
        "mix3_alternating_both",
        docs=D3,
        indexes=[IndexModel([("x", -1), ("y", 1), ("z", -1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"x": -1, "y": 1, "z": -1},
            "min": {"x": 2, "y": 1, "z": 1},
            "max": {"x": 1, "y": 1, "z": 2},
        },
        expected=[
            {"_id": 211, "x": 2, "y": 1, "z": 1},
            {"_id": 222, "x": 2, "y": 2, "z": 2},
            {"_id": 221, "x": 2, "y": 2, "z": 1},
        ],
        msg=(
            "Min and max on a three-key index with alternating directions should return "
            "the documents between the bounds in index order."
        ),
    ),
    CommandTestCase(
        "mix4_alternating_both",
        docs=D4,
        indexes=[IndexModel([("w", 1), ("x", -1), ("y", 1), ("z", -1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"w": 1, "x": -1, "y": 1, "z": -1},
            "min": {"w": 1, "x": 2, "y": 1, "z": 1},
            "max": {"w": 2, "x": 1, "y": 2, "z": 2},
        },
        expected=[
            {"_id": 1211, "w": 1, "x": 2, "y": 1, "z": 1},
            {"_id": 1222, "w": 1, "x": 2, "y": 2, "z": 2},
            {"_id": 1221, "w": 1, "x": 2, "y": 2, "z": 1},
            {"_id": 1112, "w": 1, "x": 1, "y": 1, "z": 2},
            {"_id": 1111, "w": 1, "x": 1, "y": 1, "z": 1},
            {"_id": 1122, "w": 1, "x": 1, "y": 2, "z": 2},
            {"_id": 1121, "w": 1, "x": 1, "y": 2, "z": 1},
            {"_id": 2212, "w": 2, "x": 2, "y": 1, "z": 2},
            {"_id": 2211, "w": 2, "x": 2, "y": 1, "z": 1},
            {"_id": 2222, "w": 2, "x": 2, "y": 2, "z": 2},
            {"_id": 2221, "w": 2, "x": 2, "y": 2, "z": 1},
            {"_id": 2112, "w": 2, "x": 1, "y": 1, "z": 2},
            {"_id": 2111, "w": 2, "x": 1, "y": 1, "z": 1},
        ],
        msg=(
            "Min and max on a four-key index with alternating directions should return "
            "the documents between the bounds."
        ),
    ),
    CommandTestCase(
        "mix5_alternating_both",
        docs=D5,
        indexes=[IndexModel([("v", -1), ("w", 1), ("x", -1), ("y", 1), ("z", -1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"v": -1, "w": 1, "x": -1, "y": 1, "z": -1},
            "min": {"v": 2, "w": 1, "x": 1, "y": 1, "z": 2},
            "max": {"v": 1, "w": 2, "x": 2, "y": 2, "z": 1},
        },
        expected=[
            {"_id": 21112, "v": 2, "w": 1, "x": 1, "y": 1, "z": 2},
            {"_id": 21111, "v": 2, "w": 1, "x": 1, "y": 1, "z": 1},
            {"_id": 21122, "v": 2, "w": 1, "x": 1, "y": 2, "z": 2},
            {"_id": 21121, "v": 2, "w": 1, "x": 1, "y": 2, "z": 1},
            {"_id": 22212, "v": 2, "w": 2, "x": 2, "y": 1, "z": 2},
            {"_id": 22211, "v": 2, "w": 2, "x": 2, "y": 1, "z": 1},
            {"_id": 22222, "v": 2, "w": 2, "x": 2, "y": 2, "z": 2},
            {"_id": 22221, "v": 2, "w": 2, "x": 2, "y": 2, "z": 1},
            {"_id": 22112, "v": 2, "w": 2, "x": 1, "y": 1, "z": 2},
            {"_id": 22111, "v": 2, "w": 2, "x": 1, "y": 1, "z": 1},
            {"_id": 22122, "v": 2, "w": 2, "x": 1, "y": 2, "z": 2},
            {"_id": 22121, "v": 2, "w": 2, "x": 1, "y": 2, "z": 1},
            {"_id": 11212, "v": 1, "w": 1, "x": 2, "y": 1, "z": 2},
            {"_id": 11211, "v": 1, "w": 1, "x": 2, "y": 1, "z": 1},
            {"_id": 11222, "v": 1, "w": 1, "x": 2, "y": 2, "z": 2},
            {"_id": 11221, "v": 1, "w": 1, "x": 2, "y": 2, "z": 1},
            {"_id": 11112, "v": 1, "w": 1, "x": 1, "y": 1, "z": 2},
            {"_id": 11111, "v": 1, "w": 1, "x": 1, "y": 1, "z": 1},
            {"_id": 11122, "v": 1, "w": 1, "x": 1, "y": 2, "z": 2},
            {"_id": 11121, "v": 1, "w": 1, "x": 1, "y": 2, "z": 1},
            {"_id": 12212, "v": 1, "w": 2, "x": 2, "y": 1, "z": 2},
            {"_id": 12211, "v": 1, "w": 2, "x": 2, "y": 1, "z": 1},
            {"_id": 12222, "v": 1, "w": 2, "x": 2, "y": 2, "z": 2},
        ],
        msg=(
            "Min and max on a five-key index with alternating directions should return "
            "the documents between the bounds."
        ),
    ),
    CommandTestCase(
        "hint_selects_direction",
        docs=D2,
        indexes=[
            IndexModel([("x", 1), ("y", 1)], name="fwd"),
            IndexModel([("x", -1), ("y", -1)], name="rev"),
            IndexModel([("x", 1), ("y", -1)], name="mix"),
        ],
        command=lambda ctx: {"find": ctx.collection, "hint": "mix", "min": {"x": 2, "y": 2}},
        expected=[
            {"_id": 22, "x": 2, "y": 2},
            {"_id": 21, "x": 2, "y": 1},
            {"_id": 33, "x": 3, "y": 3},
            {"_id": 32, "x": 3, "y": 2},
            {"_id": 31, "x": 3, "y": 1},
        ],
        msg=(
            "Min should follow the key order of the index the hint names when other "
            "indexes share its keys."
        ),
    ),
    CommandTestCase(
        "hint_by_name_compound",
        docs=D2,
        indexes=[IndexModel([("x", 1), ("y", -1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": "x_1_y_-1",
            "min": {"x": 1, "y": 2},
            "max": {"x": 3, "y": 2},
        },
        expected=[
            {"_id": 12, "x": 1, "y": 2},
            {"_id": 11, "x": 1, "y": 1},
            {"_id": 23, "x": 2, "y": 3},
            {"_id": 22, "x": 2, "y": 2},
            {"_id": 21, "x": 2, "y": 1},
            {"_id": 33, "x": 3, "y": 3},
        ],
        msg=(
            "Min and max with an index name hint should return the same documents as with "
            "the key pattern."
        ),
    ),
]

# Property [Later Key Decides]: with equal earlier keys, the next key in its own direction decides.
LATER_KEY_DECIDES_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        "asc2_first_equal_later_decides",
        docs=D2,
        indexes=[IndexModel([("x", 1), ("y", 1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"x": 1, "y": 1},
            "min": {"x": 2, "y": 1},
            "max": {"x": 2, "y": 3},
        },
        expected=[{"_id": 21, "x": 2, "y": 1}, {"_id": 22, "x": 2, "y": 2}],
        msg="Bounds equal on the first key should select by the second key.",
    ),
    CommandTestCase(
        "mixasc2_first_equal_later_decides",
        docs=D2,
        indexes=[IndexModel([("x", 1), ("y", -1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"x": 1, "y": -1},
            "min": {"x": 2, "y": 3},
            "max": {"x": 2, "y": 1},
        },
        expected=[{"_id": 23, "x": 2, "y": 3}, {"_id": 22, "x": 2, "y": 2}],
        msg="Bounds equal on the first key should select by the descending second key.",
    ),
    CommandTestCase(
        "mixdesc2_first_equal_later_decides",
        docs=D2,
        indexes=[IndexModel([("x", -1), ("y", 1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"x": -1, "y": 1},
            "min": {"x": 2, "y": 1},
            "max": {"x": 2, "y": 3},
        },
        expected=[{"_id": 21, "x": 2, "y": 1}, {"_id": 22, "x": 2, "y": 2}],
        msg="Bounds equal on the descending first key should select by the ascending second key.",
    ),
    CommandTestCase(
        "asc3_same_prefix_both",
        docs=D3,
        indexes=[IndexModel([("x", 1), ("y", 1), ("z", 1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"x": 1, "y": 1, "z": 1},
            "min": {"x": 1, "y": 1, "z": 2},
            "max": {"x": 1, "y": 2, "z": 2},
        },
        expected=[{"_id": 112, "x": 1, "y": 1, "z": 2}, {"_id": 121, "x": 1, "y": 2, "z": 1}],
        msg="Bounds sharing the first key should return a range inside that key value.",
    ),
    CommandTestCase(
        "asc3_spanning_first_both",
        docs=D3,
        indexes=[IndexModel([("x", 1), ("y", 1), ("z", 1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"x": 1, "y": 1, "z": 1},
            "min": {"x": 1, "y": 2, "z": 2},
            "max": {"x": 2, "y": 1, "z": 1},
        },
        expected=[{"_id": 122, "x": 1, "y": 2, "z": 2}],
        msg="Bounds whose first keys differ should be valid even when later keys are lower in max.",
    ),
]

# Property [Special Bound Values]: MinKey, MaxKey, infinities and values of other types as bounds.
SPECIAL_BOUND_VALUES_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        "asc2_later_minkey_maxkey",
        docs=D2,
        indexes=[IndexModel([("x", 1), ("y", 1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"x": 1, "y": 1},
            "min": {"x": 2, "y": MinKey()},
            "max": {"x": 2, "y": MaxKey()},
        },
        expected=[
            {"_id": 21, "x": 2, "y": 1},
            {"_id": 22, "x": 2, "y": 2},
            {"_id": 23, "x": 2, "y": 3},
        ],
        msg=(
            "MinKey and MaxKey on the second key should select every document of the "
            "first key value."
        ),
    ),
    CommandTestCase(
        "asc2_later_maxkey_min",
        docs=D2,
        indexes=[IndexModel([("x", 1), ("y", 1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"x": 1, "y": 1},
            "min": {"x": 2, "y": MaxKey()},
        },
        expected=[
            {"_id": 31, "x": 3, "y": 1},
            {"_id": 32, "x": 3, "y": 2},
            {"_id": 33, "x": 3, "y": 3},
        ],
        msg=(
            "Min with MaxKey on the second key should start after every document of the "
            "first key value."
        ),
    ),
    CommandTestCase(
        "asc2_later_minkey_max",
        docs=D2,
        indexes=[IndexModel([("x", 1), ("y", 1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"x": 1, "y": 1},
            "max": {"x": 2, "y": MinKey()},
        },
        expected=[
            {"_id": 11, "x": 1, "y": 1},
            {"_id": 12, "x": 1, "y": 2},
            {"_id": 13, "x": 1, "y": 3},
        ],
        msg=(
            "Max with MinKey on the second key should end before every document of the "
            "first key value."
        ),
    ),
    CommandTestCase(
        "mixasc2_later_maxkey_min",
        docs=D2,
        indexes=[IndexModel([("x", 1), ("y", -1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"x": 1, "y": -1},
            "min": {"x": 2, "y": MaxKey()},
        },
        expected=[
            {"_id": 23, "x": 2, "y": 3},
            {"_id": 22, "x": 2, "y": 2},
            {"_id": 21, "x": 2, "y": 1},
            {"_id": 33, "x": 3, "y": 3},
            {"_id": 32, "x": 3, "y": 2},
            {"_id": 31, "x": 3, "y": 1},
        ],
        msg="Min with MaxKey on a descending second key should start at the first key value.",
    ),
    CommandTestCase(
        "mixasc2_later_minkey_min",
        docs=D2,
        indexes=[IndexModel([("x", 1), ("y", -1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"x": 1, "y": -1},
            "min": {"x": 2, "y": MinKey()},
        },
        expected=[
            {"_id": 33, "x": 3, "y": 3},
            {"_id": 32, "x": 3, "y": 2},
            {"_id": 31, "x": 3, "y": 1},
        ],
        msg="Min with MinKey on a descending second key should start after the first key value.",
    ),
    CommandTestCase(
        "mixasc2_infinity_desc_key",
        docs=D2,
        indexes=[IndexModel([("x", 1), ("y", -1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"x": 1, "y": -1},
            "min": {"x": 2, "y": FLOAT_INFINITY},
        },
        expected=[
            {"_id": 23, "x": 2, "y": 3},
            {"_id": 22, "x": 2, "y": 2},
            {"_id": 21, "x": 2, "y": 1},
            {"_id": 33, "x": 3, "y": 3},
            {"_id": 32, "x": 3, "y": 2},
            {"_id": 31, "x": 3, "y": 1},
        ],
        msg="Min with Infinity on a descending second key should start at the first key value.",
    ),
    CommandTestCase(
        "asc2_infinity_first_key",
        docs=INF_DOCS,
        indexes=[IndexModel([("x", 1), ("y", 1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"x": 1, "y": 1},
            "min": {"x": FLOAT_NEGATIVE_INFINITY, "y": 2},
            "max": {"x": FLOAT_INFINITY, "y": 1},
        },
        expected=[
            {"_id": 2, "x": FLOAT_NEGATIVE_INFINITY, "y": 2},
            {"_id": 11, "x": -1.5, "y": 1},
            {"_id": 12, "x": -1.5, "y": 2},
            {"_id": 21, "x": 0.0, "y": 1},
            {"_id": 22, "x": 0.0, "y": 2},
            {"_id": 31, "x": 2.5, "y": 1},
            {"_id": 32, "x": 2.5, "y": 2},
        ],
        msg="Infinite bounds on the first key should return the documents between them.",
    ),
    CommandTestCase(
        "asc2_cross_type_later_key",
        docs=D2,
        indexes=[IndexModel([("x", 1), ("y", 1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"x": 1, "y": 1},
            "min": {"x": 2, "y": "s"},
        },
        expected=[
            {"_id": 31, "x": 3, "y": 1},
            {"_id": 32, "x": 3, "y": 2},
            {"_id": 33, "x": 3, "y": 3},
        ],
        msg=(
            "A string bound on a numeric second key should start after every number of "
            "that first key."
        ),
    ),
    CommandTestCase(
        "mixasc2_cross_type_min",
        docs=XTYPE_DOCS,
        indexes=[IndexModel([("x", 1), ("y", -1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"x": 1, "y": -1},
            "min": {"x": 1, "y": "m"},
        },
        expected=[
            {"_id": 13, "x": 1, "y": "m"},
            {"_id": 12, "x": 1, "y": 2},
            {"_id": 11, "x": 1, "y": 1},
            {"_id": 24, "x": 2, "y": "n"},
            {"_id": 23, "x": 2, "y": "m"},
            {"_id": 22, "x": 2, "y": 2},
            {"_id": 21, "x": 2, "y": 1},
        ],
        msg="Min with a string on a descending key of mixed types should follow type order.",
    ),
    CommandTestCase(
        "mixasc2_cross_type_max",
        docs=XTYPE_DOCS,
        indexes=[IndexModel([("x", 1), ("y", -1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"x": 1, "y": -1},
            "max": {"x": 2, "y": "m"},
        },
        expected=[
            {"_id": 14, "x": 1, "y": "n"},
            {"_id": 13, "x": 1, "y": "m"},
            {"_id": 12, "x": 1, "y": 2},
            {"_id": 11, "x": 1, "y": 1},
            {"_id": 24, "x": 2, "y": "n"},
        ],
        msg="Max with a string on a descending key of mixed types should follow type order.",
    ),
    CommandTestCase(
        "asc2_numeric_types_bound",
        docs=D2,
        indexes=[IndexModel([("x", 1), ("y", 1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"x": 1, "y": 1},
            "min": {"x": Int64(2), "y": Decimal128("2")},
        },
        expected=[
            {"_id": 22, "x": 2, "y": 2},
            {"_id": 23, "x": 2, "y": 3},
            {"_id": 31, "x": 3, "y": 1},
            {"_id": 32, "x": 3, "y": 2},
            {"_id": 33, "x": 3, "y": 3},
        ],
        msg="Long and decimal bounds should select the same documents as equal int bounds.",
    ),
    CommandTestCase(
        "asc3_mixed_type_keys",
        docs=MIXED3_DOCS,
        indexes=[IndexModel([("x", 1), ("y", 1), ("z", 1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"x": 1, "y": 1, "z": 1},
            "min": {"x": 1, "y": "b", "z": DATE_B},
            "max": {"x": 2, "y": "a", "z": DATE_A},
        },
        expected=[{"_id": 122, "x": 1, "y": "b", "z": datetime(2021, 1, 1, tzinfo=timezone.utc)}],
        msg="Bounds over keys of different types should follow each key's order.",
    ),
    CommandTestCase(
        "asc3_type_limits",
        docs=LIMITS3_DOCS,
        indexes=[IndexModel([("x", 1), ("y", 1), ("z", 1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"x": 1, "y": 1, "z": 1},
            "min": {"x": INT32_MIN, "y": "", "z": EPOCH},
            "max": {"x": INT32_MAX, "y": "m", "z": DATE_B},
        },
        expected=[
            {"_id": 111, "x": INT32_MIN, "y": "", "z": datetime(1970, 1, 1, tzinfo=timezone.utc)},
            {"_id": 112, "x": INT32_MIN, "y": "", "z": datetime(2021, 1, 1, tzinfo=timezone.utc)},
            {"_id": 121, "x": INT32_MIN, "y": "m", "z": datetime(1970, 1, 1, tzinfo=timezone.utc)},
            {"_id": 122, "x": INT32_MIN, "y": "m", "z": datetime(2021, 1, 1, tzinfo=timezone.utc)},
            {"_id": 211, "x": INT32_MAX, "y": "", "z": datetime(1970, 1, 1, tzinfo=timezone.utc)},
            {"_id": 212, "x": INT32_MAX, "y": "", "z": datetime(2021, 1, 1, tzinfo=timezone.utc)},
            {"_id": 221, "x": INT32_MAX, "y": "m", "z": datetime(1970, 1, 1, tzinfo=timezone.utc)},
        ],
        msg="Bounds at type limits should return the documents between them.",
    ),
]

# Property [Compound Document Shapes]: null, missing, array and nested keys inside compound bounds.
COMPOUND_DOCUMENT_SHAPES_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        "asc3_null_missing_keys",
        docs=NULL3_DOCS,
        indexes=[IndexModel([("x", 1), ("y", 1), ("z", 1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"x": 1, "y": 1, "z": 1},
            "min": {"x": 1, "y": None, "z": None},
            "max": {"x": 2, "y": 1, "z": 1},
        },
        expected=[
            {"_id": 1, "x": 1, "y": None, "z": 1},
            {"_id": 2, "x": 1, "z": 1},
            {"_id": 3, "x": 1, "y": 1},
            {"_id": 6, "x": 1, "y": 1, "z": None},
            {"_id": 4, "x": 1, "y": 1, "z": 1},
        ],
        msg="A null bound should include null and missing keys, which sort before numbers.",
    ),
    CommandTestCase(
        "mixasc2_null_missing_min",
        docs=NULL2_DOCS,
        indexes=[IndexModel([("x", 1), ("y", -1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"x": 1, "y": -1},
            "min": {"x": 1, "y": None},
        },
        expected=[{"_id": 1, "x": 1}, {"_id": 2, "x": 1, "y": None}, {"_id": 5, "x": 2, "y": 0}],
        msg="Min with null on a descending key should start at null and missing values.",
    ),
    CommandTestCase(
        "mixasc2_null_missing_max",
        docs=NULL2_DOCS,
        indexes=[IndexModel([("x", 1), ("y", -1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"x": 1, "y": -1},
            "max": {"x": 1, "y": None},
        },
        expected=[{"_id": 4, "y": 1}, {"_id": 3, "x": 1, "y": 1}],
        msg="Max with null on a descending key should end before null and missing values.",
    ),
    CommandTestCase(
        "asc3_multikey_middle",
        docs=MK_MID_DOCS,
        indexes=[IndexModel([("x", 1), ("y", 1), ("z", 1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"x": 1, "y": 1, "z": 1},
            "min": {"x": 1, "y": 2, "z": 1},
            "max": {"x": 2, "y": 1, "z": 1},
        },
        expected=[
            {"_id": 2, "x": 1, "y": 2, "z": 2},
            {"_id": 1, "x": 1, "y": [1, 3], "z": 1},
            {"_id": 3, "x": 2, "y": [0, 4], "z": 1},
        ],
        msg="A document with an array key in range should be returned once.",
    ),
    CommandTestCase(
        "asc3_multikey_first",
        docs=MK_FIRST_DOCS,
        indexes=[IndexModel([("x", 1), ("y", 1), ("z", 1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"x": 1, "y": 1, "z": 1},
            "min": {"x": 2, "y": 1, "z": 1},
            "max": {"x": 3, "y": 2, "z": 2},
        },
        expected=[{"_id": 2, "x": 2, "y": 1, "z": 1}, {"_id": 1, "x": [1, 3], "y": 1, "z": 1}],
        msg="A document with an array first key in range should be returned once.",
    ),
    CommandTestCase(
        "mixasc2_multikey_min",
        docs=MK2_DOCS,
        indexes=[IndexModel([("x", 1), ("y", -1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"x": 1, "y": -1},
            "min": {"x": 1, "y": 4},
        },
        expected=[
            {"_id": 2, "x": 1, "y": 3},
            {"_id": 1, "x": 1, "y": [1, 5]},
            {"_id": 3, "x": 2, "y": [0, 2]},
        ],
        msg=(
            "Min on a descending array key should return a document when one of its keys "
            "is in range."
        ),
    ),
    CommandTestCase(
        "mixasc2_multikey_max",
        docs=MK2_DOCS,
        indexes=[IndexModel([("x", 1), ("y", -1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"x": 1, "y": -1},
            "max": {"x": 1, "y": 2},
        },
        expected=[{"_id": 1, "x": 1, "y": [1, 5]}, {"_id": 2, "x": 1, "y": 3}],
        msg=(
            "Max on a descending array key should return a document when one of its keys "
            "is in range."
        ),
    ),
    CommandTestCase(
        "nested_compound_both",
        docs=NESTED2_DOCS,
        indexes=[IndexModel([("a.b", 1), ("c.d", 1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"a.b": 1, "c.d": 1},
            "min": {"a.b": 1, "c.d": 2},
            "max": {"a.b": 3, "c.d": 1},
        },
        expected=[
            {"_id": 12, "a": {"b": 1}, "c": {"d": 2}},
            {"_id": 13, "a": {"b": 1}, "c": {"d": 3}},
            {"_id": 21, "a": {"b": 2}, "c": {"d": 1}},
            {"_id": 22, "a": {"b": 2}, "c": {"d": 2}},
            {"_id": 23, "a": {"b": 2}, "c": {"d": 3}},
        ],
        msg="Min and max on dotted keys should bound the nested values.",
    ),
    CommandTestCase(
        "nested_with_top_level_both",
        docs=NESTED3_DOCS,
        indexes=[IndexModel([("x", 1), ("a.b", 1), ("c.d", 1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"x": 1, "a.b": 1, "c.d": 1},
            "min": {"x": 1, "a.b": 2, "c.d": 1},
            "max": {"x": 2, "a.b": 2, "c.d": 1},
        },
        expected=[
            {"_id": 121, "x": 1, "a": {"b": 2}, "c": {"d": 1}},
            {"_id": 122, "x": 1, "a": {"b": 2}, "c": {"d": 2}},
            {"_id": 211, "x": 2, "a": {"b": 1}, "c": {"d": 1}},
            {"_id": 212, "x": 2, "a": {"b": 1}, "c": {"d": 2}},
        ],
        msg="Min and max on a top-level key followed by dotted keys should bound them in order.",
    ),
    CommandTestCase(
        "id_compound_both",
        docs=ID_DOCS,
        indexes=[IndexModel([("_id", 1), ("x", 1)])],
        command=lambda ctx: {
            "find": ctx.collection,
            "hint": {"_id": 1, "x": 1},
            "min": {"_id": 2, "x": 2},
            "max": {"_id": 5, "x": 0},
        },
        expected=[{"_id": 2, "x": 2}, {"_id": 3, "x": 0}, {"_id": 4, "x": 1}],
        msg="Min and max on an index led by _id should bound by _id then the next key.",
    ),
]

TEST_FIND_MIN_MAX_COMPOUND_TESTS = (
    KEY_DIRECTION_BOUNDS_TESTS
    + LATER_KEY_DECIDES_TESTS
    + SPECIAL_BOUND_VALUES_TESTS
    + COMPOUND_DOCUMENT_SHAPES_TESTS
)


@pytest.mark.parametrize("test", pytest_params(TEST_FIND_MIN_MAX_COMPOUND_TESTS))
def test_find_min_max_compound(database_client, collection, test):
    """Test find min and max bounds on compound indexes."""
    collection = test.prepare(database_client, collection)
    ctx = CommandContext.from_collection(collection)
    result = execute_command(collection, test.build_command(ctx))
    assertResult(
        result,
        expected=test.build_expected(ctx),
        error_code=test.error_code,
        msg=test.msg,
    )
