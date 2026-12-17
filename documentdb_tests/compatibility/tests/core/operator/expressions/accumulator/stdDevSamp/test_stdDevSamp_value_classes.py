"""
$stdDevSamp results.

Tests $stdDevSamp results, grouped by property: Non-Finite Statistics and Operand Value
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
STDDEVSAMP_NON_FINITE_STATISTICS_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "nan_among_finite",
        expression={"$stdDevSamp": [1, FLOAT_NAN]},
        expected=pytest.approx(FLOAT_NAN, nan_ok=True),
        msg="Should return NaN for a finite value and NaN as separate arguments",
    ),
    ExpressionTestCase(
        "infinity_among_finite",
        expression={"$stdDevSamp": [1, FLOAT_INFINITY]},
        expected=pytest.approx(FLOAT_NAN, nan_ok=True),
        msg="Should return NaN for a finite value and Infinity as separate arguments",
    ),
    ExpressionTestCase(
        "nan_only",
        expression={"$stdDevSamp": [FLOAT_NAN]},
        expected=None,
        msg="Should return null for NaN as the only argument",
    ),
    ExpressionTestCase(
        "infinity_only",
        expression={"$stdDevSamp": [FLOAT_INFINITY]},
        expected=None,
        msg="Should return null for Infinity as the only argument",
    ),
    ExpressionTestCase(
        "nan_after_two_finite",
        expression={"$stdDevSamp": [1, 2, FLOAT_NAN]},
        expected=pytest.approx(FLOAT_NAN, nan_ok=True),
        msg="Should return NaN for two finite values and NaN",
    ),
    ExpressionTestCase(
        "all_non_finite",
        expression={"$stdDevSamp": [FLOAT_NAN, FLOAT_INFINITY, FLOAT_NEGATIVE_INFINITY]},
        expected=pytest.approx(FLOAT_NAN, nan_ok=True),
        msg="Should return NaN for NaN, Infinity and -Infinity",
    ),
    ExpressionTestCase(
        "decimal_nan_first",
        expression={"$stdDevSamp": [DECIMAL128_NAN, 1]},
        expected=pytest.approx(FLOAT_NAN, nan_ok=True),
        msg="Should return NaN for Decimal128 NaN followed by a finite value",
    ),
    ExpressionTestCase(
        "string_among_finite",
        expression={"$stdDevSamp": [1, "a", 3]},
        expected=1.4142135623730951,
        msg="Should return the double result for a string between two finite values",
    ),
    ExpressionTestCase(
        "array_with_nan",
        expression={"$stdDevSamp": [[1, FLOAT_NAN]]},
        expected=pytest.approx(FLOAT_NAN, nan_ok=True),
        msg="Should return NaN for one array argument that holds NaN",
    ),
    ExpressionTestCase(
        "array_with_infinity",
        expression={"$stdDevSamp": [[1, FLOAT_INFINITY, 3]]},
        expected=pytest.approx(FLOAT_NAN, nan_ok=True),
        msg="Should return NaN for one array argument that holds Infinity",
    ),
    ExpressionTestCase(
        "two_finite_values",
        expression={"$stdDevSamp": [1, 2]},
        expected=0.7071067811865476,
        msg="Should return the double result for two finite values as separate arguments",
    ),
]

# Property [Operand Value Classes]: each operand and result value class gives its result type and
# value.
STDDEVSAMP_OPERAND_VALUE_CLASSES_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "array_of_int32_gives_double",
        expression={"$stdDevSamp": "$a"},
        doc={"a": [12, 14]},
        expected=1.4142135623730951,
        msg="Should return the double result for array of int32 operands, giving a double result",
    ),
    ExpressionTestCase(
        "array_of_double_and_int32_gives_double",
        expression={"$stdDevSamp": "$a"},
        doc={"a": [12, 4.0, 16]},
        expected=6.110100926607787,
        msg=(
            "Should return the double result for array of double and int32 operands, giving a "
            "double result"
        ),
    ),
    ExpressionTestCase(
        "int32_and_int32_and_int32_gives_double",
        expression={"$stdDevSamp": ["$a", "$b", "$c"]},
        doc={"a": 20, "b": 30, "c": 40},
        expected=10.0,
        msg=(
            "Should return the double result for int32 and int32 and int32 operands, giving a "
            "double result"
        ),
    ),
    ExpressionTestCase(
        "path_through_array_of_documents_gives_double",
        expression={"$stdDevSamp": "$a.b"},
        doc={"a": [{"b": 11}, {"b": 12}, {"b": 14}]},
        expected=1.5275252316519465,
        msg="Should return the double result for a path through an array of documents",
    ),
    ExpressionTestCase(
        "array_of_int32_gives_double_zero",
        expression={"$stdDevSamp": "$a"},
        doc={"a": [15, 15, 15]},
        expected=DOUBLE_ZERO,
        msg="Should return 0.0 for array of int32 operands, giving a double zero result",
    ),
    ExpressionTestCase(
        "int32_and_double_and_decimal128_gives_double",
        expression={"$stdDevSamp": ["$a", "$b", "$c"]},
        doc={"a": 1, "b": 2.5, "c": Decimal128("4")},
        expected=1.5,
        msg=(
            "Should return the double result for int32 and double and Decimal128 operands, giving"
            " a double result"
        ),
    ),
    ExpressionTestCase(
        "decimal128_and_decimal128_and_decimal128_gives_double",
        expression={"$stdDevSamp": ["$a", "$b", "$c"]},
        doc={"a": Decimal128("1"), "b": Decimal128("2"), "c": Decimal128("3")},
        expected=1.0,
        msg=(
            "Should return the double result for Decimal128 and Decimal128 and Decimal128 "
            "operands, giving a double result"
        ),
    ),
    ExpressionTestCase(
        "expression_and_expression_and_expression_gives_double",
        expression={
            "$stdDevSamp": [{"$add": ["$a", 20]}, {"$add": ["$b", 20]}, {"$add": ["$c", 20]}]
        },
        doc={"a": 1, "b": 12, "c": 13},
        expected=6.6583281184793925,
        msg=(
            "Should return the double result for expression and expression and expression "
            "operands, giving a double result"
        ),
    ),
    ExpressionTestCase(
        "array_of_int32_gives_null",
        expression={"$stdDevSamp": "$a"},
        doc={"a": [15]},
        expected=None,
        msg="Should return null for array of int32 operands, giving a null result",
    ),
    ExpressionTestCase(
        "empty_array_gives_null",
        expression={"$stdDevSamp": "$a"},
        doc={"a": []},
        expected=None,
        msg="Should return null for empty array operands, giving a null result",
    ),
    ExpressionTestCase(
        "int32_gives_null",
        expression={"$stdDevSamp": "$a"},
        doc={"a": 15},
        expected=None,
        msg="Should return null for int32 operands, giving a null result",
    ),
    ExpressionTestCase(
        "string_gives_null",
        expression={"$stdDevSamp": "$a"},
        doc={"a": "uryyb"},
        expected=None,
        msg="Should return null for string operands, giving a null result",
    ),
    ExpressionTestCase(
        "null_gives_null",
        expression={"$stdDevSamp": "$a"},
        doc={"a": None},
        expected=None,
        msg="Should return null for null operands, giving a null result",
    ),
    ExpressionTestCase(
        "document_gives_null",
        expression={"$stdDevSamp": "$a"},
        doc={"a": {"x": 1}},
        expected=None,
        msg="Should return null for document operands, giving a null result",
    ),
    ExpressionTestCase(
        "missing_field_gives_null_variant2",
        expression={"$stdDevSamp": "$a_absent"},
        expected=None,
        msg="Should return null for missing field operands, giving a null result",
    ),
    ExpressionTestCase(
        "array_of_string_gives_null",
        expression={"$stdDevSamp": "$a"},
        doc={"a": ["a", "b", "c"]},
        expected=None,
        msg="Should return null for array of string operands, giving a null result",
    ),
    ExpressionTestCase(
        "string_and_boolean_and_null_gives_null",
        expression={"$stdDevSamp": ["$a", "$b", "$c"]},
        doc={"a": "x", "b": True, "c": None},
        expected=None,
        msg="Should return null for string and boolean and null operands, giving a null result",
    ),
    ExpressionTestCase(
        "boolean_and_boolean_gives_null",
        expression={"$stdDevSamp": ["$a", "$b"]},
        doc={"a": True, "b": False},
        expected=None,
        msg="Should return null for boolean and boolean operands, giving a null result",
    ),
    ExpressionTestCase(
        "array_of_int32_and_string_gives_double",
        expression={"$stdDevSamp": "$a"},
        doc={"a": [1, "onq", 13]},
        expected=8.48528137423857,
        msg=(
            "Should return the double result for array of int32 and string operands, giving a "
            "double result"
        ),
    ),
    ExpressionTestCase(
        "array_of_int32_and_null_gives_double",
        expression={"$stdDevSamp": "$a"},
        doc={"a": [1, None, 13]},
        expected=8.48528137423857,
        msg=(
            "Should return the double result for array of int32 and null operands, giving a "
            "double result"
        ),
    ),
    ExpressionTestCase(
        "array_of_boolean_and_int32_gives_double",
        expression={"$stdDevSamp": "$a"},
        doc={"a": [1, True, 13]},
        expected=8.48528137423857,
        msg=(
            "Should return the double result for array of boolean and int32 operands, giving a "
            "double result"
        ),
    ),
    ExpressionTestCase(
        "int32_and_int32_and_array_of_infinity_gives_double",
        expression={"$stdDevSamp": [25, 13, [FLOAT_INFINITY]]},
        expected=8.48528137423857,
        msg=(
            "Should return the double result for int32 and int32 and array of Infinity operands, "
            "giving a double result"
        ),
    ),
    ExpressionTestCase(
        "int32_and_int32_and_int32_and_array_of_int32_gives_double",
        expression={"$stdDevSamp": [1, 12, 13, [14, 15, 16]]},
        expected=6.658328118479393,
        msg=(
            "Should return the double result for int32 and int32 and int32 and array of int32 "
            "operands, giving a double result"
        ),
    ),
    ExpressionTestCase(
        "int32_and_array_of_int32_gives_null",
        expression={"$stdDevSamp": ["$a", "$b"]},
        doc={"a": 15, "b": [20, 30, 40]},
        expected=None,
        msg="Should return null for int32 and array of int32 operands, giving a null result",
    ),
    ExpressionTestCase(
        "infinity_and_int32_gives_nan",
        expression={"$stdDevSamp": [FLOAT_INFINITY, 1]},
        expected=pytest.approx(FLOAT_NAN, nan_ok=True),
        msg="Should return NaN for Infinity and int32 operands, giving a NaN result",
    ),
    ExpressionTestCase(
        "infinity_and_int32_and_int32_gives_nan",
        expression={"$stdDevSamp": [FLOAT_INFINITY, 1, 12]},
        expected=pytest.approx(FLOAT_NAN, nan_ok=True),
        msg="Should return NaN for Infinity and int32 and int32 operands, giving a NaN result",
    ),
    ExpressionTestCase(
        "array_of_double_and_infinity_gives_nan",
        expression={"$stdDevSamp": "$a"},
        doc={"a": [1.0, FLOAT_INFINITY, 3.0]},
        expected=pytest.approx(FLOAT_NAN, nan_ok=True),
        msg="Should return NaN for array of double and Infinity operands, giving a NaN result",
    ),
    ExpressionTestCase(
        "array_of_double_and_negative_infinity_gives_nan",
        expression={"$stdDevSamp": "$a"},
        doc={"a": [1.0, FLOAT_NEGATIVE_INFINITY, 3.0]},
        expected=pytest.approx(FLOAT_NAN, nan_ok=True),
        msg="Should return NaN for array of double and -Infinity operands, giving a NaN result",
    ),
    ExpressionTestCase(
        "array_of_double_and_nan_gives_nan",
        expression={"$stdDevSamp": "$a"},
        doc={"a": [1.0, FLOAT_NAN, 3.0]},
        expected=pytest.approx(FLOAT_NAN, nan_ok=True),
        msg="Should return NaN for array of double and NaN operands, giving a NaN result",
    ),
    ExpressionTestCase(
        "array_of_double_gives_double",
        expression={"$stdDevSamp": "$a"},
        doc={"a": [10000000000.0, 20000000000.0, 30000000000.0]},
        expected=10000000000.0,
        msg="Should return the double result for array of double operands, giving a double result",
    ),
    ExpressionTestCase(
        "double_and_double_gives_nan",
        expression={"$stdDevSamp": [1e308, -1e308]},
        expected=pytest.approx(FLOAT_NAN, nan_ok=True),
        msg="Should return NaN for double and double operands, giving a NaN result",
    ),
    ExpressionTestCase(
        "double_and_double_and_double_and_double_gives_nan",
        expression={"$stdDevSamp": [1e308, -1e308, 1e308, -1e308]},
        expected=pytest.approx(FLOAT_NAN, nan_ok=True),
        msg=(
            "Should return NaN for double and double and double and double operands, giving a NaN"
            " result"
        ),
    ),
    ExpressionTestCase(
        "double_and_int32_and_int32_and_int32_gives_infinity",
        expression={"$stdDevSamp": [1e308, 1, 12, 13]},
        expected=FLOAT_INFINITY,
        msg=(
            "Should return Infinity for double and int32 and int32 and int32 operands, giving an "
            "Infinity result"
        ),
    ),
    ExpressionTestCase(
        "double_and_double_and_double_gives_double_zero",
        expression={"$stdDevSamp": [1e308, 1e308, 1e308]},
        expected=DOUBLE_ZERO,
        msg=(
            "Should return 0.0 for double and double and double operands, giving a double zero "
            "result"
        ),
    ),
    ExpressionTestCase(
        "double_and_double_and_double_and_double_and_double_gives_infinity",
        expression={"$stdDevSamp": [1e154, -1e154, 1e154, -1e154, 1e154]},
        expected=FLOAT_INFINITY,
        msg=(
            "Should return Infinity for double and double and double and double and double "
            "operands, giving an Infinity result"
        ),
    ),
    ExpressionTestCase(
        "int32_and_int32_and_int32_and_null_gives_double",
        expression={"$stdDevSamp": [1, 12, 13, None]},
        expected=6.658328118479393,
        msg=(
            "Should return the double result for int32 and int32 and int32 and null operands, "
            "giving a double result"
        ),
    ),
    ExpressionTestCase(
        "int32_and_int32_and_int32_and_nan_gives_nan",
        expression={"$stdDevSamp": [1, 12, 13, FLOAT_NAN]},
        expected=pytest.approx(FLOAT_NAN, nan_ok=True),
        msg="Should return NaN for int32 and int32 and int32 and NaN operands, giving a NaN result",
    ),
    ExpressionTestCase(
        "int32_and_expression_gives_double_zero",
        expression={"$stdDevSamp": ["$a", {"$stdDevSamp": [1, 2, 3]}]},
        doc={"a": 1},
        expected=DOUBLE_ZERO,
        msg="Should return 0.0 for int32 and expression operands, giving a double zero result",
    ),
]

STDDEVSAMP_BASIC_TESTS = (
    STDDEVSAMP_NON_FINITE_STATISTICS_BASIC_TESTS + STDDEVSAMP_OPERAND_VALUE_CLASSES_BASIC_TESTS
)


@pytest.mark.parametrize("test", pytest_params(STDDEVSAMP_BASIC_TESTS))
def test_stdDevSamp_basic(collection, test):
    """Test $stdDevSamp results for literal and field-path arguments."""
    result = execute_expression_with_insert(collection, test.expression, test.doc)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
