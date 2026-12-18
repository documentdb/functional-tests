"""Tests for queries on single-field indexes over unevenly distributed values.

Covers equality, `$in` and range filters on a field where one value is held by
most documents and the rest are distinct, a field with few distinct values, a
sort on an indexed prefix after a filter, and a small collection whose index was
created before its documents, with and without a hint on the index.
"""

from dataclasses import dataclass, replace
from typing import Any, Optional

import pytest

from documentdb_tests.framework.assertions import assertSuccess
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_case import BaseTestCase

pytestmark = pytest.mark.index

_DOMINANT = 5
_DOCS = [{"_id": i, "s": _DOMINANT if i < 900 else i, "t": i % 3} for i in range(1000)]


@dataclass(frozen=True)
class SkewedCase(BaseTestCase):
    """A count of matching documents on the skewed collection, optionally hinted."""

    filter: Optional[dict[str, Any]] = None
    index: str = "s_1"
    hint: Optional[str] = None


def _with_hint(cases: list[SkewedCase]) -> list[SkewedCase]:
    """Each case as written and again hinted to the index on the filtered field."""
    return [
        c for case in cases for c in (case, replace(case, id=f"{case.id}_hinted", hint=case.index))
    ]


def _count(n: int) -> list[dict[str, int]]:
    return [{"n": n}] if n else []


# Property [Value Distribution]: results on an indexed field do not depend on how
# its values are distributed.
VALUE_DISTRIBUTION_TESTS: list[SkewedCase] = _with_hint(
    [
        SkewedCase(
            "dominant_value",
            filter={"s": _DOMINANT},
            expected=_count(900),
            msg="Should count every document holding the value most documents hold",
        ),
        SkewedCase(
            "tail_value",
            filter={"s": 950},
            expected=_count(1),
            msg="Should count the one document holding a rare value",
        ),
        SkewedCase(
            "absent_value",
            filter={"s": 6},
            expected=_count(0),
            msg="Should count no documents for a value no document holds",
        ),
        SkewedCase(
            "array_value_led_by_dominant",
            filter={"s": [_DOMINANT, 950]},
            expected=_count(0),
            msg="Should match only an equal array, not documents holding its first element",
        ),
        SkewedCase(
            "in_dominant_and_tail",
            filter={"s": {"$in": [_DOMINANT, 950]}},
            expected=_count(901),
            msg="Should count documents holding either the common or the rare value",
        ),
        SkewedCase(
            "range_across_tail",
            filter={"s": {"$gt": _DOMINANT, "$lte": 920}},
            expected=_count(21),
            msg="Should count the rare values inside the range and exclude the common value",
        ),
        SkewedCase(
            "tail_empty_range",
            filter={"s": {"$gt": 950, "$lt": 951}},
            expected=_count(0),
            msg="Should count no documents for a range between two adjacent rare values",
        ),
        SkewedCase(
            "tail_narrow_inverted_range",
            filter={"s": {"$gt": 951, "$lt": 950}},
            expected=_count(0),
            msg="Should count no documents when a rare-value lower bound is just above the upper",
        ),
        SkewedCase(
            "tail_wider_inverted_range",
            filter={"s": {"$gt": 960, "$lt": 957}},
            expected=_count(0),
            msg="Should count no documents when the lower bound is a few values above the upper",
        ),
        SkewedCase(
            "absent_value_all_common",
            filter={"t": 7},
            index="t_1",
            expected=_count(0),
            msg="Should count no documents for a value outside a field of three common values",
        ),
        SkewedCase(
            "few_distinct_value",
            filter={"t": 1},
            index="t_1",
            expected=_count(333),
            msg="Should count every document holding one of three values",
        ),
    ]
)


def _insert_then_index(collection) -> None:
    collection.insert_many(_DOCS)
    collection.create_index("s")
    collection.create_index("t")


@pytest.mark.parametrize("test", pytest_params(VALUE_DISTRIBUTION_TESTS))
def test_single_skewed_values(collection, test):
    """Test filters on a field with one dominant value and a long tail."""
    _insert_then_index(collection)
    cmd: dict[str, Any] = {
        "aggregate": collection.name,
        "pipeline": [{"$match": test.filter}, {"$count": "n"}],
        "cursor": {},
    }
    if test.hint:
        cmd["hint"] = test.hint
    result = execute_command(collection, cmd)
    assertSuccess(result, test.expected, msg=test.msg)


_SORTED_TAIL = [{"_id": i, "s": i, "t": i % 3} for i in range(990, 1000)]


@pytest.mark.parametrize("hint", [None, "s_1"], ids=["unhinted", "hinted"])
def test_single_skewed_values_sort_prefix_after_filter(collection, hint):
    """Test a sort on the indexed field and a second field after a filter on the index."""
    _insert_then_index(collection)
    cmd: dict[str, Any] = {
        "find": collection.name,
        "filter": {"s": {"$gte": 990}},
        "projection": {"s": 1, "t": 1},
        "sort": {"s": 1, "t": 1},
    }
    if hint:
        cmd["hint"] = hint
    result = execute_command(collection, cmd)
    assertSuccess(
        result,
        _SORTED_TAIL,
        msg="Should return the filtered documents ordered by the indexed field, then the second",
    )


@pytest.mark.parametrize("hint", [None, "u_1"], ids=["unhinted", "hinted"])
def test_single_skewed_values_index_before_documents(collection, hint):
    """Test an equality on a small collection whose index was created before its documents."""
    collection.create_index("u")
    collection.insert_many([{"_id": i, "u": i % 6} for i in range(60)])
    cmd: dict[str, Any] = {
        "find": collection.name,
        "filter": {"u": 4},
        "projection": {"_id": 1},
        "sort": {"_id": 1},
    }
    if hint:
        cmd["hint"] = hint
    result = execute_command(collection, cmd)
    assertSuccess(
        result,
        [{"_id": i} for i in range(4, 60, 6)],
        msg="Should match the documents inserted after the index was created",
    )
