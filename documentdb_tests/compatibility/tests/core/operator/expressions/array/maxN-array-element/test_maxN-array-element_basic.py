"""
$maxN results.

Tests $maxN results, grouped by property: N Integral Types, N Count Bounds, Expression
Types, Empty and Null Elements, Ordering, Numeric Ordering, Ties, BSON Type Ordering and
Array Elements.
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
    DECIMAL128_NAN,
    DOUBLE_MAX_FITTING_INT64,
    FLOAT_INFINITY,
    FLOAT_NAN,
    FLOAT_NEGATIVE_INFINITY,
    INT32_OVERFLOW,
    OID_EPOCH,
    TS_EPOCH,
)

# Property [N Integral Types]: n accepts every numeric type that carries an integral value.
MAXN_N_INTEGRAL_TYPES_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "n_double_integral",
        expression={"$maxN": {"n": 2.0, "input": [8, 6, 7]}},
        expected=[8, 7],
        msg="Should return the array [8, 7] for a whole-number double n",
    ),
    ExpressionTestCase(
        "n_long",
        expression={"$maxN": {"n": Int64(2), "input": [8, 6, 7]}},
        expected=[8, 7],
        msg="Should return the array [8, 7] for a long n",
    ),
    ExpressionTestCase(
        "n_decimal128_integral",
        expression={"$maxN": {"n": Decimal128("2"), "input": [8, 6, 7]}},
        expected=[8, 7],
        msg="Should return the array [8, 7] for an integral Decimal128 n",
    ),
    ExpressionTestCase(
        "n_decimal128_trailing_zero",
        expression={"$maxN": {"n": Decimal128("2.0"), "input": [8, 6, 7]}},
        expected=[8, 7],
        msg=(
            "Should return the array [8, 7] for an integral Decimal128 n written with a trailing "
            "zero"
        ),
    ),
]

# Property [N Count Bounds]: n at the smallest count, equal to and larger than the input, across the
# 32-bit limit and just inside the 64-bit range.
MAXN_N_COUNT_BOUNDS_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "n_one",
        expression={"$maxN": {"n": 1, "input": [8, 6, 7]}},
        expected=[8],
        msg="Should return the array [8] for n of 1",
    ),
    ExpressionTestCase(
        "n_larger_than_input",
        expression={"$maxN": {"n": 10, "input": [8, 6, 7]}},
        expected=[8, 7, 6],
        msg="Should return the array [8, 7, 6] for an n larger than the input",
    ),
    ExpressionTestCase(
        "n_double_max_fitting_int64",
        expression={"$maxN": {"n": DOUBLE_MAX_FITTING_INT64, "input": [8, 6, 7]}},
        expected=[8, 7, 6],
        msg="Should return the array [8, 7, 6] for the largest double n inside the 64-bit range",
    ),
    ExpressionTestCase(
        "n_equal_to_input_size",
        expression={"$maxN": {"n": 3, "input": [8, 6, 7]}},
        expected=[8, 7, 6],
        msg="Should return the array [8, 7, 6] for an n equal to the input size",
    ),
    ExpressionTestCase(
        "n_long_above_int32",
        expression={"$maxN": {"n": Int64(INT32_OVERFLOW), "input": [8, 6, 7]}},
        expected=[8, 7, 6],
        msg="Should return the array [8, 7, 6] for a long n just above the 32-bit range",
    ),
    ExpressionTestCase(
        "n_double_above_int32",
        expression={"$maxN": {"n": float(INT32_OVERFLOW), "input": [8, 6, 7]}},
        expected=[8, 7, 6],
        msg="Should return the array [8, 7, 6] for a whole double n just above the 32-bit range",
    ),
    ExpressionTestCase(
        "input_single_element",
        expression={"$maxN": {"n": 1, "input": [5]}},
        expected=[5],
        msg="Should return the array [5] for n of 1 over a one-element input",
    ),
]

# Property [Expression Types]: n and input given as an expression operator, an array expression or a
# composite path.
MAXN_EXPRESSION_TYPES_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "n_expression_operator",
        expression={"$maxN": {"n": {"$add": [1, 1]}, "input": [8, 6, 7]}},
        expected=[8, 7],
        msg="Should return the array [8, 7] for an n given as an expression",
    ),
    ExpressionTestCase(
        "input_array_expression",
        expression={"$maxN": {"n": 3, "input": ["$x", "$nope", "$y"]}},
        doc={"x": 5, "y": 7},
        expected=[7, 5],
        msg="Should return the array [7, 5] for an input array expression with a missing element",
    ),
    ExpressionTestCase(
        "input_composite_path",
        expression={"$maxN": {"n": 2, "input": "$a.b"}},
        doc={"a": [{"b": 4}, {"c": 1}, {"b": 2}, {"b": 9}]},
        expected=[9, 4],
        msg="Should return the array [9, 4] for an input from a composite path",
    ),
    ExpressionTestCase(
        "n_field",
        expression={"$maxN": {"n": "$k", "input": [8, 6, 7]}},
        doc={"k": 2},
        expected=[8, 7],
        msg="Should return the array [8, 7] for an n of 2 read from a field",
    ),
    ExpressionTestCase(
        "input_expression_operator",
        expression={"$maxN": {"n": 2, "input": {"$concatArrays": [[4, 1], [3]]}}},
        expected=[4, 3],
        msg="Should return the array [4, 3] for an input built by an expression operator",
    ),
    ExpressionTestCase(
        "input_array_index_path",
        expression={"$maxN": {"n": 1, "input": "$a.0"}},
        doc={"a": [[5, 6], [7]]},
        expected=[],
        msg=(
            "Should return an empty array for an input path with a numeric component over nested "
            "arrays"
        ),
    ),
    ExpressionTestCase(
        "input_array_index_path_nested_field_over_array",
        expression={"$maxN": {"n": 2, "input": "$a.0.b"}},
        doc={"a": [{"b": [8, 6, 7]}]},
        expected=[],
        msg=(
            "Should return an empty array for an input path with a numeric component followed by "
            "a field name over an array of objects"
        ),
    ),
    ExpressionTestCase(
        "input_array_index_path_nested_field_over_object",
        expression={"$maxN": {"n": 2, "input": "$a.0.b"}},
        doc={"a": {"0": {"b": [8, 6, 7]}}},
        expected=[8, 7],
        msg=(
            "Should return the array [8, 7] for an input path whose numeric component names a "
            "field of an object"
        ),
    ),
]

# Property [Empty and Null Elements]: an empty input array and null elements in the input.
MAXN_EMPTY_AND_NULL_ELEMENTS_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "input_empty",
        expression={"$maxN": {"n": 2, "input": []}},
        expected=[],
        msg="Should return an empty array for an empty input array",
    ),
    ExpressionTestCase(
        "input_null_elements",
        expression={"$maxN": {"n": 20, "input": [None, 3, None, 1]}},
        expected=[3, 1],
        msg="Should return the array [3, 1] for an input with null elements",
    ),
    ExpressionTestCase(
        "input_only_nulls",
        expression={"$maxN": {"n": 2, "input": [None, None]}},
        expected=[],
        msg="Should return an empty array for an input of only nulls",
    ),
    ExpressionTestCase(
        "input_empty_field",
        expression={"$maxN": {"n": 2, "input": "$v"}},
        doc={"v": []},
        expected=[],
        msg="Should return an empty array for an empty input array from a field",
    ),
]

# Property [Ordering]: the order of the returned elements, including duplicates.
MAXN_ORDERING_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "duplicates",
        expression={"$maxN": {"n": 3, "input": [2, 5, 5, 1, 2]}},
        expected=[5, 5, 2],
        msg="Should return the array [5, 5, 2] for an input with duplicate values",
    ),
    ExpressionTestCase(
        "unsorted_whole_input",
        expression={"$maxN": {"n": 20, "input": [4, 9, 1, 7, 3]}},
        expected=[9, 7, 4, 3, 1],
        msg="Should return the array [9, 7, 4, 3, 1] for an unsorted input returned whole",
    ),
    ExpressionTestCase(
        "later_element_replaces_kept_value",
        expression={"$maxN": {"n": 3, "input": [5, 6, 4, 7]}},
        expected=[7, 6, 5],
        msg=(
            "Should return the array [7, 6, 5] for an input whose last element is larger than the"
            " smallest of the first three"
        ),
    ),
    ExpressionTestCase(
        "string_elements",
        expression={"$maxN": {"n": 2, "input": ["b", "B", "a", "A"]}},
        expected=["b", "a"],
        msg=(
            "Should return the array ['b', 'a'] for strings compared by code point without a "
            "collation, uppercase before lowercase"
        ),
    ),
]

# Property [Numeric Ordering]: infinities and Decimal128 values order among the other numbers.
MAXN_NUMERIC_ORDERING_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "non_finite_and_decimal128_elements",
        expression={
            "$maxN": {
                "n": 5,
                "input": [FLOAT_INFINITY, FLOAT_NEGATIVE_INFINITY, Decimal128("42.5"), 0, -5],
            }
        },
        expected=[FLOAT_INFINITY, Decimal128("42.5"), 0, -5, FLOAT_NEGATIVE_INFINITY],
        msg=(
            "Should return an array of 5 elements for an input holding both infinities, a "
            "Decimal128 and ints"
        ),
    ),
    ExpressionTestCase(
        "double_nan_element",
        expression={
            "$maxN": {
                "n": 6,
                "input": [FLOAT_NAN, FLOAT_NEGATIVE_INFINITY, None, 0, 5, -5],
            }
        },
        expected=[5, 0, -5, FLOAT_NEGATIVE_INFINITY, pytest.approx(FLOAT_NAN, nan_ok=True)],
        msg=(
            "Should return an array of 5 elements with the NaN last, after -Infinity, and the "
            "null dropped, for an input holding a double NaN"
        ),
    ),
    ExpressionTestCase(
        "decimal128_nan_element",
        expression={
            "$maxN": {
                "n": 6,
                "input": [DECIMAL128_NAN, FLOAT_NEGATIVE_INFINITY, None, 0, 5, -5],
            }
        },
        expected=[5, 0, -5, FLOAT_NEGATIVE_INFINITY, DECIMAL128_NAN],
        msg=(
            "Should return an array of 5 elements with the NaN last, after -Infinity, and the "
            "null dropped, for an input holding a Decimal128 NaN"
        ),
    ),
]

# Property [Ties]: when equal values of different numeric types tie at the cut, n of them are kept.
MAXN_TIES_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "ties_numeric_types",
        expression={"$maxN": {"n": 2, "input": [Int64(1), 1.0, 1, Decimal128("1")]}},
        expected=[1.0, Int64(1)],
        msg="Should return the array [1.0, 1] for equal values of four numeric types",
    ),
]

# Property [BSON Type Ordering]: elements of different BSON types in one input.
MAXN_BSON_TYPE_ORDERING_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "mixed_bson_types",
        expression={
            "$maxN": {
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
            MaxKey(),
            Regex("ab"),
            TS_EPOCH,
            DATE_Y2K,
            True,
            OID_EPOCH,
            b"\x01",
            [1],
            {"k": 1},
            "a",
            1,
            MinKey(),
        ],
        msg=(
            "Should return an array of 12 elements for an input holding one value of each of "
            "thirteen BSON types, MinKey and MaxKey included"
        ),
    ),
]

# Property [Array Elements]: elements that are arrays are ordered by comparing them element by
# element.
MAXN_ARRAY_ELEMENTS_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "input_nested_arrays",
        expression={"$maxN": {"n": 2, "input": [[3, 1], [1, 2], [2], [1, 3]]}},
        expected=[[3, 1], [2]],
        msg=(
            "Should return the array [[3, 1], [2]] for an input whose elements are arrays "
            "compared element by element"
        ),
    ),
]

MAXN_BASIC_TESTS = (
    MAXN_N_INTEGRAL_TYPES_BASIC_TESTS
    + MAXN_N_COUNT_BOUNDS_BASIC_TESTS
    + MAXN_EXPRESSION_TYPES_BASIC_TESTS
    + MAXN_EMPTY_AND_NULL_ELEMENTS_BASIC_TESTS
    + MAXN_ORDERING_BASIC_TESTS
    + MAXN_NUMERIC_ORDERING_BASIC_TESTS
    + MAXN_TIES_BASIC_TESTS
    + MAXN_BSON_TYPE_ORDERING_BASIC_TESTS
    + MAXN_ARRAY_ELEMENTS_BASIC_TESTS
)


@pytest.mark.parametrize("test", pytest_params(MAXN_BASIC_TESTS))
def test_maxN_basic(collection, test):
    """Test $maxN results for literal and field-path arguments."""
    result = execute_expression_with_insert(collection, test.expression, test.doc)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
