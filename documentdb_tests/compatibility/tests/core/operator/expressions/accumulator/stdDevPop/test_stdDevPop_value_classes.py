"""
$stdDevPop results.

Tests $stdDevPop results, grouped by property: Non-Finite Statistics and Operand Value
Classes.
"""

import pytest
from bson import Decimal128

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

# Property [Non-Finite Statistics]: NaN and infinity make the result NaN, and a lone non-finite
# value counts only for the population form.
STDDEVPOP_NON_FINITE_STATISTICS_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "nan_among_finite",
        expression={"$stdDevPop": [1, FLOAT_NAN]},
        expected=pytest.approx(FLOAT_NAN, nan_ok=True),
        msg="Should return NaN for a finite value and NaN as separate arguments",
    ),
    ExpressionTestCase(
        "infinity_among_finite",
        expression={"$stdDevPop": [1, FLOAT_INFINITY]},
        expected=pytest.approx(FLOAT_NAN, nan_ok=True),
        msg="Should return NaN for a finite value and Infinity as separate arguments",
    ),
    ExpressionTestCase(
        "nan_only",
        expression={"$stdDevPop": [FLOAT_NAN]},
        expected=pytest.approx(FLOAT_NAN, nan_ok=True),
        msg="Should return NaN for NaN as the only argument",
    ),
    ExpressionTestCase(
        "infinity_only",
        expression={"$stdDevPop": [FLOAT_INFINITY]},
        expected=pytest.approx(FLOAT_NAN, nan_ok=True),
        msg="Should return NaN for Infinity as the only argument",
    ),
    ExpressionTestCase(
        "nan_after_two_finite",
        expression={"$stdDevPop": [1, 2, FLOAT_NAN]},
        expected=pytest.approx(FLOAT_NAN, nan_ok=True),
        msg="Should return NaN for two finite values and NaN",
    ),
    ExpressionTestCase(
        "all_non_finite",
        expression={"$stdDevPop": [FLOAT_NAN, FLOAT_INFINITY, FLOAT_NEGATIVE_INFINITY]},
        expected=pytest.approx(FLOAT_NAN, nan_ok=True),
        msg="Should return NaN for NaN, Infinity and -Infinity",
    ),
    ExpressionTestCase(
        "decimal_nan_first",
        expression={"$stdDevPop": [DECIMAL128_NAN, 1]},
        expected=pytest.approx(FLOAT_NAN, nan_ok=True),
        msg="Should return NaN for Decimal128 NaN followed by a finite value",
    ),
    ExpressionTestCase(
        "string_among_finite",
        expression={"$stdDevPop": [1, "a", 3]},
        expected=1.0,
        msg="Should return the double result for a string between two finite values",
    ),
    ExpressionTestCase(
        "array_with_nan",
        expression={"$stdDevPop": [[1, FLOAT_NAN]]},
        expected=pytest.approx(FLOAT_NAN, nan_ok=True),
        msg="Should return NaN for one array argument that holds NaN",
    ),
    ExpressionTestCase(
        "array_with_infinity",
        expression={"$stdDevPop": [[1, FLOAT_INFINITY, 3]]},
        expected=pytest.approx(FLOAT_NAN, nan_ok=True),
        msg="Should return NaN for one array argument that holds Infinity",
    ),
    ExpressionTestCase(
        "two_finite_values",
        expression={"$stdDevPop": [1, 2]},
        expected=0.5,
        msg="Should return the double result for two finite values as separate arguments",
    ),
]

