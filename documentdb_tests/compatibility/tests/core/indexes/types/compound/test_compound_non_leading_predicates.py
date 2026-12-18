"""Tests for set and negation predicates on a non-leading compound index field.

Covers `$in`, `$ne` and `$nin` on the second field of a compound index while the
leading field is bounded by a range, by an equality, or not at all, and a `$type`
list with the leading field bounded by a range, with and without a hint on the
compound index.
"""

from dataclasses import dataclass, replace
from typing import Any, Optional

import pytest

from documentdb_tests.framework.assertions import assertSuccess
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_case import BaseTestCase

pytestmark = pytest.mark.index

_INDEX_NAME = "x_1_y_1"
_DOCS = [{"_id": i, "x": i % 4, "y": i % 3} for i in range(24)]


@dataclass(frozen=True)
class NonLeadingCase(BaseTestCase):
    """A find filter on the compound index, optionally hinted."""

    filter: Optional[dict[str, Any]] = None
    hint: Optional[str] = None


def _ids(*values: int) -> list[dict[str, int]]:
    return [{"_id": v} for v in values]


def _with_hint(cases: list[NonLeadingCase]) -> list[NonLeadingCase]:
    """Each case as written and again hinted to the compound index."""
    return [
        c for case in cases for c in (case, replace(case, id=f"{case.id}_hinted", hint=_INDEX_NAME))
    ]


# Property [Predicate Placement]: a set or negation predicate on a non-leading
# compound-index field returns the same documents whatever bounds the leading field.
PREDICATE_PLACEMENT_TESTS: list[NonLeadingCase] = _with_hint(
    [
        NonLeadingCase(
            "range_leading_in_trailing",
            filter={"x": {"$gt": 1}, "y": {"$in": [0, 2]}},
            expected=_ids(2, 3, 6, 11, 14, 15, 18, 23),
            msg="Should match each listed trailing value within the leading range",
        ),
        NonLeadingCase(
            "range_leading_in_one_value",
            filter={"x": {"$gt": 1}, "y": {"$in": [1]}},
            expected=_ids(7, 10, 19, 22),
            msg="Should match the single listed trailing value within the leading range",
        ),
        NonLeadingCase(
            "range_leading_ne_trailing",
            filter={"x": {"$gte": 2}, "y": {"$ne": 1}},
            expected=_ids(2, 3, 6, 11, 14, 15, 18, 23),
            msg="Should exclude the trailing value within the leading range",
        ),
        NonLeadingCase(
            "range_leading_nin_trailing",
            filter={"x": {"$lt": 2}, "y": {"$nin": [0, 1]}},
            expected=_ids(5, 8, 17, 20),
            msg="Should exclude every listed trailing value within the leading range",
        ),
        NonLeadingCase(
            "range_leading_type_list_trailing",
            filter={"x": {"$gt": 1}, "y": {"$type": ["int", "double"]}},
            expected=_ids(2, 3, 6, 7, 10, 11, 14, 15, 18, 19, 22, 23),
            msg="Should match trailing values of any listed type within the leading range",
        ),
        NonLeadingCase(
            "absent_leading_in_trailing",
            filter={"y": {"$in": [0, 2]}},
            expected=_ids(0, 2, 3, 5, 6, 8, 9, 11, 12, 14, 15, 17, 18, 20, 21, 23),
            msg="Should match each listed trailing value with no leading predicate",
        ),
        NonLeadingCase(
            "absent_leading_ne_trailing",
            filter={"y": {"$ne": 0}},
            expected=_ids(1, 2, 4, 5, 7, 8, 10, 11, 13, 14, 16, 17, 19, 20, 22, 23),
            msg="Should exclude the trailing value with no leading predicate",
        ),
        NonLeadingCase(
            "absent_leading_nin_trailing",
            filter={"y": {"$nin": [2]}},
            expected=_ids(0, 1, 3, 4, 6, 7, 9, 10, 12, 13, 15, 16, 18, 19, 21, 22),
            msg="Should exclude the listed trailing value with no leading predicate",
        ),
        NonLeadingCase(
            "eq_leading_in_trailing",
            filter={"x": 3, "y": {"$in": [0, 1]}},
            expected=_ids(3, 7, 15, 19),
            msg="Should match each listed trailing value under the leading equality",
        ),
        NonLeadingCase(
            "eq_leading_nin_trailing",
            filter={"x": 3, "y": {"$nin": [0]}},
            expected=_ids(7, 11, 19, 23),
            msg="Should exclude the listed trailing value under the leading equality",
        ),
        NonLeadingCase(
            "eq_leading_ne_trailing",
            filter={"x": 3, "y": {"$ne": 2}},
            expected=_ids(3, 7, 15, 19),
            msg="Should exclude the trailing value under the leading equality",
        ),
    ]
)


@pytest.mark.parametrize("test", pytest_params(PREDICATE_PLACEMENT_TESTS))
def test_compound_non_leading_predicates(collection, test):
    """Test predicates on the second field of a compound index."""
    collection.insert_many(_DOCS)
    collection.create_index([("x", 1), ("y", 1)], name=_INDEX_NAME)
    cmd: dict[str, Any] = {
        "find": collection.name,
        "filter": test.filter,
        "projection": {"_id": 1},
        "sort": {"_id": 1},
    }
    if test.hint:
        cmd["hint"] = test.hint
    result = execute_command(collection, cmd)
    assertSuccess(result, test.expected, msg=test.msg)
