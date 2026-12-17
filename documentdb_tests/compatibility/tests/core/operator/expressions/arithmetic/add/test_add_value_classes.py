"""
$add results.

Tests $add results, grouped by property: Operand Order, Overflow Promotion, Date Before
Epoch and Operand Value Classes.
"""

from datetime import datetime, timezone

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
    DATE_EPOCH,
    DECIMAL128_INFINITY,
    DECIMAL128_NAN,
    DECIMAL128_NEGATIVE_INFINITY,
    FLOAT_INFINITY,
    FLOAT_NAN,
    FLOAT_NEGATIVE_INFINITY,
    INT64_MAX,
    INT64_MIN,
)

# Property [Operand Order]: operands of a type pair give the same result in either order and form.
ADD_OPERAND_ORDER_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "double_then_date",
        expression={"$add": [1.5, datetime(2020, 1, 1, tzinfo=timezone.utc)]},
        expected=datetime(2020, 1, 1, 0, 0, 0, 2000, tzinfo=timezone.utc),
        msg="Should return the date 2020-01-01T00:00:00.002Z for a double followed by a date",
    ),
    ExpressionTestCase(
        "double_then_date_field",
        expression={"$add": ["$a", "$d"]},
        doc={"a": 1.5, "d": datetime(2020, 1, 1, tzinfo=timezone.utc)},
        expected=datetime(2020, 1, 1, 0, 0, 0, 2000, tzinfo=timezone.utc),
        msg=(
            "Should return the date 2020-01-01T00:00:00.002Z for a double field followed by a "
            "date field"
        ),
    ),
    ExpressionTestCase(
        "long_then_date",
        expression={"$add": [Int64(1000), datetime(2020, 1, 1, tzinfo=timezone.utc)]},
        expected=datetime(2020, 1, 1, 0, 0, 1, 0, tzinfo=timezone.utc),
        msg="Should return the date 2020-01-01T00:00:01Z for a long followed by a date",
    ),
    ExpressionTestCase(
        "long_then_date_field",
        expression={"$add": ["$a", "$d"]},
        doc={"a": Int64(1000), "d": datetime(2020, 1, 1, tzinfo=timezone.utc)},
        expected=datetime(2020, 1, 1, 0, 0, 1, 0, tzinfo=timezone.utc),
        msg="Should return the date 2020-01-01T00:00:01Z for a long field followed by a date field",
    ),
    ExpressionTestCase(
        "decimal_then_date",
        expression={"$add": [Decimal128("1000"), datetime(2020, 1, 1, tzinfo=timezone.utc)]},
        expected=datetime(2020, 1, 1, 0, 0, 1, 0, tzinfo=timezone.utc),
        msg="Should return the date 2020-01-01T00:00:01Z for a Decimal128 followed by a date",
    ),
    ExpressionTestCase(
        "decimal_then_date_field",
        expression={"$add": ["$a", "$d"]},
        doc={"a": Decimal128("1000"), "d": datetime(2020, 1, 1, tzinfo=timezone.utc)},
        expected=datetime(2020, 1, 1, 0, 0, 1, 0, tzinfo=timezone.utc),
        msg=(
            "Should return the date 2020-01-01T00:00:01Z for a Decimal128 field followed by a "
            "date field"
        ),
    ),
]

# Property [Overflow Promotion]: a sum beyond the 64-bit range is a double.
ADD_OVERFLOW_PROMOTION_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "int32_and_long_max",
        expression={"$add": [1, INT64_MAX]},
        expected=9.223372036854776e18,
        msg="Should return the double result for an int32 and the largest long",
    ),
    ExpressionTestCase(
        "int32_and_long_min",
        expression={"$add": [-1, INT64_MIN]},
        expected=-9.223372036854776e18,
        msg="Should return the double result for an int32 -1 and the smallest long",
    ),
    ExpressionTestCase(
        "int32_and_long_max_field",
        expression={"$add": ["$a", "$b"]},
        doc={"a": 1, "b": INT64_MAX},
        expected=9.223372036854776e18,
        msg="Should return the double result for an int32 field and the largest long field",
    ),
    ExpressionTestCase(
        "int32_and_long_min_field",
        expression={"$add": ["$a", "$b"]},
        doc={"a": -1, "b": INT64_MIN},
        expected=-9.223372036854776e18,
        msg="Should return the double result for an int32 -1 field and the smallest long field",
    ),
]