# Property [Operand Value Classes]: each operand and result value class gives its result type and
# value.
STDDEVPOP_OPERAND_VALUE_CLASSES_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "int32_and_int32_and_int32_gives_double",
        expression={"$stdDevPop": ["$a", "$b", "$c"]},
        doc={"a": 1, "b": 12, "c": 13},
        expected=5.436502143433364,
        msg=(
            "Should return the double result for int32 and int32 and int32 operands, giving a "
            "double result"
        ),
    ),
    ExpressionTestCase(
        "array_of_int32_gives_double",
        expression={"$stdDevPop": "$a"},
        doc={"a": [12, 14, 14, 14, 15, 15, 17, 19]},
        expected=1.9999999999999998,
        msg="Should return the double result for array of int32 operands, giving a double result",
    ),
    ExpressionTestCase(
        "int32_gives_double_zero",
        expression={"$stdDevPop": "$a"},
        doc={"a": 52},
        expected=DOUBLE_ZERO,
        msg="Should return 0.0 for int32 operands, giving a double zero result",
    ),
    ExpressionTestCase(
        "empty_array_argument_gives_null",
        expression={"$stdDevPop": []},
        expected=None,
        msg="Should return null for an empty array as the argument, giving a null result",
    ),
    ExpressionTestCase(
        "missing_field_gives_null",
        expression={"$stdDevPop": ["$a_absent"]},
        expected=None,
        msg="Should return null for missing field operands, giving a null result",
    ),
    ExpressionTestCase(
        "null_gives_null",
        expression={"$stdDevPop": "$a"},
        doc={"a": None},
        expected=None,
        msg="Should return null for null operands, giving a null result",
    ),
    ExpressionTestCase(
        "array_of_int32_gives_double_zero",
        expression={"$stdDevPop": "$a"},
        doc={"a": [15, 15, 15, 15]},
        expected=DOUBLE_ZERO,
        msg="Should return 0.0 for array of int32 operands, giving a double zero result",
    ),
    ExpressionTestCase(
        "int32_and_int32_zero_and_int32_gives_double",
        expression={"$stdDevPop": ["$a", "$b", "$c"]},
        doc={"a": -15, "b": 0, "c": 15},
        expected=12.24744871391589,
        msg=(
            "Should return the double result for int32 and int32 zero and int32 operands, giving "
            "a double result"
        ),
    ),
    ExpressionTestCase(
        "string_and_boolean_and_null_gives_null",
        expression={"$stdDevPop": ["$a", "$b", "$c"]},
        doc={"a": "x", "b": True, "c": None},
        expected=None,
        msg="Should return null for string and boolean and null operands, giving a null result",
    ),
    ExpressionTestCase(
        "infinity_and_int32_gives_nan",
        expression={"$stdDevPop": ["$a", "$b"]},
        doc={"a": FLOAT_INFINITY, "b": 1},
        expected=pytest.approx(FLOAT_NAN, nan_ok=True),
        msg="Should return NaN for Infinity and int32 operands, giving a NaN result",
    ),
    ExpressionTestCase(
        "negative_infinity_and_int32_gives_nan",
        expression={"$stdDevPop": ["$a", "$b"]},
        doc={"a": FLOAT_NEGATIVE_INFINITY, "b": 1},
        expected=pytest.approx(FLOAT_NAN, nan_ok=True),
        msg="Should return NaN for -Infinity and int32 operands, giving a NaN result",
    ),
    ExpressionTestCase(
        "int32_and_double_and_decimal128_gives_double",
        expression={"$stdDevPop": ["$a", "$b", "$c"]},
        doc={"a": 1, "b": 2.5, "c": Decimal128("4")},
        expected=1.224744871391589,
        msg=(
            "Should return the double result for int32 and double and Decimal128 operands, giving"
            " a double result"
        ),
    ),
    ExpressionTestCase(
        "path_through_array_of_documents_gives_double",
        expression={"$stdDevPop": "$a.b"},
        doc={"a": [{"b": 11}, {"b": 12}, {"b": 14}]},
        expected=1.247219128924647,
        msg="Should return the double result for a path through an array of documents",
    ),
    ExpressionTestCase(
        "document_gives_null",
        expression={"$stdDevPop": "$a"},
        doc={"a": {"x": 1}},
        expected=None,
        msg="Should return null for document operands, giving a null result",
    ),
    ExpressionTestCase(
        "boolean_and_boolean_gives_null",
        expression={"$stdDevPop": ["$a", "$b"]},
        doc={"a": True, "b": False},
        expected=None,
        msg="Should return null for boolean and boolean operands, giving a null result",
    ),
    ExpressionTestCase(
        "expression_and_expression_and_expression_gives_double",
        expression={
            "$stdDevPop": [{"$add": ["$a", 20]}, {"$add": ["$b", 20]}, {"$add": ["$c", 20]}]
        },
        doc={"a": 1, "b": 12, "c": 13},
        expected=5.436502143433363,
        msg=(
            "Should return the double result for expression and expression and expression "
            "operands, giving a double result"
        ),
    ),
    ExpressionTestCase(
        "decimal128_and_decimal128_and_decimal128_gives_double",
        expression={"$stdDevPop": ["$a", "$b", "$c"]},
        doc={"a": Decimal128("1"), "b": Decimal128("2"), "c": Decimal128("3")},
        expected=0.816496580927726,
        msg=(
            "Should return the double result for Decimal128 and Decimal128 and Decimal128 "
            "operands, giving a double result"
        ),
    ),
    ExpressionTestCase(
        "int32_and_int32_and_array_of_infinity_gives_double",
        expression={"$stdDevPop": [22, 13, [FLOAT_INFINITY]]},
        expected=4.5,
        msg=(
            "Should return the double result for int32 and int32 and array of Infinity operands, "
            "giving a double result"
        ),
    ),
    ExpressionTestCase(
        "int32_and_int32_and_int32_and_array_of_int32_gives_double",
        expression={"$stdDevPop": [1, 12, 13, [14, 15, 16]]},
        expected=5.436502143433364,
        msg=(
            "Should return the double result for int32 and int32 and int32 and array of int32 "
            "operands, giving a double result"
        ),
    ),
    ExpressionTestCase(
        "double_and_double_and_double_and_double_gives_nan",
        expression={"$stdDevPop": [1e308, -1e308, 1e308, -1e308]},
        expected=pytest.approx(FLOAT_NAN, nan_ok=True),
        msg=(
            "Should return NaN for double and double and double and double operands, giving a NaN"
            " result"
        ),
    ),
    ExpressionTestCase(
        "double_and_double_gives_nan",
        expression={"$stdDevPop": [1e308, -1e308]},
        expected=pytest.approx(FLOAT_NAN, nan_ok=True),
        msg="Should return NaN for double and double operands, giving a NaN result",
    ),
    ExpressionTestCase(
        "double_and_int32_and_int32_and_int32_gives_infinity",
        expression={"$stdDevPop": [1e308, 1, 12, 13]},
        expected=FLOAT_INFINITY,
        msg=(
            "Should return Infinity for double and int32 and int32 and int32 operands, giving an "
            "Infinity result"
        ),
    ),
    ExpressionTestCase(
        "double_and_double_and_double_gives_double_zero",
        expression={"$stdDevPop": [1e308, 1e308, 1e308]},
        expected=DOUBLE_ZERO,
        msg=(
            "Should return 0.0 for double and double and double operands, giving a double zero "
            "result"
        ),
    ),
    ExpressionTestCase(
        "double_and_double_and_double_and_double_and_double_gives_infinity",
        expression={"$stdDevPop": [1e154, -1e154, 1e154, -1e154, 1e154]},
        expected=FLOAT_INFINITY,
        msg=(
            "Should return Infinity for double and double and double and double and double "
            "operands, giving an Infinity result"
        ),
    ),
    ExpressionTestCase(
        "int32_and_int32_and_null_gives_double",
        expression={"$stdDevPop": [1, 13, None]},
        expected=6.0,
        msg=(
            "Should return the double result for int32 and int32 and null operands, giving a "
            "double result"
        ),
    ),
    ExpressionTestCase(
        "int32_and_expression_gives_double_zero",
        expression={"$stdDevPop": ["$a", {"$stdDevPop": [1, 3]}]},
        doc={"a": 1},
        expected=DOUBLE_ZERO,
        msg="Should return 0.0 for int32 and expression operands, giving a double zero result",
    ),
]

STDDEVPOP_BASIC_TESTS = (
    STDDEVPOP_NON_FINITE_STATISTICS_BASIC_TESTS + STDDEVPOP_OPERAND_VALUE_CLASSES_BASIC_TESTS
)


@pytest.mark.parametrize("test", pytest_params(STDDEVPOP_BASIC_TESTS))
def test_stdDevPop_basic(collection, test):
    """Test $stdDevPop results for literal and field-path arguments."""
    result = execute_expression_with_insert(collection, test.expression, test.doc)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
