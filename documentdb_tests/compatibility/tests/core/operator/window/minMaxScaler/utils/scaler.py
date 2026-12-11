"""Shared data helpers for $minMaxScaler tests.

The tests run their pipelines with run_window_operator (window/utils). The helpers
here only build the input documents and the expected rows.
"""

from __future__ import annotations

from typing import Any

# Keeps only the output field, so each expected row is {"result": value}.
RESULT_ONLY: list[dict[str, Any]] = [{"$project": {"_id": 0, "result": 1}}]


def docs_of(values: list[Any]) -> list[dict[str, Any]]:
    """Documents {"_id": 1, "value": v1}, {"_id": 2, "value": v2}, ... in sort order."""
    return [{"_id": i + 1, "value": v} for i, v in enumerate(values)]


def results(*values: Any) -> list[dict[str, Any]]:
    """The expected output rows [{"result": v1}, ...], in sort order."""
    return [{"result": v} for v in values]
