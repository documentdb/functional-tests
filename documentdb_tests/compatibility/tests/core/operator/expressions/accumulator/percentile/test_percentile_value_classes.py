"""
$percentile results.

Tests $percentile results, grouped by property: Scalar Input and Operand Value Classes.
"""

import pytest
from bson import Decimal128, Int64

from documentdb_tests.compatibility.tests.core.operator.expressions.utils.expression_test_case import (  # noqa: E501
    ExpressionTestCase,
)
from documentdb_tests.compatibility.tests.core.operator.expressions.utils.utils import (
    assert_expression_result,
    execute_expression_with_insert,
)
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_constants import (
    DECIMAL128_NAN,
    DOUBLE_ZERO,
    FLOAT_INFINITY,
    FLOAT_NAN,
    FLOAT_NEGATIVE_INFINITY,
)

# Property [Scalar Input]: a scalar input is one value, and non-numeric input gives null.
PERCENTILE_SCALAR_INPUT_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "numeric_scalar",
        expression={"$percentile": {"input": 5, "p": [0.5, 0.9], "method": "approximate"}},
        expected=[5.0, 5.0],
        msg="Should return the array [5.0, 5.0] for an int32 scalar",
    ),
    ExpressionTestCase(
        "double_scalar",
        expression={"$percentile": {"input": 5.5, "p": [0.5, 0.9], "method": "approximate"}},
        expected=[5.5, 5.5],
        msg="Should return the array [5.5, 5.5] for a double scalar",
    ),
    ExpressionTestCase(
        "decimal_scalar",
        expression={
            "$percentile": {"input": Decimal128("5"), "p": [0.5, 0.9], "method": "approximate"}
        },
        expected=[5.0, 5.0],
        msg="Should return the array [5.0, 5.0] for a Decimal128 scalar",
    ),
    ExpressionTestCase(
        "string_scalar",
        expression={"$percentile": {"input": "a", "p": [0.5, 0.9], "method": "approximate"}},
        expected=[None, None],
        msg="Should return the array [null, null] for a string scalar",
    ),
    ExpressionTestCase(
        "null_scalar",
        expression={"$percentile": {"input": None, "p": [0.5, 0.9], "method": "approximate"}},
        expected=[None, None],
        msg="Should return the array [null, null] for a null scalar",
    ),
    ExpressionTestCase(
        "bool_scalar",
        expression={"$percentile": {"input": True, "p": [0.5, 0.9], "method": "approximate"}},
        expected=[None, None],
        msg="Should return the array [null, null] for a boolean scalar",
    ),
    ExpressionTestCase(
        "mixed_array",
        expression={
            "$percentile": {"input": [1, "a", 3], "p": [0.5, 0.9], "method": "approximate"}
        },
        expected=[1.0, 3.0],
        msg=(
            "Should return the array [1.0, 3.0] for an array with a non-numeric element between "
            "numbers"
        ),
    ),
    ExpressionTestCase(
        "non_numeric_array",
        expression={"$percentile": {"input": ["a", "b"], "p": [0.5, 0.9], "method": "approximate"}},
        expected=[None, None],
        msg="Should return the array [null, null] for an array with no numeric element",
    ),
    ExpressionTestCase(
        "empty_array",
        expression={"$percentile": {"input": [], "p": [0.5, 0.9], "method": "approximate"}},
        expected=[None, None],
        msg="Should return the array [null, null] for an empty array",
    ),
]

