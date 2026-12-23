"""
Tests for sortBy field paths and stored arrays in a $setWindowFields range window.

The sortBy value a range window checks is the value of the sortBy path. A dotted path
through subdocuments gives the scalar at its end, which a range window accepts. A path
that passes through an array, an array index path (whether or not the index hits an
element) and a stored array all give an array value, which is neither a number nor a
date: a numeric range window fails with RANGE_SORTBY_NOT_NUMERIC_ERROR and a time
range window with TIME_RANGE_SORTBY_NOT_DATE_ERROR, wherever the array document
is inserted and on every frame shape.
"""

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Optional

import pytest

from documentdb_tests.compatibility.tests.core.operator.window.utils.window_test_case import (
    run_window_operator,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import (
    RANGE_SORTBY_NOT_NUMERIC_ERROR,
    TIME_RANGE_SORTBY_NOT_DATE_ERROR,
)
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_case import BaseTestCase

DATE = datetime(2021, 1, 1, tzinfo=timezone.utc)
NO_OFFSET_FRAMES: dict[str, list[Any]] = {
    "unbounded_to_0": ["unbounded", 0],
    "0_to_unbounded": [0, "unbounded"],
    "0_to_0": [0, 0],
}
DOTTED_ARRAY_FRAMES: dict[str, list[Any]] = {
    "minus1_to_0": [-1, 0],
    "unbounded_to_0": ["unbounded", 0],
}
# Per path: the path and the array document it misses an element of.
INDEX_MISSES: list[tuple[str, str, dict[str, Any]]] = [
    ("index_past_end", "a.5", {"a": [1]}),
    ("index_into_empty", "a.0", {"a": []}),
    ("index_then_field", "a.0.b", {"a": [5]}),
    ("nested_index_into_empty", "a.0.0", {"a": [[]]}),
]
# Per window: its unit, bounds and error code.
INDEX_MISS_WINDOWS: list[tuple[str, Optional[str], list[Any], int]] = [
    ("numeric_unbounded_to_0", None, ["unbounded", 0], RANGE_SORTBY_NOT_NUMERIC_ERROR),
    ("time_minus1_to_1", "minute", [-1, 1], TIME_RANGE_SORTBY_NOT_DATE_ERROR),
]
# Per stored array: the valid sortBy value of the other document, the array, the unit and
# the error code.
STORED_ARRAYS: list[tuple[str, Any, list[Any], Optional[str], int]] = [
    ("one_int_array", 1, [2], None, RANGE_SORTBY_NOT_NUMERIC_ERROR),
    ("empty_array", 1, [], None, RANGE_SORTBY_NOT_NUMERIC_ERROR),
    ("int_and_string_array", 1, [3, "x"], None, RANGE_SORTBY_NOT_NUMERIC_ERROR),
    (
        "one_date_array",
        datetime(2024, 1, 1, tzinfo=timezone.utc),
        [datetime(2024, 1, 2, tzinfo=timezone.utc)],
        "day",
        TIME_RANGE_SORTBY_NOT_DATE_ERROR,
    ),
]


def _stored_array_docs(valid: Any, array: list[Any], array_first: bool) -> list[dict[str, Any]]:
    docs = [{"_id": 1, "key": valid, "value": 1}, {"_id": 2, "key": array, "value": 1}]
    return docs[::-1] if array_first else docs


@dataclass(frozen=True)
class PathTest(BaseTestCase):
    """Documents, the sortBy path, the range bounds and the unit."""

    docs: list = field(default_factory=list)
    path: str = "key"
    bounds: list = field(default_factory=list)
    unit: Optional[str] = None


PATH_TESTS: list[PathTest] = [
    # Property [Dotted Path Through Subdocuments]: the path gives the number at its end.
    PathTest(
        "dotted_through_subdocuments_minus1_to_0",
        docs=[{"_id": 1, "a": {"b": 1}, "value": 1}, {"_id": 2, "a": {"b": 2}, "value": 2}],
        path="a.b",
        bounds=[-1, 0],
        expected=[{"_id": 1, "result": 1}, {"_id": 2, "result": 3}],
        msg="a dotted path through subdocuments gives a number",
    ),
    # Property [Dotted Path Through An Array]: the path gives an array value.
    *[
        PathTest(
            f"dotted_through_array_{frame}",
            docs=[{"_id": 1, "a": [{"b": 1}], "value": 1}],
            path="a.b",
            bounds=bounds,
            error_code=RANGE_SORTBY_NOT_NUMERIC_ERROR,
            msg="a dotted path through an array is rejected by a numeric range window",
        )
        for frame, bounds in DOTTED_ARRAY_FRAMES.items()
    ],
    PathTest(
        "time_dotted_through_array_minus1_to_0",
        docs=[{"_id": 1, "a": [{"b": DATE}], "value": 1}],
        path="a.b",
        bounds=[-1, 0],
        unit="minute",
        error_code=TIME_RANGE_SORTBY_NOT_DATE_ERROR,
        msg="a dotted path through an array to a date is rejected by a time range window",
    ),
    # Property [Array Index Miss]: an index path that hits no element gives an array value.
    *[
        PathTest(
            f"{name}_{window}",
            docs=[{"_id": 1, "value": 1, **doc}],
            path=path,
            bounds=bounds,
            unit=unit,
            error_code=code,
            msg=f"the array index path {path} is rejected by a {window} window",
        )
        for name, path, doc in INDEX_MISSES
        for window, unit, bounds, code in INDEX_MISS_WINDOWS
    ],
    # Property [Array Index Hit]: an index path that hits an element gives an array value too.
    PathTest(
        "index_hit_0_to_0",
        docs=[{"_id": i, "a": [i], "value": 1} for i in [1, 2, 3]],
        path="a.0",
        bounds=[0, 0],
        error_code=RANGE_SORTBY_NOT_NUMERIC_ERROR,
        msg="an array index path that hits an element is rejected by a numeric range window",
    ),
    # Property [Stored Array]: an array is rejected wherever its document is inserted.
    *[
        PathTest(
            f"{name}_{position}_{frame}",
            docs=_stored_array_docs(valid, array, position == "array_first"),
            bounds=bounds,
            unit=unit,
            error_code=code,
            msg=f"a stored {name} sortBy ({position}) is rejected in range {bounds}",
        )
        for name, valid, array, unit, code in STORED_ARRAYS
        for position in ["array_first", "array_last"]
        for frame, bounds in NO_OFFSET_FRAMES.items()
    ],
]


@pytest.mark.parametrize("test", pytest_params(PATH_TESTS))
def test_range_sortby_paths(collection, test):
    """Test a range window over a sortBy path's value."""
    window = {"range": test.bounds}
    if test.unit is not None:
        window["unit"] = test.unit
    result = run_window_operator(
        collection,
        "$sum",
        test.docs,
        window=window,
        sort_by={test.path: 1},
        partition_by=None,
        extra_stages=[{"$sort": {"_id": 1}}, {"$project": {"result": 1}}],
    )
    assertResult(result, expected=test.expected, error_code=test.error_code, msg=test.msg)
