"""Tests for filter shapes on a single-field index.

Covers `$type` lists, `$in` with more than ten values, several comparisons on one
field (two lower bounds, two upper bounds, empty and inverted ranges, bounds of
different types, repeated equalities) and an `$or` branch over two indexed
fields, with and without a hint on the index.
"""

from dataclasses import dataclass, replace
from typing import Any, Optional

import pytest

from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import TYPE_MISMATCH_ERROR
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_case import BaseTestCase
from documentdb_tests.framework.test_constants import DOUBLE_TWO_AND_HALF

pytestmark = pytest.mark.index

_INDEX_NAME = "v_1"
_STRINGS = ["d", "k", "p", "t"]
_DOCS = (
    [{"_id": i, "v": i, "w": i % 5} for i in range(40)]
    + [{"_id": 100 + i, "v": s, "w": i} for i, s in enumerate(_STRINGS)]
    + [
        {"_id": 200, "v": DOUBLE_TWO_AND_HALF, "w": 0},
        {"_id": 201, "v": None, "w": 1},
        {"_id": 202, "w": 2},
    ]
)


@dataclass(frozen=True)
class BoundShapeCase(BaseTestCase):
    """A find filter on the single-field index, optionally hinted."""

    filter: Optional[dict[str, Any]] = None
    hint: Optional[str] = None


def _ids(*values: int) -> list[dict[str, int]]:
    return [{"_id": v} for v in values]


def _with_hint(cases: list[BoundShapeCase]) -> list[BoundShapeCase]:
    """Each case as written and again hinted to the index on v."""
    return [
        c for case in cases for c in (case, replace(case, id=f"{case.id}_hinted", hint=_INDEX_NAME))
    ]


_STRING_IDS = (100, 101, 102, 103)

# Property [Type List Bounds]: a $type list on an indexed field matches every listed type.
TYPE_LIST_TESTS: list[BoundShapeCase] = [
    BoundShapeCase(
        "type_list",
        filter={"v": {"$type": ["int", "string"]}},
        expected=_ids(*range(40), *_STRING_IDS),
        msg="Should match values of either listed type and no other type",
    ),
    BoundShapeCase(
        "type_list_name_and_code",
        filter={"v": {"$type": ["string", 1]}},
        expected=_ids(*_STRING_IDS, 200),
        msg="Should match a type named by alias and a type named by numeric code",
    ),
    BoundShapeCase(
        "type_list_duplicate_entries",
        filter={"v": {"$type": ["string", "string", 2, "double"]}},
        expected=_ids(*_STRING_IDS, 200),
        msg="Should accept repeated entries and match each listed type once",
    ),
    BoundShapeCase(
        "type_list_invalid_entry_rejected",
        filter={"v": {"$type": ["string", None]}},
        error_code=TYPE_MISMATCH_ERROR,
        msg="Should reject a type list entry that is neither a string nor a number with error 14",
    ),
]

# Property [Long Set Membership]: $in with more than ten values on an indexed
# field matches each value.
LONG_SET_TESTS: list[BoundShapeCase] = [
    BoundShapeCase(
        "in_more_than_ten_values",
        filter={"v": {"$in": list(range(0, 24, 2))}},
        expected=_ids(*range(0, 24, 2)),
        msg="Should match every one of twelve listed values",
    ),
]

# Property [Bound Merging]: several comparisons on one field act as their intersection.
BOUND_MERGING_TESTS: list[BoundShapeCase] = [
    BoundShapeCase(
        "two_lower_bounds_tighter_second",
        filter={"v": {"$gt": 5, "$gte": 20}},
        expected=_ids(*range(20, 40)),
        msg="Should apply the tighter of two lower bounds when it comes second",
    ),
    BoundShapeCase(
        "two_lower_bounds_tighter_first",
        filter={"v": {"$gte": 20, "$gt": 5}},
        expected=_ids(*range(20, 40)),
        msg="Should apply the tighter of two lower bounds when it comes first",
    ),
    BoundShapeCase(
        "two_upper_bounds_tighter_second",
        filter={"v": {"$lt": 30, "$lte": 10}},
        expected=_ids(*range(11), 200),
        msg="Should apply the tighter of two upper bounds when it comes second",
    ),
    BoundShapeCase(
        "two_upper_bounds_tighter_first",
        filter={"v": {"$lte": 10, "$lt": 30}},
        expected=_ids(*range(11), 200),
        msg="Should apply the tighter of two upper bounds when it comes first",
    ),
    BoundShapeCase(
        "tight_empty_range",
        filter={"v": {"$gt": 10, "$lt": 11}},
        expected=[],
        msg="Should return no documents for a range that holds no stored value",
    ),
    BoundShapeCase(
        "inverted_range",
        filter={"v": {"$gt": 30, "$lt": 5}},
        expected=[],
        msg="Should return no documents when the lower bound is above the upper bound",
    ),
    BoundShapeCase(
        "mixed_type_bounds",
        filter={"v": {"$gt": 5, "$lt": "m"}},
        expected=[],
        msg="Should bracket each bound by its own type so no value satisfies both",
    ),
    BoundShapeCase(
        "string_range",
        filter={"v": {"$gte": "e", "$lt": "q"}},
        expected=_ids(101, 102),
        msg="Should match the strings between two string bounds",
    ),
    BoundShapeCase(
        "duplicate_equality_same_value",
        filter={"$and": [{"v": 7}, {"v": 7}]},
        expected=_ids(7),
        msg="Should match the value when the same equality is given twice",
    ),
    BoundShapeCase(
        "duplicate_equality_different_values",
        filter={"$and": [{"v": 7}, {"v": 8}]},
        expected=[],
        msg="Should return no documents for two different equalities on one field",
    ),
]

# Property [Or Branches]: an $or whose branch combines two indexed fields returns
# the union of its branches.
OR_BRANCH_TESTS: list[BoundShapeCase] = [
    BoundShapeCase(
        "or_with_two_field_branch",
        filter={"$or": [{"v": 3}, {"v": {"$gte": 30}, "w": {"$lt": 2}}]},
        expected=_ids(3, 30, 31, 35, 36),
        msg="Should return the union of an equality branch and a two-field branch",
    ),
    BoundShapeCase(
        "or_with_nested_or_branch",
        filter={"$or": [{"v": 3}, {"w": 1, "$or": [{"v": 31}, {"v": 32}, {"v": 36}]}]},
        expected=_ids(3, 31, 36),
        msg="Should return the union of an equality branch and a branch holding its own $or",
    ),
]

ALL_TESTS = _with_hint(TYPE_LIST_TESTS + LONG_SET_TESTS + BOUND_MERGING_TESTS + OR_BRANCH_TESTS)


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_single_bound_shapes(collection, test):
    """Test filter shapes on a single-field index."""
    collection.insert_many(_DOCS)
    collection.create_index("v", name=_INDEX_NAME)
    collection.create_index("w")
    cmd: dict[str, Any] = {
        "find": collection.name,
        "filter": test.filter,
        "projection": {"_id": 1},
        "sort": {"_id": 1},
    }
    if test.hint:
        cmd["hint"] = test.hint
    result = execute_command(collection, cmd)
    assertResult(result, expected=test.expected, error_code=test.error_code, msg=test.msg)