# Property [Date Before Epoch]: a date result before the epoch is valid.
ADD_DATE_BEFORE_EPOCH_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "date_plus_long_to_last_ms_before_epoch",
        expression={"$add": [datetime(2020, 1, 1, tzinfo=timezone.utc), Int64(-1577836800001)]},
        expected=datetime(1969, 12, 31, 23, 59, 59, 999000, tzinfo=timezone.utc),
        msg=(
            "Should return the date 1969-12-31T23:59:59.999Z for a date plus a negative long that"
            " lands 1 ms before the epoch"
        ),
    ),
    ExpressionTestCase(
        "long_plus_date_to_last_ms_before_epoch",
        expression={"$add": [Int64(-1577836800001), datetime(2020, 1, 1, tzinfo=timezone.utc)]},
        expected=datetime(1969, 12, 31, 23, 59, 59, 999000, tzinfo=timezone.utc),
        msg=(
            "Should return the date 1969-12-31T23:59:59.999Z for a negative long plus a date that"
            " lands 1 ms before the epoch"
        ),
    ),
    ExpressionTestCase(
        "date_plus_long_to_epoch",
        expression={"$add": [datetime(2020, 1, 1, tzinfo=timezone.utc), Int64(-1577836800000)]},
        expected=DATE_EPOCH,
        msg=(
            "Should return the date 1970-01-01T00:00:00Z for a date plus a negative long that "
            "lands on the epoch"
        ),
    ),
    ExpressionTestCase(
        "date_plus_long_to_last_ms_before_epoch_field",
        expression={"$add": ["$d", "$n"]},
        doc={"d": datetime(2020, 1, 1, tzinfo=timezone.utc), "n": Int64(-1577836800001)},
        expected=datetime(1969, 12, 31, 23, 59, 59, 999000, tzinfo=timezone.utc),
        msg=(
            "Should return the date 1969-12-31T23:59:59.999Z for a date field plus a negative "
            "long field that lands 1 ms before the epoch"
        ),
    ),
]

