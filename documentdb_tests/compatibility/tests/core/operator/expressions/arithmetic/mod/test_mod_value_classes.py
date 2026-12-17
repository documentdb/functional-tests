"""
$mod results.

Tests $mod results, grouped by property: Operand Value Classes.
"""

import pytest
from bson import Int64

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
)

# Property [Operand Value Classes]: each operand and result value class gives its result type and
# value.
MOD_OPERAND_VALUE_CLASSES_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "missing_field_and_int32_gives_null",
        expression={"$mod": ["$a_absent", 12]},
        expected=None,
        msg="Should return null for missing field and int32 operands, giving a null result",
    ),
    ExpressionTestCase(
        "long_and_int32_gives_long_zero",
        expression={"$mod": [Int64(1099511627776), 1]},
        expected=Int64(0),
        msg="Should return the long 0 for long and int32 operands, giving a long zero result",
    ),
    ExpressionTestCase(
        "int32_and_double_gives_double_zero",
        expression={"$mod": [1, 0.5]},
        expected=DOUBLE_ZERO,
        msg="Should return 0.0 for int32 and double operands, giving a double zero result",
    ),
    ExpressionTestCase(
        "long_and_double_gives_double_zero",
        expression={"$mod": [Int64(12), 0.5]},
        expected=DOUBLE_ZERO,
        msg="Should return 0.0 for long and double operands, giving a double zero result",
    ),
    ExpressionTestCase(
        "double_and_double_gives_double_zero",
        expression={"$mod": [1.5, 1.5]},
        expected=DOUBLE_ZERO,
        msg="Should return 0.0 for double and double operands, giving a double zero result",
    ),
    ExpressionTestCase(
        "infinity_and_nan_gives_nan",
        expression={"$mod": [FLOAT_INFINITY, FLOAT_NAN]},
        expected=pytest.approx(FLOAT_NAN, nan_ok=True),
        msg="Should return NaN for Infinity and NaN operands, giving a NaN result",
    ),
    ExpressionTestCase(
        "nan_and_infinity_gives_nan",
        expression={"$mod": [FLOAT_NAN, FLOAT_INFINITY]},
        expected=pytest.approx(FLOAT_NAN, nan_ok=True),
        msg="Should return NaN for NaN and Infinity operands, giving a NaN result",
    ),
    ExpressionTestCase(
        "missing_field_and_nan_gives_null",
        expression={"$mod": ["$a_absent", FLOAT_NAN]},
        expected=None,
        msg="Should return null for missing field and NaN operands, giving a null result",
    ),
    ExpressionTestCase(
        "null_and_nan_gives_null",
        expression={"$mod": [None, FLOAT_NAN]},
        expected=None,
        msg="Should return null for null and NaN operands, giving a null result",
    ),
    ExpressionTestCase(
        "missing_field_and_string_gives_null",
        expression={"$mod": ["$a_absent", "fge"]},
        expected=None,
        msg="Should return null for missing field and string operands, giving a null result",
    ),
    ExpressionTestCase(
        "null_and_string_gives_null",
        expression={"$mod": [None, "fge"]},
        expected=None,
        msg="Should return null for null and string operands, giving a null result",
    ),
    ExpressionTestCase(
        "nan_and_missing_field_gives_null",
        expression={"$mod": [FLOAT_NAN, "$a_absent"]},
        expected=None,
        msg="Should return null for NaN and missing field operands, giving a null result",
    ),
    ExpressionTestCase(
        "nan_and_null_gives_null",
        expression={"$mod": [FLOAT_NAN, None]},
        expected=None,
        msg="Should return null for NaN and null operands, giving a null result",
    ),
    ExpressionTestCase(
        "int32_and_missing_field_gives_null",
        expression={"$mod": [1, "$a_absent"]},
        expected=None,
        msg="Should return null for int32 and missing field operands, giving a null result",
    ),
    ExpressionTestCase(
        "string_and_missing_field_gives_null",
        expression={"$mod": ["fge", "$a_absent"]},
        expected=None,
        msg="Should return null for string and missing field operands, giving a null result",
    ),
    ExpressionTestCase(
        "string_and_null_gives_null",
        expression={"$mod": ["fge", None]},
        expected=None,
        msg="Should return null for string and null operands, giving a null result",
    ),
    ExpressionTestCase(
        "decimal128_nan_and_decimal128_nan_gives_decimal128_nan",
        expression={"$mod": ["$a", "$a"]},
        doc={"a": DECIMAL128_NAN},
        expected=DECIMAL128_NAN,
        msg=(
            "Should return Decimal128 NaN for Decimal128 NaN and Decimal128 NaN operands, giving "
            "a Decimal128 NaN result"
        ),
    ),
]

MOD_BASIC_TESTS = MOD_OPERAND_VALUE_CLASSES_BASIC_TESTS


@pytest.mark.parametrize("test", pytest_params(MOD_BASIC_TESTS))
def test_mod_basic(collection, test):
    """Test $mod results for literal and field-path arguments."""
    result = execute_expression_with_insert(collection, test.expression, test.doc)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
