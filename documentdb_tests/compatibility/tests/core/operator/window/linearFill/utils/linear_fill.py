"""Shared helpers for $linearFill tests.

A test case lists documents {"_id": i, "t": x, "v": input} in sort order. `t` is the sortBy
value (x) and `v` the input. A pair whose input is MISSING has no `v` field. Every pipeline
ends with a $sort on _id and a $project that keeps the output field, so each expected row is
{"result": value}.
"""

from __future__ import annotations

from typing import Any

# An input that is absent from the document (as opposed to null).
MISSING = object()

KEEP_RESULT: list[dict[str, Any]] = [{"$sort": {"_id": 1}}, {"$project": {"_id": 0, "result": 1}}]


def rows(*pairs: tuple[Any, Any]) -> list[dict[str, Any]]:
    """Documents {"_id": 1, "t": x1, "v": y1}, ... for (x, y) pairs; MISSING drops the field."""
    docs = []
    for i, (x, y) in enumerate(pairs):
        doc: dict[str, Any] = {"_id": i + 1, "t": x}
        if y is not MISSING:
            doc["v"] = y
        docs.append(doc)
    return docs


def numbered(*values: Any) -> list[dict[str, Any]]:
    """rows() with x = 1, 2, 3, ... for each input in order."""
    return rows(*[(i + 1, v) for i, v in enumerate(values)])


def results(*values: Any) -> list[dict[str, Any]]:
    """The expected output rows [{"result": v1}, ...] in _id order."""
    return [{"result": v} for v in values]


def linear_fill_stage(
    expression: Any = "$v",
    sort_by: Any = None,
    partition_by: Any = None,
    operator_extra: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """The stage {$setWindowFields: {sortBy, output: {result: {$linearFill: expression}}}}.

    sort_by defaults to {"t": 1}. partition_by is left out when None. operator_extra adds
    sibling keys next to the operator (window, a second operator, ...).
    """
    operator: dict[str, Any] = {"$linearFill": expression}
    if operator_extra:
        operator.update(operator_extra)
    spec: dict[str, Any] = {"sortBy": {"t": 1} if sort_by is None else sort_by}
    if partition_by is not None:
        spec["partitionBy"] = partition_by
    spec["output"] = {"result": operator}
    return {"$setWindowFields": spec}


def aggregate_command(collection, pipeline: list[dict[str, Any]]) -> dict[str, Any]:
    """The aggregate command that runs the pipeline on the collection."""
    return {"aggregate": collection.name, "pipeline": pipeline, "cursor": {}}


def linear_fill_pipeline(
    expression: Any = "$v",
    sort_by: Any = None,
    partition_by: Any = None,
    operator_extra: dict[str, Any] | None = None,
    stages_before: list[dict[str, Any]] | None = None,
    keep_result: bool = True,
    stages_after: list[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    """[stages_before..., $linearFill stage, $sort by _id, $project {result}, stages_after...]."""
    pipeline = list(stages_before or [])
    pipeline.append(linear_fill_stage(expression, sort_by, partition_by, operator_extra))
    if keep_result:
        pipeline.extend(KEEP_RESULT)
    pipeline.extend(stages_after or [])
    return pipeline
