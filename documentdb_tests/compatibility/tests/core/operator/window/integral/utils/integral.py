"""Shared helpers for the $integral tests.

A test gives its points as (x, y) pairs in _id order. Each document is
{"_id": i + 1, "x": x, "y": y}; MISSING leaves the field out. The stage sorts by x
unless the test says otherwise, and the output rows come back in _id order with
the output field only, so each expected row is {"result": value}.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Any

from documentdb_tests.framework.test_case import BaseTestCase

MISSING = object()
UNSET = object()

EPOCH = datetime(2026, 1, 1, tzinfo=timezone.utc)
GROWING = {"documents": ["unbounded", "current"]}


def at_ms(milliseconds: int) -> datetime:
    """The date `milliseconds` after EPOCH."""
    return EPOCH + timedelta(milliseconds=milliseconds)


def at_seconds(seconds: float) -> datetime:
    """The date `seconds` after EPOCH."""
    return EPOCH + timedelta(seconds=seconds)


def point_docs(points: list[tuple[Any, Any]]) -> list[dict[str, Any]]:
    """Documents {"_id": i + 1, "x": x, "y": y} for the (x, y) points; MISSING drops a field."""
    docs = []
    for i, (x, y) in enumerate(points):
        doc: dict[str, Any] = {"_id": i + 1}
        if x is not MISSING:
            doc["x"] = x
        if y is not MISSING:
            doc["y"] = y
        docs.append(doc)
    return docs


def results(*values: Any) -> list[dict[str, Any]]:
    """The expected output rows [{"result": v1}, ...], in _id order."""
    return [{"result": v} for v in values]


@dataclass(frozen=True)
class IntegralCase(BaseTestCase):
    """Points in _id order, the $integral argument, its frame and the stage's sortBy."""

    points: list = field(default_factory=list)
    spec: Any = field(default_factory=lambda: {"input": "$y"})
    window: Any = UNSET
    sort_by: Any = field(default_factory=lambda: {"x": 1})
    partition_by: Any = None
    output_extra: dict = field(default_factory=dict)


def integral_pipeline(test: IntegralCase) -> list[dict[str, Any]]:
    """The $setWindowFields stage of the test, then a $sort on _id and a $project of result."""
    output: dict[str, Any] = {"$integral": test.spec}
    if test.window is not UNSET:
        output["window"] = test.window
    output.update(test.output_extra)
    stage: dict[str, Any] = {"output": {"result": output}}
    if test.sort_by is not UNSET:
        stage["sortBy"] = test.sort_by
    if test.partition_by is not None:
        stage["partitionBy"] = test.partition_by
    return [
        {"$setWindowFields": stage},
        {"$sort": {"_id": 1}},
        {"$project": {"_id": 0, "result": 1}},
    ]


def integral_command(collection, test: IntegralCase) -> dict[str, Any]:
    """Insert the points of the test and give the aggregate command of its $integral stage."""
    if test.points:
        collection.insert_many(point_docs(test.points))
    return {"aggregate": collection.name, "pipeline": integral_pipeline(test), "cursor": {}}