# Property [Operand Value Classes]: each operand and result value class gives its result type and
# value.
ADD_OPERAND_VALUE_CLASSES_BASIC_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "int32_and_expression_gives_double",
        expression={"$add": [1, {"$stdDevSamp": "$a"}]},
        doc={"a": [12, 14, 16]},
        expected=3.0,
        msg=(
            "Should return the double result for int32 and expression operands, giving a double "
            "result"
        ),
    ),
    ExpressionTestCase(
        "double_and_decimal128_nan_gives_decimal128_nan",
        expression={"$add": ["$a", DECIMAL128_NAN]},
        doc={"a": 1.5},
        expected=DECIMAL128_NAN,
        msg=(
            "Should return Decimal128 NaN for double and Decimal128 NaN operands, giving a "
            "Decimal128 NaN result"
        ),
    ),
    ExpressionTestCase(
        "double_and_decimal128_infinity_gives_decimal128_infinity",
        expression={"$add": ["$a", DECIMAL128_INFINITY]},
        doc={"a": 1.5},
        expected=DECIMAL128_INFINITY,
        msg=(
            "Should return Decimal128 Infinity for double and Decimal128 Infinity operands, "
            "giving a Decimal128 Infinity result"
        ),
    ),
    ExpressionTestCase(
        "dbl_and_dec_neg_inf_gives_dec_neg_inf",
        expression={"$add": ["$a", DECIMAL128_NEGATIVE_INFINITY]},
        doc={"a": 1.5},
        expected=DECIMAL128_NEGATIVE_INFINITY,
        msg=(
            "Should return Decimal128 -Infinity for double and Decimal128 -Infinity operands, "
            "giving a Decimal128 -Infinity result"
        ),
    ),
    ExpressionTestCase(
        "int32_zero_and_decimal128_nan_gives_decimal128_nan",
        expression={"$add": ["$a", DECIMAL128_NAN]},
        doc={"a": 0},
        expected=DECIMAL128_NAN,
        msg=(
            "Should return Decimal128 NaN for int32 zero and Decimal128 NaN operands, giving a "
            "Decimal128 NaN result"
        ),
    ),
    ExpressionTestCase(
        "int32_zero_and_decimal128_infinity_gives_decimal128_infinity",
        expression={"$add": ["$a", DECIMAL128_INFINITY]},
        doc={"a": 0},
        expected=DECIMAL128_INFINITY,
        msg=(
            "Should return Decimal128 Infinity for int32 zero and Decimal128 Infinity operands, "
            "giving a Decimal128 Infinity result"
        ),
    ),
    ExpressionTestCase(
        "int32_zero_and_dec_neg_inf_gives_dec_neg_inf",
        expression={"$add": ["$a", DECIMAL128_NEGATIVE_INFINITY]},
        doc={"a": 0},
        expected=DECIMAL128_NEGATIVE_INFINITY,
        msg=(
            "Should return Decimal128 -Infinity for int32 zero and Decimal128 -Infinity operands,"
            " giving a Decimal128 -Infinity result"
        ),
    ),
    ExpressionTestCase(
        "int32_and_decimal128_nan_gives_decimal128_nan",
        expression={"$add": ["$a", DECIMAL128_NAN]},
        doc={"a": 22},
        expected=DECIMAL128_NAN,
        msg=(
            "Should return Decimal128 NaN for int32 and Decimal128 NaN operands, giving a "
            "Decimal128 NaN result"
        ),
    ),
    ExpressionTestCase(
        "int32_and_decimal128_infinity_gives_decimal128_infinity",
        expression={"$add": ["$a", DECIMAL128_INFINITY]},
        doc={"a": 22},
        expected=DECIMAL128_INFINITY,
        msg=(
            "Should return Decimal128 Infinity for int32 and Decimal128 Infinity operands, giving"
            " a Decimal128 Infinity result"
        ),
    ),
    ExpressionTestCase(
        "int32_and_dec_neg_inf_gives_dec_neg_inf",
        expression={"$add": ["$a", DECIMAL128_NEGATIVE_INFINITY]},
        doc={"a": 22},
        expected=DECIMAL128_NEGATIVE_INFINITY,
        msg=(
            "Should return Decimal128 -Infinity for int32 and Decimal128 -Infinity operands, "
            "giving a Decimal128 -Infinity result"
        ),
    ),
    ExpressionTestCase(
        "nan_and_decimal128_nan_gives_decimal128_nan",
        expression={"$add": ["$a", DECIMAL128_NAN]},
        doc={"a": FLOAT_NAN},
        expected=DECIMAL128_NAN,
        msg=(
            "Should return Decimal128 NaN for NaN and Decimal128 NaN operands, giving a "
            "Decimal128 NaN result"
        ),
    ),
    ExpressionTestCase(
        "infinity_and_decimal128_infinity_gives_decimal128_infinity",
        expression={"$add": ["$a", DECIMAL128_INFINITY]},
        doc={"a": FLOAT_INFINITY},
        expected=DECIMAL128_INFINITY,
        msg=(
            "Should return Decimal128 Infinity for Infinity and Decimal128 Infinity operands, "
            "giving a Decimal128 Infinity result"
        ),
    ),
    ExpressionTestCase(
        "neg_inf_and_dec_neg_inf_gives_dec_neg_inf",
        expression={"$add": ["$a", DECIMAL128_NEGATIVE_INFINITY]},
        doc={"a": FLOAT_NEGATIVE_INFINITY},
        expected=DECIMAL128_NEGATIVE_INFINITY,
        msg=(
            "Should return Decimal128 -Infinity for -Infinity and Decimal128 -Infinity operands, "
            "giving a Decimal128 -Infinity result"
        ),
    ),
    ExpressionTestCase(
        "infinity_and_decimal128_gives_decimal128_infinity",
        expression={"$add": ["$a", Decimal128("1")]},
        doc={"a": FLOAT_INFINITY},
        expected=DECIMAL128_INFINITY,
        msg=(
            "Should return Decimal128 Infinity for Infinity and Decimal128 operands, giving a "
            "Decimal128 Infinity result"
        ),
    ),
    ExpressionTestCase(
        "negative_infinity_and_decimal128_gives_decimal128_negative_infinity",
        expression={"$add": ["$a", Decimal128("1")]},
        doc={"a": FLOAT_NEGATIVE_INFINITY},
        expected=DECIMAL128_NEGATIVE_INFINITY,
        msg=(
            "Should return Decimal128 -Infinity for -Infinity and Decimal128 operands, giving a "
            "Decimal128 -Infinity result"
        ),
    ),
    ExpressionTestCase(
        "long_and_decimal128_nan_gives_decimal128_nan",
        expression={"$add": ["$a", DECIMAL128_NAN]},
        doc={"a": Int64(7)},
        expected=DECIMAL128_NAN,
        msg=(
            "Should return Decimal128 NaN for long and Decimal128 NaN operands, giving a "
            "Decimal128 NaN result"
        ),
    ),
    ExpressionTestCase(
        "long_and_decimal128_infinity_gives_decimal128_infinity",
        expression={"$add": ["$a", DECIMAL128_INFINITY]},
        doc={"a": Int64(7)},
        expected=DECIMAL128_INFINITY,
        msg=(
            "Should return Decimal128 Infinity for long and Decimal128 Infinity operands, giving "
            "a Decimal128 Infinity result"
        ),
    ),
    ExpressionTestCase(
        "long_and_decimal128_negative_infinity_gives_decimal128_negative_infinity",
        expression={"$add": ["$a", DECIMAL128_NEGATIVE_INFINITY]},
        doc={"a": Int64(7)},
        expected=DECIMAL128_NEGATIVE_INFINITY,
        msg=(
            "Should return Decimal128 -Infinity for long and Decimal128 -Infinity operands, "
            "giving a Decimal128 -Infinity result"
        ),
    ),
    ExpressionTestCase(
        "long_and_nan_gives_nan",
        expression={"$add": ["$a", FLOAT_NAN]},
        doc={"a": Int64(7)},
        expected=pytest.approx(FLOAT_NAN, nan_ok=True),
        msg="Should return NaN for long and NaN operands, giving a NaN result",
    ),
    ExpressionTestCase(
        "long_and_infinity_gives_infinity",
        expression={"$add": ["$a", FLOAT_INFINITY]},
        doc={"a": Int64(7)},
        expected=FLOAT_INFINITY,
        msg="Should return Infinity for long and Infinity operands, giving an Infinity result",
    ),
    ExpressionTestCase(
        "long_and_negative_infinity_gives_negative_infinity",
        expression={"$add": ["$a", FLOAT_NEGATIVE_INFINITY]},
        doc={"a": Int64(7)},
        expected=FLOAT_NEGATIVE_INFINITY,
        msg="Should return -Infinity for long and -Infinity operands, giving a -Infinity result",
    ),
    ExpressionTestCase(
        "int32_and_nan_gives_nan",
        expression={"$add": ["$a", FLOAT_NAN]},
        doc={"a": 15},
        expected=pytest.approx(FLOAT_NAN, nan_ok=True),
        msg="Should return NaN for int32 and NaN operands, giving a NaN result",
    ),
    ExpressionTestCase(
        "int32_and_infinity_gives_infinity",
        expression={"$add": ["$a", FLOAT_INFINITY]},
        doc={"a": 15},
        expected=FLOAT_INFINITY,
        msg="Should return Infinity for int32 and Infinity operands, giving an Infinity result",
    ),
    ExpressionTestCase(
        "int32_and_negative_infinity_gives_negative_infinity",
        expression={"$add": ["$a", FLOAT_NEGATIVE_INFINITY]},
        doc={"a": 15},
        expected=FLOAT_NEGATIVE_INFINITY,
        msg="Should return -Infinity for int32 and -Infinity operands, giving a -Infinity result",
    ),
]

ADD_BASIC_TESTS = (
    ADD_OPERAND_ORDER_BASIC_TESTS
    + ADD_OVERFLOW_PROMOTION_BASIC_TESTS
    + ADD_DATE_BEFORE_EPOCH_BASIC_TESTS
    + ADD_OPERAND_VALUE_CLASSES_BASIC_TESTS
)


@pytest.mark.parametrize("test", pytest_params(ADD_BASIC_TESTS))
def test_add_basic(collection, test):
    """Test $add results for literal and field-path arguments."""
    result = execute_expression_with_insert(collection, test.expression, test.doc)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
