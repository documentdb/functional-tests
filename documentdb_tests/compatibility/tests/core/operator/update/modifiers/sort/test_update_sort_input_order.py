"""Tests for $sort update modifier input order.

Covers: $push with $each and $sort fully sorts the stored array plus the pushed
values when they make 64 or more elements, whatever order the sorted parts
arrive in: interleaved one at a time or in blocks, a long part then a short one
and the reverse, three parts of unequal length, parts sorted opposite to the
requested direction, and many repeated values.
"""

import pytest

from documentdb_tests.compatibility.tests.core.operator.update.utils.update_test_case import (
    UpdateTestCase,
)
from documentdb_tests.framework.assertions import assertSuccess
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params


def _parts(first_run: int, second_run: int, first_len: int, second_len: int, second_first: int):
    """Deal 0, 1, 2, ... in turns to two lists; return both, each ascending."""
    parts: list[list[int]] = [[], []]
    lengths = (first_len, second_len)
    runs = (first_run, second_run)
    turn = second_first
    value = 0
    while len(parts[0]) < first_len or len(parts[1]) < second_len:
        if len(parts[turn]) < lengths[turn]:
            count = min(runs[turn], lengths[turn] - len(parts[turn]))
            parts[turn] += range(value, value + count)
            value += count
        turn ^= 1
    return parts


def _push(stored, pushed, direction):
    """Keyword arguments for a case that pushes `pushed` onto `stored` and sorts."""
    return {
        "setup_docs": [{"_id": 1, "arr": stored}],
        "query": {"_id": 1},
        "update": {"$push": {"arr": {"$each": pushed, "$sort": direction}}},
    }


_ONE_BY_ONE = _parts(1, 1, 40, 40, 0)
_BLOCKS = _parts(2, 9, 32, 32, 1)
_LONG_SHORT = _parts(2, 1, 64, 32, 0)
_SHORT_LONG = _parts(1, 2, 32, 64, 0)
_THREE_PARTS = list(range(0, 120, 3)) + list(range(1, 193, 3)) + list(range(2, 98, 3))
_REPEATED = [i % 5 for i in range(100)]

# Property [Input order of long arrays]: $push with $each and $sort fully sorts
# the stored array plus the pushed values when they make 64 or more elements.
INPUT_ORDER_TESTS: list[UpdateTestCase] = [
    UpdateTestCase(
        id="interleaved_one_by_one",
        **_push(_ONE_BY_ONE[0], _ONE_BY_ONE[1], -1),
        expected=[{"_id": 1, "arr": list(range(79, -1, -1))}],
        msg="Should sort two halves interleaved one element at a time descending",
    ),
    UpdateTestCase(
        id="interleaved_blocks",
        **_push(_BLOCKS[0], _BLOCKS[1], -1),
        expected=[{"_id": 1, "arr": list(range(63, -1, -1))}],
        msg="Should sort two halves interleaved in blocks descending",
    ),
    UpdateTestCase(
        id="big_part_then_small_part",
        **_push(_LONG_SHORT[0], _LONG_SHORT[1], -1),
        expected=[{"_id": 1, "arr": list(range(95, -1, -1))}],
        msg="Should sort a long stored part and a short pushed part descending",
    ),
    UpdateTestCase(
        id="small_part_then_big_part",
        **_push(_SHORT_LONG[0], _SHORT_LONG[1], -1),
        expected=[{"_id": 1, "arr": list(range(95, -1, -1))}],
        msg="Should sort a short stored part and a long pushed part descending",
    ),
    UpdateTestCase(
        id="three_unequal_parts",
        **_push(_THREE_PARTS[:40], _THREE_PARTS[40:], 1),
        expected=[{"_id": 1, "arr": sorted(_THREE_PARTS)}],
        msg="Should sort three sorted parts of unequal length ascending",
    ),
    UpdateTestCase(
        id="descending_parts",
        **_push(list(range(79, 0, -2)), list(range(78, -1, -2)), 1),
        expected=[{"_id": 1, "arr": list(range(80))}],
        msg="Should sort ascending a stored and a pushed part that are each sorted descending",
    ),
    UpdateTestCase(
        id="repeated_values",
        **_push(_REPEATED[:50], _REPEATED[50:], -1),
        expected=[{"_id": 1, "arr": [4] * 20 + [3] * 20 + [2] * 20 + [1] * 20 + [0] * 20}],
        msg="Should sort 100 elements with five repeated values descending",
    ),
]


@pytest.mark.parametrize("test_case", pytest_params(INPUT_ORDER_TESTS))
def test_update_sort_input_order(collection, test_case):
    """Test $sort modifier on long arrays in each input order."""
    collection.insert_many(test_case.setup_docs)
    execute_command(
        collection,
        {
            "update": collection.name,
            "updates": [{"q": test_case.query, "u": test_case.update}],
        },
    )
    result = execute_command(collection, {"find": collection.name, "filter": test_case.query})
    assertSuccess(result, test_case.expected, msg=test_case.msg)
