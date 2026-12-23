"""
$firstN results.

Tests $firstN results, grouped by property: N Integral Types, N Count Bounds, Expression
Types, Empty and Null Elements, Ordering, Ties and BSON Type Ordering.
"""

import pytest
from bson import Binary, Decimal128, Int64, MaxKey, MinKey, Regex

from documentdb_tests.compatibility.tests.core.operator.expressions.utils.expression_test_case import (  # noqa: E501
    ExpressionTestCase,
)
from documentdb_tests.compatibility.tests.core.operator.expressions.utils.utils import (
    assert_expression_result,
    execute_expression_with_insert,
)
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_constants import (
    DATE_Y2K,
    DOUBLE_MAX_FITTING_INT64,
    FLOAT_INFINITY,
    FLOAT_NEGATIVE_INFINITY,
    INT32_OVERFLOW,
    OID_EPOCH,
    TS_EPOCH,
)

# Property [N Integral Types]: n accepts every numeric type that carries an integral value.
FIRSTN_N_INTEGRAL_TYPES_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "n_double_integral",
        expression={"$firstN": {"n": 2.0, "input": [8, 6, 7]}},
        expected=[8, 6],
        msg="Should return the array [8, 6] for a whole-number double n",
    ),
    ExpressionTestCase(
        "n_long",
        expression={"$firstN": {"n": Int64(2), "input": [8, 6, 7]}},
        expected=[8, 6],
        msg="Should return the array [8, 6] for a long n",
    ),
    ExpressionTestCase(
        "n_decimal128_integral",
        expression={"$firstN": {"n": Decimal128("2"), "input": [8, 6, 7]}},
        expected=[8, 6],
        msg="Should return the array [8, 6] for an integral Decimal128 n",
    ),
    ExpressionTestCase(
        "n_decimal128_trailing_zero",
        expression={"$firstN": {"n": Decimal128("2.0"), "input": [8, 6, 7]}},
        expected=[8, 6],
        msg=(
            "Should return the array [8, 6] for an integral Decimal128 n written with a trailing "
            "zero"
        ),
    ),
]

# Property [N Count Bounds]: n at the smallest count, equal to and larger than the input, across the
# 32-bit limit and just inside the 64-bit range.
FIRSTN_N_COUNT_BOUNDS_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "n_one",
        expression={"$firstN": {"n": 1, "input": [8, 6, 7]}},
        expected=[8],
        msg="Should return the array [8] for n of 1",
    ),
    ExpressionTestCase(
        "n_larger_than_input",
        expression={"$firstN": {"n": 10, "input": [8, 6, 7]}},
        expected=[8, 6, 7],
        msg="Should return the array [8, 6, 7] for an n larger than the input",
    ),
    ExpressionTestCase(
        "n_double_max_fitting_int64",
        expression={"$firstN": {"n": DOUBLE_MAX_FITTING_INT64, "input": [8, 6, 7]}},
        expected=[8, 6, 7],
        msg="Should return the array [8, 6, 7] for the largest double n inside the 64-bit range",
    ),
    ExpressionTestCase(
        "n_equal_to_input_size",
        expression={"$firstN": {"n": 3, "input": [8, 6, 7]}},
        expected=[8, 6, 7],
        msg="Should return the array [8, 6, 7] for an n equal to the input size",
    ),
    ExpressionTestCase(
        "n_long_above_int32",
        expression={"$firstN": {"n": Int64(INT32_OVERFLOW), "input": [8, 6, 7]}},
        expected=[8, 6, 7],
        msg="Should return the array [8, 6, 7] for a long n just above the 32-bit range",
    ),
    ExpressionTestCase(
        "n_double_above_int32",
        expression={"$firstN": {"n": float(INT32_OVERFLOW), "input": [8, 6, 7]}},
        expected=[8, 6, 7],
        msg="Should return the array [8, 6, 7] for a whole double n just above the 32-bit range",
    ),
    ExpressionTestCase(
        "input_single_element",
        expression={"$firstN": {"n": 1, "input": [5]}},
        expected=[5],
        msg="Should return the array [5] for n of 1 over a one-element input",
    ),
]

# Property [Expression Types]: n and input given as an expression operator, an array expression or a
# composite path.
FIRSTN_EXPRESSION_TYPES_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "n_expression_operator",
        expression={"$firstN": {"n": {"$add": [1, 1]}, "input": [8, 6, 7]}},
        expected=[8, 6],
        msg="Should return the array [8, 6] for an n given as an expression",
    ),
    ExpressionTestCase(
        "input_array_expression",
        expression={"$firstN": {"n": 3, "input": ["$x", "$nope", "$y"]}},
        doc={"x": 5, "y": 7},
        expected=[5, None, 7],
        msg=(
            "Should return the array [5, null, 7] for an input array expression with a missing "
            "element"
        ),
    ),
    ExpressionTestCase(
        "input_composite_path",
        expression={"$firstN": {"n": 2, "input": "$a.b"}},
        doc={"a": [{"b": 4}, {"c": 1}, {"b": 2}, {"b": 9}]},
        expected=[4, 2],
        msg="Should return the array [4, 2] for an input from a composite path",
    ),
    ExpressionTestCase(
        "n_field",
        expression={"$firstN": {"n": "$k", "input": [8, 6, 7]}},
        doc={"k": 2},
        expected=[8, 6],
        msg="Should return the array [8, 6] for an n of 2 read from a field",
    ),
    ExpressionTestCase(
        "input_expression_operator",
        expression={"$firstN": {"n": 2, "input": {"$concatArrays": [[4, 1], [3]]}}},
        expected=[4, 1],
        msg="Should return the array [4, 1] for an input built by an expression operator",
    ),
    ExpressionTestCase(
        "input_array_index_path",
        expression={"$firstN": {"n": 1, "input": "$a.0"}},
        doc={"a": [[5, 6], [7]]},
        expected=[],
        msg=(
            "Should return an empty array for an input path with a numeric component over nested "
            "arrays"
        ),
    ),
    ExpressionTestCase(
        "input_array_index_path_nested_field_over_array",
        expression={"$firstN": {"n": 2, "input": "$a.0.b"}},
        doc={"a": [{"b": [8, 6, 7]}]},
        expected=[],
        msg=(
            "Should return an empty array for an input path with a numeric component followed by "
            "a field name over an array of objects"
        ),
    ),
    ExpressionTestCase(
        "input_array_index_path_nested_field_over_object",
        expression={"$firstN": {"n": 2, "input": "$a.0.b"}},
        doc={"a": {"0": {"b": [8, 6, 7]}}},
        expected=[8, 6],
        msg=(
            "Should return the array [8, 6] for an input path whose numeric component names a "
            "field of an object"
        ),
    ),
]

