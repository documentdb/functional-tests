"""
Input order tests for $sortArray expression.

Tests that arrays of 64 or more elements are fully sorted whatever order their
sorted parts arrive in: two parts interleaved one element at a time or in
blocks, a long part followed by a short one and the reverse, three parts of
unequal length, parts sorted opposite to the requested direction, and many
repeated values.
"""

import pytest

from documentdb_tests.compatibility.tests.core.operator.expressions.utils.expression_test_case import (  # noqa: E501
    ExpressionTestCase,
)
from documentdb_tests.compatibility.tests.core.operator.expressions.utils.utils import (
    assert_expression_result,
    execute_expression_with_insert,
)
from documentdb_tests.framework.parametrize import pytest_params


def _parts(first_run: int, second_run: int, first_len: int, second_len: int, second_first: int):
    """Deal 0, 1, 2, ... in turns to two lists; return both joined, each ascending."""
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
    return parts[0] + parts[1]


_THREE_PARTS = list(range(0, 120, 3)) + list(range(1, 193, 3)) + list(range(2, 98, 3))
_DESCENDING_HALVES = list(range(79, -1, -2)) + list(range(78, -1, -2))

# Property [Input order of long arrays]: an array of 64 or more elements is
# fully sorted whatever order its parts arrive in.
INPUT_ORDER_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        id="interleaved_one_by_one",
        expression={"$sortArray": {"input": "$arr", "sortBy": 1}},
        doc={"arr": _parts(1, 1, 40, 40, 0)},
        expected=list(range(80)),
        msg="Should sort two halves interleaved one element at a time ascending",
    ),
    ExpressionTestCase(
        id="interleaved_blocks",
        expression={"$sortArray": {"input": "$arr", "sortBy": -1}},
        doc={"arr": _parts(8, 9, 64, 64, 1)},
        expected=list(range(127, -1, -1)),
        msg="Should sort two halves interleaved in blocks descending",
    ),
    ExpressionTestCase(
        id="big_part_then_small_part",
        expression={"$sortArray": {"input": "$arr", "sortBy": 1}},
        doc={"arr": _parts(2, 1, 64, 32, 0)},
        expected=list(range(96)),
        msg="Should sort a long sorted part followed by a short one ascending",
    ),
    ExpressionTestCase(
        id="small_part_then_big_part",
        expression={"$sortArray": {"input": "$arr", "sortBy": 1}},
        doc={"arr": _parts(1, 2, 32, 64, 0)},
        expected=list(range(96)),
        msg="Should sort a short sorted part followed by a long one ascending",
    ),
    ExpressionTestCase(
        id="three_unequal_parts",
        expression={"$sortArray": {"input": "$arr", "sortBy": -1}},
        doc={"arr": _THREE_PARTS},
        expected=sorted(_THREE_PARTS, reverse=True),
        msg="Should sort three sorted parts of unequal length descending",
    ),
    ExpressionTestCase(
        id="descending_parts",
        expression={"$sortArray": {"input": "$arr", "sortBy": 1}},
        doc={"arr": _DESCENDING_HALVES},
        expected=list(range(80)),
        msg="Should sort ascending two parts that are each sorted descending",
    ),
    ExpressionTestCase(
        id="repeated_values",
        expression={"$sortArray": {"input": "$arr", "sortBy": 1}},
        doc={"arr": [i % 5 for i in range(100)]},
        expected=[0] * 20 + [1] * 20 + [2] * 20 + [3] * 20 + [4] * 20,
        msg="Should sort an array of 100 elements with five repeated values ascending",
    ),
]


@pytest.mark.parametrize("test", pytest_params(INPUT_ORDER_TESTS))
def test_sortArray_input_order(collection, test):
    """Test $sortArray on long arrays in each input order."""
    result = execute_expression_with_insert(collection, test.expression, test.doc)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
