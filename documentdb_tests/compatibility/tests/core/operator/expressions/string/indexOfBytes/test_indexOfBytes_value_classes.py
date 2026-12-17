"""
$indexOfBytes results.

Tests $indexOfBytes results, grouped by property: Multi-Byte Boundaries.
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

# Property [Multi-Byte Boundaries]: an index inside a multi-byte character is rounded to a character
# boundary.
INDEXOFBYTES_MULTI_BYTE_BOUNDARIES_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "start_inside_two_byte_char",
        expression={"$indexOfBytes": ["café", "é", 4]},
        expected=-1,
        msg="Should return -1 for a start index inside a two-byte character",
    ),
    ExpressionTestCase(
        "start_at_two_byte_char",
        expression={"$indexOfBytes": ["café", "é", 3]},
        expected=3,
        msg="Should return 3 for a start index at the start of a two-byte character",
    ),
    ExpressionTestCase(
        "end_inside_two_byte_char",
        expression={"$indexOfBytes": ["café", "é", 0, 4]},
        expected=-1,
        msg="Should return -1 for an end index inside a two-byte character",
    ),
    ExpressionTestCase(
        "end_before_two_byte_char",
        expression={"$indexOfBytes": ["café", "é", 0, 3]},
        expected=-1,
        msg="Should return -1 for an end index at the start of a two-byte character",
    ),
    ExpressionTestCase(
        "start_and_end_inside_two_byte_char",
        expression={"$indexOfBytes": ["café", "é", 1, 4]},
        expected=-1,
        msg=(
            "Should return -1 for a start index at an ASCII byte and an end index inside a two-"
            "byte character"
        ),
    ),
    ExpressionTestCase(
        "start_inside_three_byte_char",
        expression={"$indexOfBytes": ["日本語", "本", 2]},
        expected=3,
        msg="Should return 3 for a start index inside a three-byte character",
    ),
    ExpressionTestCase(
        "start_after_first_three_byte_char",
        expression={"$indexOfBytes": ["日本語", "本", 1]},
        expected=3,
        msg="Should return 3 for a start index inside the first three-byte character",
    ),
    ExpressionTestCase(
        "end_inside_three_byte_char",
        expression={"$indexOfBytes": ["日本語", "本", 0, 5]},
        expected=-1,
        msg="Should return -1 for an end index inside a three-byte character",
    ),
    ExpressionTestCase(
        "start_and_end_inside_three_byte_chars",
        expression={"$indexOfBytes": ["日本語", "語", 4, 7]},
        expected=-1,
        msg="Should return -1 for start and end indexes inside three-byte characters",
    ),
    ExpressionTestCase(
        "empty_search_at_end_inside_char",
        expression={"$indexOfBytes": ["café", "", 4]},
        expected=4,
        msg=(
            "Should return 4 for an empty search string with a start index inside a two-byte "
            "character"
        ),
    ),
]

INDEXOFBYTES_BASIC_TESTS = INDEXOFBYTES_MULTI_BYTE_BOUNDARIES_BASIC_TESTS


@pytest.mark.parametrize("test", pytest_params(INDEXOFBYTES_BASIC_TESTS))
def test_indexOfBytes_basic(collection, test):
    """Test $indexOfBytes results for literal and field-path arguments."""
    result = execute_expression_with_insert(collection, test.expression, test.doc)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