# Property [Empty and Null Elements]: an empty input array and null elements in the input.
FIRSTN_EMPTY_AND_NULL_ELEMENTS_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "input_empty",
        expression={"$firstN": {"n": 2, "input": []}},
        expected=[],
        msg="Should return an empty array for an empty input array",
    ),
    ExpressionTestCase(
        "input_null_elements",
        expression={"$firstN": {"n": 2, "input": [None, 3, None, 1]}},
        expected=[None, 3],
        msg="Should return the array [null, 3] for an input with null elements",
    ),
    ExpressionTestCase(
        "input_only_nulls",
        expression={"$firstN": {"n": 2, "input": [None, None]}},
        expected=[None, None],
        msg="Should return the array [null, null] for an input of only nulls",
    ),
    ExpressionTestCase(
        "input_empty_field",
        expression={"$firstN": {"n": 2, "input": "$v"}},
        doc={"v": []},
        expected=[],
        msg="Should return an empty array for an empty input array from a field",
    ),
]

# Property [Ordering]: the order of the returned elements, including duplicates.
FIRSTN_ORDERING_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "duplicates",
        expression={"$firstN": {"n": 3, "input": [2, 5, 5, 1, 2]}},
        expected=[2, 5, 5],
        msg="Should return the array [2, 5, 5] for an input with duplicate values",
    ),
    ExpressionTestCase(
        "unsorted_partial",
        expression={"$firstN": {"n": 3, "input": [4, 9, 1, 7, 3]}},
        expected=[4, 9, 1],
        msg="Should return the array [4, 9, 1] for part of an unsorted input",
    ),
]

# Property [Numeric Elements]: infinities and Decimal128 values in a stored array are returned
# unchanged.
FIRSTN_NUMERIC_ELEMENTS_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "non_finite_and_decimal128_elements",
        expression={"$firstN": {"n": 5, "input": "$a"}},
        doc={"a": [FLOAT_INFINITY, FLOAT_NEGATIVE_INFINITY, Decimal128("42.5"), 0, -5]},
        expected=[FLOAT_INFINITY, FLOAT_NEGATIVE_INFINITY, Decimal128("42.5"), 0, -5],
        msg=(
            "Should return the input unchanged for a stored array holding both infinities, a "
            "Decimal128 and ints"
        ),
    ),
]

# Property [Ties]: equal values of different numeric types keep their input order.
FIRSTN_TIES_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "ties_numeric_types",
        expression={"$firstN": {"n": 2, "input": [Int64(1), 1.0, 1, Decimal128("1")]}},
        expected=[Int64(1), 1.0],
        msg="Should return the array [1, 1.0] for equal values of four numeric types",
    ),
]

# Property [BSON Type Ordering]: elements of different BSON types in one input.
FIRSTN_BSON_TYPE_ORDERING_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "mixed_bson_types",
        expression={
            "$firstN": {
                "n": 20,
                "input": [
                    1,
                    "a",
                    {"k": 1},
                    [1],
                    True,
                    None,
                    DATE_Y2K,
                    OID_EPOCH,
                    MinKey(),
                    MaxKey(),
                    Binary(b"\x01"),
                    Regex("ab"),
                    TS_EPOCH,
                ],
            }
        },
        expected=[
            1,
            "a",
            {"k": 1},
            [1],
            True,
            None,
            DATE_Y2K,
            OID_EPOCH,
            MinKey(),
            MaxKey(),
            b"\x01",
            Regex("ab"),
            TS_EPOCH,
        ],
        msg=(
            "Should return an array of 13 elements for an input holding one value of each of "
            "thirteen BSON types, MinKey and MaxKey included"
        ),
    ),
]

FIRSTN_BASIC_TESTS = (
    FIRSTN_N_INTEGRAL_TYPES_BASIC_TESTS
    + FIRSTN_N_COUNT_BOUNDS_BASIC_TESTS
    + FIRSTN_EXPRESSION_TYPES_BASIC_TESTS
    + FIRSTN_EMPTY_AND_NULL_ELEMENTS_BASIC_TESTS
    + FIRSTN_ORDERING_BASIC_TESTS
    + FIRSTN_TIES_BASIC_TESTS
    + FIRSTN_NUMERIC_ELEMENTS_BASIC_TESTS
    + FIRSTN_BSON_TYPE_ORDERING_BASIC_TESTS
)


@pytest.mark.parametrize("test", pytest_params(FIRSTN_BASIC_TESTS))
def test_firstN_basic(collection, test):
    """Test $firstN results for literal and field-path arguments."""
    result = execute_expression_with_insert(collection, test.expression, test.doc)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