# Property [Operand Value Classes]: each operand and result value class gives its result type and
# value.
PERCENTILE_OPERAND_VALUE_CLASSES_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "array_of_int32_and_string_and_array_of_double_gives_array",
        expression={"$percentile": {"input": "$a", "p": [0.5], "method": "approximate"}},
        doc={"a": [15]},
        expected=[15.0],
        msg=(
            "Should return the array [15.0] for array of int32 and string and array of double "
            "operands, giving an array result"
        ),
    ),
    ExpressionTestCase(
        "array_of_int32_gives_array",
        expression={"$percentile": {"input": "$a", "p": [0.0, 0.5, 1.0], "method": "approximate"}},
        doc={"a": [52]},
        expected=[52.0, 52.0, 52.0],
        msg=(
            "Should return the array [52.0, 52.0, 52.0] for array of int32 and string and array "
            "of double zero and double operands, giving an array result"
        ),
    ),
    ExpressionTestCase(
        "array_of_int32_and_string_and_array_of_double_zero_gives_array",
        expression={"$percentile": {"input": "$a", "p": [0.0], "method": "approximate"}},
        doc={"a": [17, 13, 19, 1, 15]},
        expected=[1.0],
        msg=(
            "Should return the array [1.0] for array of int32 and string and array of double zero"
            " operands, giving an array result"
        ),
    ),
    ExpressionTestCase(
        "array_of_dbl_and_dec_and_int32_and_long_gives_array",
        expression={"$percentile": {"input": "$a", "p": [0.0, 0.5, 1.0], "method": "approximate"}},
        doc={"a": [1, Int64(12), 3.5, Decimal128("4.5")]},
        expected=[1.0, 3.5, 12.0],
        msg=(
            "Should return the array [1.0, 3.5, 12.0] for array of double and Decimal128 and "
            "int32 and long and string and array of double zero and double operands, giving an "
            "array result"
        ),
    ),
    ExpressionTestCase(
        "array_of_long_and_string_and_array_of_double_gives_array",
        expression={"$percentile": {"input": "$a", "p": [0.5], "method": "approximate"}},
        doc={"a": [Int64(110), Int64(7), Int64(7)]},
        expected=[7.0],
        msg=(
            "Should return the array [7.0] for array of long and string and array of double "
            "operands, giving an array result"
        ),
    ),
    ExpressionTestCase(
        "array_of_dec_gives_array",
        expression={"$percentile": {"input": "$a", "p": [0.0, 0.5, 1.0], "method": "approximate"}},
        doc={"a": [Decimal128("1.5"), Decimal128("2.5"), Decimal128("3.5"), Decimal128("4.5")]},
        expected=[1.5, 2.5, 4.5],
        msg=(
            "Should return the array [1.5, 2.5, 4.5] for array of Decimal128 and string and array"
            " of double zero and double operands, giving an array result"
        ),
    ),
    ExpressionTestCase(
        "array_and_string_and_array_of_double_zero_and_double_gives_array",
        expression={"$percentile": {"input": "$a", "p": [0.0, 0.5, 1.0], "method": "approximate"}},
        doc={"a": [1, "uryyb", 12, None, 13, True, {"x": 1}]},
        expected=[1.0, 12.0, 13.0],
        msg=(
            "Should return the array [1.0, 12.0, 13.0] for array and string and array of double "
            "zero and double operands, giving an array result"
        ),
    ),
    ExpressionTestCase(
        "empty_array_and_string_and_array_of_double_zero_and_double_gives_array",
        expression={
            "$percentile": {
                "input": "$a",
                "p": [0.0, 0.25, 0.5, 0.75, 1.0],
                "method": "approximate",
            }
        },
        doc={"a": []},
        expected=[None, None, None, None, None],
        msg=(
            "Should return the array [null, null, null, null, null] for empty array and string "
            "and array of double zero and double operands, giving an array result"
        ),
    ),
    ExpressionTestCase(
        "missing_field_and_string_and_array_of_double_gives_array",
        expression={
            "$percentile": {"input": "$a_absent", "p": [0.25, 0.75], "method": "approximate"}
        },
        expected=[None, None],
        msg=(
            "Should return the array [null, null] for missing field and string and array of "
            "double operands, giving an array result"
        ),
    ),
    ExpressionTestCase(
        "int32_and_string_and_array_of_double_zero_and_double_gives_array",
        expression={"$percentile": {"input": "$a", "p": [0.0, 0.5, 1.0], "method": "approximate"}},
        doc={"a": 52},
        expected=[52.0, 52.0, 52.0],
        msg=(
            "Should return the array [52.0, 52.0, 52.0] for int32 and string and array of double "
            "zero and double operands, giving an array result"
        ),
    ),
    ExpressionTestCase(
        "long_and_string_and_array_of_double_zero_and_double_gives_array",
        expression={"$percentile": {"input": "$a", "p": [0.0, 0.5, 1.0], "method": "approximate"}},
        doc={"a": Int64(52)},
        expected=[52.0, 52.0, 52.0],
        msg=(
            "Should return the array [52.0, 52.0, 52.0] for long and string and array of double "
            "zero and double operands, giving an array result"
        ),
    ),
    ExpressionTestCase(
        "array_of_nan_and_int32_gives_array",
        expression={"$percentile": {"input": "$a", "p": [0.0, 0.5, 1.0], "method": "approximate"}},
        doc={"a": [1, FLOAT_NAN, 12, FLOAT_NAN, 13]},
        expected=[1.0, 12.0, 13.0],
        msg=(
            "Should return the array [1.0, 12.0, 13.0] for array of NaN and int32 and string and "
            "array of double zero and double operands, giving an array result"
        ),
    ),
    ExpressionTestCase(
        "array_of_int32_and_dec_nan_gives_array",
        expression={"$percentile": {"input": "$a", "p": [0.0, 1.0], "method": "approximate"}},
        doc={"a": [DECIMAL128_NAN, 20, DECIMAL128_NAN, 30]},
        expected=[20.0, 30.0],
        msg=(
            "Should return the array [20.0, 30.0] for array of int32 and Decimal128 NaN and "
            "string and array of double zero and double operands, giving an array result"
        ),
    ),
    ExpressionTestCase(
        "array_of_nan_and_dec_nan_gives_array",
        expression={"$percentile": {"input": "$a", "p": [0.0, 0.5, 1.0], "method": "approximate"}},
        doc={"a": [FLOAT_NAN, FLOAT_NAN, DECIMAL128_NAN]},
        expected=[None, None, None],
        msg=(
            "Should return the array [null, null, null] for array of NaN and Decimal128 NaN and "
            "string and array of double zero and double operands, giving an array result"
        ),
    ),
    ExpressionTestCase(
        "array_of_inf_and_neg_inf_and_int32_gives_array",
        expression={"$percentile": {"input": "$a", "p": [0.0, 0.5, 1.0], "method": "approximate"}},
        doc={"a": [1, FLOAT_INFINITY, FLOAT_NEGATIVE_INFINITY, 12]},
        expected=[FLOAT_NEGATIVE_INFINITY, 1.0, FLOAT_INFINITY],
        msg=(
            "Should return the array [-Infinity, 1.0, Infinity] for array of Infinity and "
            "-Infinity and int32 and string and array of double zero and double operands, giving "
            "an array result"
        ),
    ),
    ExpressionTestCase(
        "array_of_inf_gives_array",
        expression={"$percentile": {"input": "$a", "p": [0.0, 0.5, 1.0], "method": "approximate"}},
        doc={"a": [FLOAT_INFINITY, FLOAT_INFINITY, FLOAT_INFINITY]},
        expected=[FLOAT_INFINITY, FLOAT_INFINITY, FLOAT_INFINITY],
        msg=(
            "Should return the array [Infinity, Infinity, Infinity] for array of Infinity and "
            "string and array of double zero and double operands, giving an array result"
        ),
    ),
    ExpressionTestCase(
        "array_of_neg_inf_gives_array",
        expression={"$percentile": {"input": "$a", "p": [0.0, 0.5, 1.0], "method": "approximate"}},
        doc={"a": [FLOAT_NEGATIVE_INFINITY, FLOAT_NEGATIVE_INFINITY, FLOAT_NEGATIVE_INFINITY]},
        expected=[FLOAT_NEGATIVE_INFINITY, FLOAT_NEGATIVE_INFINITY, FLOAT_NEGATIVE_INFINITY],
        msg=(
            "Should return the array [-Infinity, -Infinity, -Infinity] for array of -Infinity and"
            " string and array of double zero and double operands, giving an array result"
        ),
    ),
    ExpressionTestCase(
        "array_of_int32_and_null_gives_array",
        expression={"$percentile": {"input": "$a", "p": [0.0, 0.5, 1.0], "method": "approximate"}},
        doc={"a": [None, 1, None, 12, None, 13]},
        expected=[1.0, 12.0, 13.0],
        msg=(
            "Should return the array [1.0, 12.0, 13.0] for array of int32 and null and string and"
            " array of double zero and double operands, giving an array result"
        ),
    ),
    ExpressionTestCase(
        "array_of_null_and_string_and_array_of_double_gives_array",
        expression={"$percentile": {"input": "$a", "p": [0.5], "method": "approximate"}},
        doc={"a": [None, None, None]},
        expected=[None],
        msg=(
            "Should return the array [null] for array of null and string and array of double "
            "operands, giving an array result"
        ),
    ),
    ExpressionTestCase(
        "array_of_field_gives_array",
        expression={
            "$percentile": {
                "input": ["$a", "$b", "$c"],
                "p": [0.0, 0.5, 1.0],
                "method": "approximate",
            }
        },
        doc={"a": 1, "b": 12, "c": 13},
        expected=[1.0, 12.0, 13.0],
        msg=(
            "Should return the array [1.0, 12.0, 13.0] for array of field and string and array of"
            " double zero and double operands, giving an array result"
        ),
    ),
    ExpressionTestCase(
        "array_of_int32_and_int32_zero_gives_array",
        expression={"$percentile": {"input": "$a", "p": [0.0, 0.5, 1.0], "method": "approximate"}},
        doc={"a": [-20, -15, 0, 15, 20]},
        expected=[-20.0, DOUBLE_ZERO, 20.0],
        msg=(
            "Should return the array [-20.0, 0.0, 20.0] for array of int32 and int32 zero and "
            "string and array of double zero and double operands, giving an array result"
        ),
    ),
]

PERCENTILE_BASIC_TESTS = (
    PERCENTILE_SCALAR_INPUT_BASIC_TESTS + PERCENTILE_OPERAND_VALUE_CLASSES_BASIC_TESTS
)


@pytest.mark.parametrize("test", pytest_params(PERCENTILE_BASIC_TESTS))
def test_percentile_basic(collection, test):
    """Test $percentile results for literal and field-path arguments."""
    result = execute_expression_with_insert(collection, test.expression, test.doc)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
