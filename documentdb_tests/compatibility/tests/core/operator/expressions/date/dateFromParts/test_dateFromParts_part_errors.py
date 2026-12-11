"""
$dateFromParts errors.

Tests that $dateFromParts rejects a second or millisecond that overflows the date (159),
a part outside the 16-bit range (31034), an isoWeekYear outside [1, 9999] (31095),
calendar and ISO fields mixed with a year (40489), a part that does not evaluate to an
integer (40515), a year outside [1, 9999], negative zero included (40523) and calendar
fields mixed with an isoWeekYear (40525).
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
from documentdb_tests.framework.error_codes import (
    DATEFROMPARTS_FIELD_OUT_OF_RANGE_ERROR,
    DATEFROMPARTS_INVALID_TYPE_ERROR,
    DATEFROMPARTS_ISO_WEEK_YEAR_OUT_OF_RANGE_ERROR,
    DATEFROMPARTS_MIXING_ERROR,
    DATEFROMPARTS_MIXING_ISO_WITH_CALENDAR_ERROR,
    DATEFROMPARTS_YEAR_OUT_OF_RANGE_ERROR,
    DURATION_OVERFLOW_ERROR,
)
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_constants import (
    DECIMAL128_INFINITY,
    DECIMAL128_INT64_MAX,
    DECIMAL128_NAN,
    DECIMAL128_NEGATIVE_INFINITY,
    DECIMAL128_NEGATIVE_ZERO,
    DECIMAL128_TWO_AND_HALF,
    DOUBLE_FROM_INT64_MAX,
    DOUBLE_NEGATIVE_ZERO,
    FLOAT_INFINITY,
    FLOAT_NAN,
    FLOAT_NEGATIVE_INFINITY,
    INT16_OVERFLOW,
    INT16_UNDERFLOW,
    INT32_MAX,
    INT32_OVERFLOW,
    INT64_MAX,
    INT64_MIN,
)

# Property [Invalid Numeric Year]: a non-integral, NaN, or infinite year is rejected.
DATEFROMPARTS_INVALID_NUMERIC_YEAR_ERRORS_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "decimal128_fractional_year_literal",
        expression={"$dateFromParts": {"year": DECIMAL128_TWO_AND_HALF}},
        error_code=DATEFROMPARTS_INVALID_TYPE_ERROR,
        msg="Should reject a fractional Decimal128 year (literal form) with error 40515",
    ),
    ExpressionTestCase(
        "decimal128_fractional_year_field",
        expression={"$dateFromParts": {"year": "$v"}},
        doc={"v": DECIMAL128_TWO_AND_HALF},
        error_code=DATEFROMPARTS_INVALID_TYPE_ERROR,
        msg="Should reject a fractional Decimal128 year (field form) with error 40515",
    ),
    ExpressionTestCase(
        "year_fractional_double_literal",
        expression={"$dateFromParts": {"year": 2019.5}},
        error_code=DATEFROMPARTS_INVALID_TYPE_ERROR,
        msg="Should reject a fractional double year (literal form) with error 40515",
    ),
    ExpressionTestCase(
        "year_nan_literal",
        expression={"$dateFromParts": {"year": FLOAT_NAN}},
        error_code=DATEFROMPARTS_INVALID_TYPE_ERROR,
        msg="Should reject a NaN double year (literal form) with error 40515",
    ),
    ExpressionTestCase(
        "year_infinity_literal",
        expression={"$dateFromParts": {"year": FLOAT_INFINITY}},
        error_code=DATEFROMPARTS_INVALID_TYPE_ERROR,
        msg="Should reject an infinite double year (literal form) with error 40515",
    ),
    ExpressionTestCase(
        "year_negative_infinity_literal",
        expression={"$dateFromParts": {"year": FLOAT_NEGATIVE_INFINITY}},
        error_code=DATEFROMPARTS_INVALID_TYPE_ERROR,
        msg="Should reject a negative infinite double year (literal form) with error 40515",
    ),
    ExpressionTestCase(
        "year_decimal128_nan_literal",
        expression={"$dateFromParts": {"year": DECIMAL128_NAN}},
        error_code=DATEFROMPARTS_INVALID_TYPE_ERROR,
        msg="Should reject a Decimal128 NaN year (literal form) with error 40515",
    ),
    ExpressionTestCase(
        "year_decimal128_infinity_literal",
        expression={"$dateFromParts": {"year": DECIMAL128_INFINITY}},
        error_code=DATEFROMPARTS_INVALID_TYPE_ERROR,
        msg="Should reject an infinite Decimal128 year (literal form) with error 40515",
    ),
    ExpressionTestCase(
        "year_decimal128_negative_infinity_literal",
        expression={"$dateFromParts": {"year": DECIMAL128_NEGATIVE_INFINITY}},
        error_code=DATEFROMPARTS_INVALID_TYPE_ERROR,
        msg="Should reject a negative infinite Decimal128 year (literal form) with error 40515",
    ),
]

# Property [Year Range]: a year outside [1, 9999] is rejected, negative zero included.
DATEFROMPARTS_YEAR_RANGE_ERRORS_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "year_negative_zero_literal",
        expression={"$dateFromParts": {"year": DOUBLE_NEGATIVE_ZERO}},
        error_code=DATEFROMPARTS_YEAR_OUT_OF_RANGE_ERROR,
        msg="Should reject a double negative zero year (literal form) with error 40523",
    ),
    ExpressionTestCase(
        "year_decimal128_negative_zero_literal",
        expression={"$dateFromParts": {"year": DECIMAL128_NEGATIVE_ZERO}},
        error_code=DATEFROMPARTS_YEAR_OUT_OF_RANGE_ERROR,
        msg="Should reject a Decimal128 negative zero year (literal form) with error 40523",
    ),
    ExpressionTestCase(
        "year_zero_literal",
        expression={"$dateFromParts": {"year": 0}},
        error_code=DATEFROMPARTS_YEAR_OUT_OF_RANGE_ERROR,
        msg="Should reject a year of 0 (literal form) with error 40523",
    ),
    ExpressionTestCase(
        "year_10000_literal",
        expression={"$dateFromParts": {"year": 10000}},
        error_code=DATEFROMPARTS_YEAR_OUT_OF_RANGE_ERROR,
        msg="Should reject a year of 10000 (literal form) with error 40523",
    ),
]

# Property [Non-Integral Optional Field]: a non-integral double or Decimal128 optional field is
# rejected.
DATEFROMPARTS_NON_INTEGRAL_OPTIONAL_FIELD_ERRORS_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "decimal128_fractional_day_literal",
        expression={"$dateFromParts": {"year": 2020, "day": DECIMAL128_TWO_AND_HALF}},
        error_code=DATEFROMPARTS_INVALID_TYPE_ERROR,
        msg="Should reject a fractional Decimal128 day (literal form) with error 40515",
    ),
    ExpressionTestCase(
        "decimal128_fractional_day_field",
        expression={"$dateFromParts": {"year": 2020, "day": "$v"}},
        doc={"v": DECIMAL128_TWO_AND_HALF},
        error_code=DATEFROMPARTS_INVALID_TYPE_ERROR,
        msg="Should reject a fractional Decimal128 day (field form) with error 40515",
    ),
    ExpressionTestCase(
        "decimal128_fractional_hour_literal",
        expression={"$dateFromParts": {"year": 2020, "hour": DECIMAL128_TWO_AND_HALF}},
        error_code=DATEFROMPARTS_INVALID_TYPE_ERROR,
        msg="Should reject a fractional Decimal128 hour (literal form) with error 40515",
    ),
    ExpressionTestCase(
        "decimal128_fractional_hour_field",
        expression={"$dateFromParts": {"year": 2020, "hour": "$v"}},
        doc={"v": DECIMAL128_TWO_AND_HALF},
        error_code=DATEFROMPARTS_INVALID_TYPE_ERROR,
        msg="Should reject a fractional Decimal128 hour (field form) with error 40515",
    ),
    ExpressionTestCase(
        "decimal128_fractional_minute_literal",
        expression={"$dateFromParts": {"year": 2020, "minute": DECIMAL128_TWO_AND_HALF}},
        error_code=DATEFROMPARTS_INVALID_TYPE_ERROR,
        msg="Should reject a fractional Decimal128 minute (literal form) with error 40515",
    ),
    ExpressionTestCase(
        "decimal128_fractional_minute_field",
        expression={"$dateFromParts": {"year": 2020, "minute": "$v"}},
        doc={"v": DECIMAL128_TWO_AND_HALF},
        error_code=DATEFROMPARTS_INVALID_TYPE_ERROR,
        msg="Should reject a fractional Decimal128 minute (field form) with error 40515",
    ),
    ExpressionTestCase(
        "decimal128_fractional_second_literal",
        expression={"$dateFromParts": {"year": 2020, "second": DECIMAL128_TWO_AND_HALF}},
        error_code=DATEFROMPARTS_INVALID_TYPE_ERROR,
        msg="Should reject a fractional Decimal128 second (literal form) with error 40515",
    ),
    ExpressionTestCase(
        "decimal128_fractional_second_field",
        expression={"$dateFromParts": {"year": 2020, "second": "$v"}},
        doc={"v": DECIMAL128_TWO_AND_HALF},
        error_code=DATEFROMPARTS_INVALID_TYPE_ERROR,
        msg="Should reject a fractional Decimal128 second (field form) with error 40515",
    ),
    ExpressionTestCase(
        "decimal128_fractional_millisecond_literal",
        expression={"$dateFromParts": {"year": 2020, "millisecond": DECIMAL128_TWO_AND_HALF}},
        error_code=DATEFROMPARTS_INVALID_TYPE_ERROR,
        msg="Should reject a fractional Decimal128 millisecond (literal form) with error 40515",
    ),
    ExpressionTestCase(
        "decimal128_fractional_millisecond_field",
        expression={"$dateFromParts": {"year": 2020, "millisecond": "$v"}},
        doc={"v": DECIMAL128_TWO_AND_HALF},
        error_code=DATEFROMPARTS_INVALID_TYPE_ERROR,
        msg="Should reject a fractional Decimal128 millisecond (field form) with error 40515",
    ),
    ExpressionTestCase(
        "decimal128_fractional_month_literal",
        expression={"$dateFromParts": {"year": 2020, "month": DECIMAL128_TWO_AND_HALF}},
        error_code=DATEFROMPARTS_INVALID_TYPE_ERROR,
        msg="Should reject a fractional Decimal128 month (literal form) with error 40515",
    ),
    ExpressionTestCase(
        "decimal128_fractional_month_field",
        expression={"$dateFromParts": {"year": 2020, "month": "$v"}},
        doc={"v": DECIMAL128_TWO_AND_HALF},
        error_code=DATEFROMPARTS_INVALID_TYPE_ERROR,
        msg="Should reject a fractional Decimal128 month (field form) with error 40515",
    ),
    ExpressionTestCase(
        "decimal128_fractional_isoWeekYear",
        expression={"$dateFromParts": {"isoWeekYear": Decimal128("2020.5")}},
        error_code=DATEFROMPARTS_INVALID_TYPE_ERROR,
        msg="Should reject a fractional Decimal128 isoWeekYear with error 40515",
    ),
    ExpressionTestCase(
        "decimal128_fractional_isoWeek",
        expression={"$dateFromParts": {"isoWeekYear": 2020, "isoWeek": DECIMAL128_TWO_AND_HALF}},
        error_code=DATEFROMPARTS_INVALID_TYPE_ERROR,
        msg="Should reject a fractional Decimal128 isoWeek with error 40515",
    ),
    ExpressionTestCase(
        "decimal128_fractional_isoDayOfWeek",
        expression={
            "$dateFromParts": {"isoWeekYear": 2020, "isoDayOfWeek": DECIMAL128_TWO_AND_HALF}
        },
        error_code=DATEFROMPARTS_INVALID_TYPE_ERROR,
        msg="Should reject a fractional Decimal128 isoDayOfWeek with error 40515",
    ),
    ExpressionTestCase(
        "iso_hour_decimal128_fractional",
        expression={"$dateFromParts": {"isoWeekYear": 2020, "hour": "$v"}},
        doc={"v": DECIMAL128_TWO_AND_HALF},
        error_code=DATEFROMPARTS_INVALID_TYPE_ERROR,
        msg="Should reject a fractional Decimal128 hour with an ISO date with error 40515",
    ),
    ExpressionTestCase(
        "decimal128_fractional_isoWeekYear_field",
        expression={"$dateFromParts": {"isoWeekYear": "$v"}},
        doc={"v": Decimal128("2020.5")},
        error_code=DATEFROMPARTS_INVALID_TYPE_ERROR,
        msg="Should reject a fractional Decimal128 isoWeekYear (field form) with error 40515",
    ),
    ExpressionTestCase(
        "decimal128_fractional_isoWeek_field",
        expression={"$dateFromParts": {"isoWeekYear": 2020, "isoWeek": "$v"}},
        doc={"v": DECIMAL128_TWO_AND_HALF},
        error_code=DATEFROMPARTS_INVALID_TYPE_ERROR,
        msg="Should reject a fractional Decimal128 isoWeek (field form) with error 40515",
    ),
    ExpressionTestCase(
        "decimal128_fractional_isoDayOfWeek_field",
        expression={"$dateFromParts": {"isoWeekYear": 2020, "isoDayOfWeek": "$v"}},
        doc={"v": DECIMAL128_TWO_AND_HALF},
        error_code=DATEFROMPARTS_INVALID_TYPE_ERROR,
        msg="Should reject a fractional Decimal128 isoDayOfWeek (field form) with error 40515",
    ),
    ExpressionTestCase(
        "iso_hour_decimal128_fractional_literal",
        expression={"$dateFromParts": {"isoWeekYear": 2020, "hour": DECIMAL128_TWO_AND_HALF}},
        error_code=DATEFROMPARTS_INVALID_TYPE_ERROR,
        msg=(
            "Should reject a fractional Decimal128 hour with an ISO date (literal form) with "
            "error 40515"
        ),
    ),
]

# Property [Out-of-Range Integer Conversion]: an optional field outside the 32-bit integer range is
# rejected as out of range.
DATEFROMPARTS_OUT_OF_RANGE_INTEGER_CONVERSION_ERRORS_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "day_long_above_int32_literal",
        expression={"$dateFromParts": {"year": 2020, "day": Int64(INT32_OVERFLOW)}},
        error_code=DATEFROMPARTS_FIELD_OUT_OF_RANGE_ERROR,
        msg="Should reject a day long just above the 32-bit range (literal form) with error 31034",
    ),
    ExpressionTestCase(
        "day_long_above_int32_field",
        expression={"$dateFromParts": {"year": 2020, "day": "$v"}},
        doc={"v": Int64(INT32_OVERFLOW)},
        error_code=DATEFROMPARTS_FIELD_OUT_OF_RANGE_ERROR,
        msg="Should reject a day long just above the 32-bit range (field form) with error 31034",
    ),
    ExpressionTestCase(
        "day_double_above_int32",
        expression={"$dateFromParts": {"year": 2020, "day": float(INT32_OVERFLOW)}},
        error_code=DATEFROMPARTS_FIELD_OUT_OF_RANGE_ERROR,
        msg="Should reject a day double just above the 32-bit range with error 31034",
    ),
    ExpressionTestCase(
        "day_long_max",
        expression={"$dateFromParts": {"year": 2020, "day": INT64_MAX}},
        error_code=DATEFROMPARTS_FIELD_OUT_OF_RANGE_ERROR,
        msg="Should reject a day of the largest long with error 31034",
    ),
    ExpressionTestCase(
        "day_double_int64_min",
        expression={"$dateFromParts": {"year": 2020, "day": float(INT64_MIN)}},
        error_code=DATEFROMPARTS_FIELD_OUT_OF_RANGE_ERROR,
        msg="Should reject a day double equal to the smallest long with error 31034",
    ),
    ExpressionTestCase(
        "month_long_above_int32",
        expression={"$dateFromParts": {"year": 2020, "month": Int64(INT32_OVERFLOW)}},
        error_code=DATEFROMPARTS_FIELD_OUT_OF_RANGE_ERROR,
        msg="Should reject a month long just above the 32-bit range with error 31034",
    ),
    ExpressionTestCase(
        "day_double_above_int32_field",
        expression={"$dateFromParts": {"year": 2020, "day": "$v"}},
        doc={"v": float(INT32_OVERFLOW)},
        error_code=DATEFROMPARTS_FIELD_OUT_OF_RANGE_ERROR,
        msg="Should reject a day double just above the 32-bit range (field form) with error 31034",
    ),
    ExpressionTestCase(
        "day_long_max_field",
        expression={"$dateFromParts": {"year": 2020, "day": "$v"}},
        doc={"v": INT64_MAX},
        error_code=DATEFROMPARTS_FIELD_OUT_OF_RANGE_ERROR,
        msg="Should reject a day of the largest long (field form) with error 31034",
    ),
    ExpressionTestCase(
        "day_double_int64_min_field",
        expression={"$dateFromParts": {"year": 2020, "day": "$v"}},
        doc={"v": float(INT64_MIN)},
        error_code=DATEFROMPARTS_FIELD_OUT_OF_RANGE_ERROR,
        msg="Should reject a day double equal to the smallest long (field form) with error 31034",
    ),
    ExpressionTestCase(
        "month_long_above_int32_field",
        expression={"$dateFromParts": {"year": 2020, "month": "$v"}},
        doc={"v": Int64(INT32_OVERFLOW)},
        error_code=DATEFROMPARTS_FIELD_OUT_OF_RANGE_ERROR,
        msg="Should reject a month long just above the 32-bit range (field form) with error 31034",
    ),
    ExpressionTestCase(
        "month_double_above_int32",
        expression={"$dateFromParts": {"year": 2020, "month": float(INT32_OVERFLOW)}},
        error_code=DATEFROMPARTS_FIELD_OUT_OF_RANGE_ERROR,
        msg="Should reject a month double just above the 32-bit range with error 31034",
    ),
    ExpressionTestCase(
        "hour_long_above_int32",
        expression={"$dateFromParts": {"year": 2020, "hour": Int64(INT32_OVERFLOW)}},
        error_code=DATEFROMPARTS_FIELD_OUT_OF_RANGE_ERROR,
        msg="Should reject an hour long just above the 32-bit range with error 31034",
    ),
    ExpressionTestCase(
        "hour_double_above_int32",
        expression={"$dateFromParts": {"year": 2020, "hour": float(INT32_OVERFLOW)}},
        error_code=DATEFROMPARTS_FIELD_OUT_OF_RANGE_ERROR,
        msg="Should reject an hour double just above the 32-bit range with error 31034",
    ),
    ExpressionTestCase(
        "minute_long_above_int32",
        expression={"$dateFromParts": {"year": 2020, "minute": Int64(INT32_OVERFLOW)}},
        error_code=DATEFROMPARTS_FIELD_OUT_OF_RANGE_ERROR,
        msg="Should reject a minute long just above the 32-bit range with error 31034",
    ),
    ExpressionTestCase(
        "minute_double_above_int32",
        expression={"$dateFromParts": {"year": 2020, "minute": float(INT32_OVERFLOW)}},
        error_code=DATEFROMPARTS_FIELD_OUT_OF_RANGE_ERROR,
        msg="Should reject a minute double just above the 32-bit range with error 31034",
    ),
    ExpressionTestCase(
        "isoWeek_long_above_int32",
        expression={"$dateFromParts": {"isoWeekYear": 2020, "isoWeek": Int64(INT32_OVERFLOW)}},
        error_code=DATEFROMPARTS_FIELD_OUT_OF_RANGE_ERROR,
        msg="Should reject an isoWeek long just above the 32-bit range with error 31034",
    ),
    ExpressionTestCase(
        "isoWeek_double_above_int32",
        expression={"$dateFromParts": {"isoWeekYear": 2020, "isoWeek": float(INT32_OVERFLOW)}},
        error_code=DATEFROMPARTS_FIELD_OUT_OF_RANGE_ERROR,
        msg="Should reject an isoWeek double just above the 32-bit range with error 31034",
    ),
    ExpressionTestCase(
        "isoDayOfWeek_long_above_int32",
        expression={"$dateFromParts": {"isoWeekYear": 2020, "isoDayOfWeek": Int64(INT32_OVERFLOW)}},
        error_code=DATEFROMPARTS_FIELD_OUT_OF_RANGE_ERROR,
        msg="Should reject an isoDayOfWeek long just above the 32-bit range with error 31034",
    ),
    ExpressionTestCase(
        "isoDayOfWeek_double_above_int32",
        expression={"$dateFromParts": {"isoWeekYear": 2020, "isoDayOfWeek": float(INT32_OVERFLOW)}},
        error_code=DATEFROMPARTS_FIELD_OUT_OF_RANGE_ERROR,
        msg="Should reject an isoDayOfWeek double just above the 32-bit range with error 31034",
    ),
    ExpressionTestCase(
        "isoWeekYear_double_above_int32",
        expression={"$dateFromParts": {"isoWeekYear": float(INT32_OVERFLOW)}},
        error_code=DATEFROMPARTS_ISO_WEEK_YEAR_OUT_OF_RANGE_ERROR,
        msg="Should reject an isoWeekYear double just above the 32-bit range with error 31095",
    ),
]

# Property [Field Range]: month, day, hour, minute, isoWeek and isoDayOfWeek accept [-32768, 32767]
# and reject values outside it.
DATEFROMPARTS_FIELD_RANGE_ERRORS_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "month_above_range_literal",
        expression={"$dateFromParts": {"year": 2020, "month": INT16_OVERFLOW}},
        error_code=DATEFROMPARTS_FIELD_OUT_OF_RANGE_ERROR,
        msg="Should reject a month one above the 16-bit range (literal form) with error 31034",
    ),
    ExpressionTestCase(
        "month_above_range_field",
        expression={"$dateFromParts": {"year": 2020, "month": "$v"}},
        doc={"v": INT16_OVERFLOW},
        error_code=DATEFROMPARTS_FIELD_OUT_OF_RANGE_ERROR,
        msg="Should reject a month one above the 16-bit range (field form) with error 31034",
    ),
    ExpressionTestCase(
        "month_below_range",
        expression={"$dateFromParts": {"year": 2020, "month": INT16_UNDERFLOW}},
        error_code=DATEFROMPARTS_FIELD_OUT_OF_RANGE_ERROR,
        msg="Should reject a month one below the 16-bit range with error 31034",
    ),
    ExpressionTestCase(
        "day_above_range_literal",
        expression={"$dateFromParts": {"year": 2020, "day": INT16_OVERFLOW}},
        error_code=DATEFROMPARTS_FIELD_OUT_OF_RANGE_ERROR,
        msg="Should reject a day one above the 16-bit range (literal form) with error 31034",
    ),
    ExpressionTestCase(
        "day_above_range_field",
        expression={"$dateFromParts": {"year": 2020, "day": "$v"}},
        doc={"v": INT16_OVERFLOW},
        error_code=DATEFROMPARTS_FIELD_OUT_OF_RANGE_ERROR,
        msg="Should reject a day one above the 16-bit range (field form) with error 31034",
    ),
    ExpressionTestCase(
        "day_below_range",
        expression={"$dateFromParts": {"year": 2020, "day": INT16_UNDERFLOW}},
        error_code=DATEFROMPARTS_FIELD_OUT_OF_RANGE_ERROR,
        msg="Should reject a day one below the 16-bit range with error 31034",
    ),
    ExpressionTestCase(
        "hour_above_range_literal",
        expression={"$dateFromParts": {"year": 2020, "hour": INT16_OVERFLOW}},
        error_code=DATEFROMPARTS_FIELD_OUT_OF_RANGE_ERROR,
        msg="Should reject an hour one above the 16-bit range (literal form) with error 31034",
    ),
    ExpressionTestCase(
        "hour_above_range_field",
        expression={"$dateFromParts": {"year": 2020, "hour": "$v"}},
        doc={"v": INT16_OVERFLOW},
        error_code=DATEFROMPARTS_FIELD_OUT_OF_RANGE_ERROR,
        msg="Should reject an hour one above the 16-bit range (field form) with error 31034",
    ),
    ExpressionTestCase(
        "hour_below_range",
        expression={"$dateFromParts": {"year": 2020, "hour": INT16_UNDERFLOW}},
        error_code=DATEFROMPARTS_FIELD_OUT_OF_RANGE_ERROR,
        msg="Should reject an hour one below the 16-bit range with error 31034",
    ),
    ExpressionTestCase(
        "minute_above_range_literal",
        expression={"$dateFromParts": {"year": 2020, "minute": INT16_OVERFLOW}},
        error_code=DATEFROMPARTS_FIELD_OUT_OF_RANGE_ERROR,
        msg="Should reject a minute one above the 16-bit range (literal form) with error 31034",
    ),
    ExpressionTestCase(
        "minute_above_range_field",
        expression={"$dateFromParts": {"year": 2020, "minute": "$v"}},
        doc={"v": INT16_OVERFLOW},
        error_code=DATEFROMPARTS_FIELD_OUT_OF_RANGE_ERROR,
        msg="Should reject a minute one above the 16-bit range (field form) with error 31034",
    ),
    ExpressionTestCase(
        "minute_below_range",
        expression={"$dateFromParts": {"year": 2020, "minute": INT16_UNDERFLOW}},
        error_code=DATEFROMPARTS_FIELD_OUT_OF_RANGE_ERROR,
        msg="Should reject a minute one below the 16-bit range with error 31034",
    ),
    ExpressionTestCase(
        "month_int32_max",
        expression={"$dateFromParts": {"year": 2020, "month": INT32_MAX}},
        error_code=DATEFROMPARTS_FIELD_OUT_OF_RANGE_ERROR,
        msg="Should reject a month of the largest int with error 31034",
    ),
    ExpressionTestCase(
        "month_decimal128_above_range",
        expression={"$dateFromParts": {"year": 2020, "month": Decimal128(str(INT16_OVERFLOW))}},
        error_code=DATEFROMPARTS_FIELD_OUT_OF_RANGE_ERROR,
        msg="Should reject a Decimal128 month one above the 16-bit range with error 31034",
    ),
    ExpressionTestCase(
        "iso_hour_above_range",
        expression={"$dateFromParts": {"isoWeekYear": 2020, "hour": "$v"}},
        doc={"v": INT16_OVERFLOW},
        error_code=DATEFROMPARTS_FIELD_OUT_OF_RANGE_ERROR,
        msg="Should reject an hour one above the 16-bit range with an ISO date with error 31034",
    ),
    ExpressionTestCase(
        "iso_minute_above_range",
        expression={"$dateFromParts": {"isoWeekYear": 2020, "minute": "$v"}},
        doc={"v": INT16_OVERFLOW},
        error_code=DATEFROMPARTS_FIELD_OUT_OF_RANGE_ERROR,
        msg="Should reject a minute one above the 16-bit range with an ISO date with error 31034",
    ),
    ExpressionTestCase(
        "isoWeek_above_range",
        expression={"$dateFromParts": {"isoWeekYear": 2020, "isoWeek": INT16_OVERFLOW}},
        error_code=DATEFROMPARTS_FIELD_OUT_OF_RANGE_ERROR,
        msg="Should reject an isoWeek one above the 16-bit range with error 31034",
    ),
    ExpressionTestCase(
        "isoDayOfWeek_below_range",
        expression={"$dateFromParts": {"isoWeekYear": 2020, "isoDayOfWeek": INT16_UNDERFLOW}},
        error_code=DATEFROMPARTS_FIELD_OUT_OF_RANGE_ERROR,
        msg="Should reject an isoDayOfWeek one below the 16-bit range with error 31034",
    ),
    ExpressionTestCase(
        "isoWeek_below_range",
        expression={"$dateFromParts": {"isoWeekYear": 2020, "isoWeek": INT16_UNDERFLOW}},
        error_code=DATEFROMPARTS_FIELD_OUT_OF_RANGE_ERROR,
        msg="Should reject an isoWeek below the 16-bit range with error 31034",
    ),
    ExpressionTestCase(
        "isoDayOfWeek_above_range",
        expression={"$dateFromParts": {"isoWeekYear": 2020, "isoDayOfWeek": INT16_OVERFLOW}},
        error_code=DATEFROMPARTS_FIELD_OUT_OF_RANGE_ERROR,
        msg="Should reject an isoDayOfWeek above the 16-bit range with error 31034",
    ),
    ExpressionTestCase(
        "month_below_range_field",
        expression={"$dateFromParts": {"year": 2020, "month": "$v"}},
        doc={"v": INT16_UNDERFLOW},
        error_code=DATEFROMPARTS_FIELD_OUT_OF_RANGE_ERROR,
        msg="Should reject a month one below the 16-bit range (field form) with error 31034",
    ),
    ExpressionTestCase(
        "day_below_range_field",
        expression={"$dateFromParts": {"year": 2020, "day": "$v"}},
        doc={"v": INT16_UNDERFLOW},
        error_code=DATEFROMPARTS_FIELD_OUT_OF_RANGE_ERROR,
        msg="Should reject a day one below the 16-bit range (field form) with error 31034",
    ),
    ExpressionTestCase(
        "hour_below_range_field",
        expression={"$dateFromParts": {"year": 2020, "hour": "$v"}},
        doc={"v": INT16_UNDERFLOW},
        error_code=DATEFROMPARTS_FIELD_OUT_OF_RANGE_ERROR,
        msg="Should reject an hour one below the 16-bit range (field form) with error 31034",
    ),
    ExpressionTestCase(
        "minute_below_range_field",
        expression={"$dateFromParts": {"year": 2020, "minute": "$v"}},
        doc={"v": INT16_UNDERFLOW},
        error_code=DATEFROMPARTS_FIELD_OUT_OF_RANGE_ERROR,
        msg="Should reject a minute one below the 16-bit range (field form) with error 31034",
    ),
    ExpressionTestCase(
        "month_int32_max_field",
        expression={"$dateFromParts": {"year": 2020, "month": "$v"}},
        doc={"v": INT32_MAX},
        error_code=DATEFROMPARTS_FIELD_OUT_OF_RANGE_ERROR,
        msg="Should reject a month of the largest int (field form) with error 31034",
    ),
    ExpressionTestCase(
        "month_decimal128_above_range_field",
        expression={"$dateFromParts": {"year": 2020, "month": "$v"}},
        doc={"v": Decimal128(str(INT16_OVERFLOW))},
        error_code=DATEFROMPARTS_FIELD_OUT_OF_RANGE_ERROR,
        msg=(
            "Should reject a Decimal128 month one above the 16-bit range (field form) with error "
            "31034"
        ),
    ),
    ExpressionTestCase(
        "isoWeek_above_range_field",
        expression={"$dateFromParts": {"isoWeekYear": 2020, "isoWeek": "$v"}},
        doc={"v": INT16_OVERFLOW},
        error_code=DATEFROMPARTS_FIELD_OUT_OF_RANGE_ERROR,
        msg="Should reject an isoWeek one above the 16-bit range (field form) with error 31034",
    ),
    ExpressionTestCase(
        "isoWeek_below_range_field",
        expression={"$dateFromParts": {"isoWeekYear": 2020, "isoWeek": "$v"}},
        doc={"v": INT16_UNDERFLOW},
        error_code=DATEFROMPARTS_FIELD_OUT_OF_RANGE_ERROR,
        msg="Should reject an isoWeek below the 16-bit range (field form) with error 31034",
    ),
    ExpressionTestCase(
        "isoDayOfWeek_below_range_field",
        expression={"$dateFromParts": {"isoWeekYear": 2020, "isoDayOfWeek": "$v"}},
        doc={"v": INT16_UNDERFLOW},
        error_code=DATEFROMPARTS_FIELD_OUT_OF_RANGE_ERROR,
        msg=(
            "Should reject an isoDayOfWeek one below the 16-bit range (field form) with error "
            "31034"
        ),
    ),
    ExpressionTestCase(
        "isoDayOfWeek_above_range_field",
        expression={"$dateFromParts": {"isoWeekYear": 2020, "isoDayOfWeek": "$v"}},
        doc={"v": INT16_OVERFLOW},
        error_code=DATEFROMPARTS_FIELD_OUT_OF_RANGE_ERROR,
        msg="Should reject an isoDayOfWeek above the 16-bit range (field form) with error 31034",
    ),
    ExpressionTestCase(
        "iso_hour_above_range_literal",
        expression={"$dateFromParts": {"isoWeekYear": 2020, "hour": INT16_OVERFLOW}},
        error_code=DATEFROMPARTS_FIELD_OUT_OF_RANGE_ERROR,
        msg=(
            "Should reject an hour one above the 16-bit range with an ISO date (literal form) "
            "with error 31034"
        ),
    ),
    ExpressionTestCase(
        "iso_minute_above_range_literal",
        expression={"$dateFromParts": {"isoWeekYear": 2020, "minute": INT16_OVERFLOW}},
        error_code=DATEFROMPARTS_FIELD_OUT_OF_RANGE_ERROR,
        msg=(
            "Should reject a minute one above the 16-bit range with an ISO date (literal form) "
            "with error 31034"
        ),
    ),
]

# Property [ISO Week Year Range]: an isoWeekYear within [1, 9999] is accepted; one outside it is
# rejected.
DATEFROMPARTS_ISO_WEEK_YEAR_RANGE_ERRORS_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "isoWeekYear_zero_literal",
        expression={"$dateFromParts": {"isoWeekYear": 0}},
        error_code=DATEFROMPARTS_ISO_WEEK_YEAR_OUT_OF_RANGE_ERROR,
        msg="Should reject an isoWeekYear of 0 (literal form) with error 31095",
    ),
    ExpressionTestCase(
        "isoWeekYear_zero_field",
        expression={"$dateFromParts": {"isoWeekYear": "$v"}},
        doc={"v": 0},
        error_code=DATEFROMPARTS_ISO_WEEK_YEAR_OUT_OF_RANGE_ERROR,
        msg="Should reject an isoWeekYear of 0 (field form) with error 31095",
    ),
    ExpressionTestCase(
        "isoWeekYear_10000_literal",
        expression={"$dateFromParts": {"isoWeekYear": 10000}},
        error_code=DATEFROMPARTS_ISO_WEEK_YEAR_OUT_OF_RANGE_ERROR,
        msg="Should reject an isoWeekYear of 10000 (literal form) with error 31095",
    ),
    ExpressionTestCase(
        "isoWeekYear_10000_field",
        expression={"$dateFromParts": {"isoWeekYear": "$v"}},
        doc={"v": 10000},
        error_code=DATEFROMPARTS_ISO_WEEK_YEAR_OUT_OF_RANGE_ERROR,
        msg="Should reject an isoWeekYear of 10000 (field form) with error 31095",
    ),
    ExpressionTestCase(
        "isoWeekYear_long_above_int32",
        expression={"$dateFromParts": {"isoWeekYear": Int64(INT32_OVERFLOW)}},
        error_code=DATEFROMPARTS_ISO_WEEK_YEAR_OUT_OF_RANGE_ERROR,
        msg="Should reject an isoWeekYear long just above the 32-bit range with error 31095",
    ),
    ExpressionTestCase(
        "isoWeekYear_long_max",
        expression={"$dateFromParts": {"isoWeekYear": INT64_MAX}},
        error_code=DATEFROMPARTS_ISO_WEEK_YEAR_OUT_OF_RANGE_ERROR,
        msg="Should reject an isoWeekYear of the largest long with error 31095",
    ),
    ExpressionTestCase(
        "isoWeekYear_negative_zero",
        expression={"$dateFromParts": {"isoWeekYear": DOUBLE_NEGATIVE_ZERO}},
        error_code=DATEFROMPARTS_ISO_WEEK_YEAR_OUT_OF_RANGE_ERROR,
        msg="Should reject a negative zero isoWeekYear with error 31095",
    ),
    ExpressionTestCase(
        "isoWeekYear_long_above_int32_field",
        expression={"$dateFromParts": {"isoWeekYear": "$v"}},
        doc={"v": Int64(INT32_OVERFLOW)},
        error_code=DATEFROMPARTS_ISO_WEEK_YEAR_OUT_OF_RANGE_ERROR,
        msg=(
            "Should reject an isoWeekYear long just above the 32-bit range (field form) with "
            "error 31095"
        ),
    ),
    ExpressionTestCase(
        "isoWeekYear_long_max_field",
        expression={"$dateFromParts": {"isoWeekYear": "$v"}},
        doc={"v": INT64_MAX},
        error_code=DATEFROMPARTS_ISO_WEEK_YEAR_OUT_OF_RANGE_ERROR,
        msg="Should reject an isoWeekYear of the largest long (field form) with error 31095",
    ),
    ExpressionTestCase(
        "isoWeekYear_negative_zero_field",
        expression={"$dateFromParts": {"isoWeekYear": "$v"}},
        doc={"v": DOUBLE_NEGATIVE_ZERO},
        error_code=DATEFROMPARTS_ISO_WEEK_YEAR_OUT_OF_RANGE_ERROR,
        msg="Should reject a negative zero isoWeekYear (field form) with error 31095",
    ),
]

# Property [Large Second and Millisecond]: a second or millisecond double outside the long range is
# rejected; one inside it that overflows the date is rejected.
DATEFROMPARTS_LARGE_SECOND_AND_MILLISECOND_ERRORS_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "second_double_above_int64_literal",
        expression={"$dateFromParts": {"year": 2020, "second": 9.3e18}},
        error_code=DATEFROMPARTS_INVALID_TYPE_ERROR,
        msg="Should reject a second double above the long range (literal form) with error 40515",
    ),
    ExpressionTestCase(
        "second_double_above_int64_field",
        expression={"$dateFromParts": {"year": 2020, "second": "$v"}},
        doc={"v": 9.3e18},
        error_code=DATEFROMPARTS_INVALID_TYPE_ERROR,
        msg="Should reject a second double above the long range (field form) with error 40515",
    ),
    ExpressionTestCase(
        "second_double_below_int64",
        expression={"$dateFromParts": {"year": 2020, "second": -9.3e18}},
        error_code=DATEFROMPARTS_INVALID_TYPE_ERROR,
        msg="Should reject a second double below the long range with error 40515",
    ),
    ExpressionTestCase(
        "second_double_int64_max",
        expression={"$dateFromParts": {"year": 2020, "second": DOUBLE_FROM_INT64_MAX}},
        error_code=DATEFROMPARTS_INVALID_TYPE_ERROR,
        msg="Should reject a second double equal to 2^63 with error 40515",
    ),
    ExpressionTestCase(
        "second_double_int64_min_literal",
        expression={"$dateFromParts": {"year": 2020, "second": float(INT64_MIN)}},
        error_code=DURATION_OVERFLOW_ERROR,
        msg="Should reject a second double equal to -2^63 (literal form) with error 159",
    ),
    ExpressionTestCase(
        "second_double_int64_min_field",
        expression={"$dateFromParts": {"year": 2020, "second": "$v"}},
        doc={"v": float(INT64_MIN)},
        error_code=DURATION_OVERFLOW_ERROR,
        msg="Should reject a second double equal to -2^63 (field form) with error 159",
    ),
    ExpressionTestCase(
        "second_double_date_overflow",
        expression={"$dateFromParts": {"year": 2020, "second": 9.2e18}},
        error_code=DURATION_OVERFLOW_ERROR,
        msg=(
            "Should reject a second double inside the long range that overflows the date with "
            "error 159"
        ),
    ),
    ExpressionTestCase(
        "millisecond_double_above_int64_literal",
        expression={"$dateFromParts": {"year": 2020, "millisecond": 9.3e18}},
        error_code=DATEFROMPARTS_INVALID_TYPE_ERROR,
        msg=(
            "Should reject a millisecond double above the long range (literal form) with error "
            "40515"
        ),
    ),
    ExpressionTestCase(
        "millisecond_double_above_int64_field",
        expression={"$dateFromParts": {"year": 2020, "millisecond": "$v"}},
        doc={"v": 9.3e18},
        error_code=DATEFROMPARTS_INVALID_TYPE_ERROR,
        msg="Should reject a millisecond double above the long range (field form) with error 40515",
    ),
    ExpressionTestCase(
        "millisecond_double_below_int64",
        expression={"$dateFromParts": {"year": 2020, "millisecond": -9.3e18}},
        error_code=DATEFROMPARTS_INVALID_TYPE_ERROR,
        msg="Should reject a millisecond double below the long range with error 40515",
    ),
    ExpressionTestCase(
        "millisecond_double_int64_max",
        expression={"$dateFromParts": {"year": 2020, "millisecond": DOUBLE_FROM_INT64_MAX}},
        error_code=DATEFROMPARTS_INVALID_TYPE_ERROR,
        msg="Should reject a millisecond double equal to 2^63 with error 40515",
    ),
    ExpressionTestCase(
        "millisecond_double_int64_min_literal",
        expression={"$dateFromParts": {"year": 2020, "millisecond": float(INT64_MIN)}},
        error_code=DURATION_OVERFLOW_ERROR,
        msg="Should reject a millisecond double equal to -2^63 (literal form) with error 159",
    ),
    ExpressionTestCase(
        "millisecond_double_int64_min_field",
        expression={"$dateFromParts": {"year": 2020, "millisecond": "$v"}},
        doc={"v": float(INT64_MIN)},
        error_code=DURATION_OVERFLOW_ERROR,
        msg="Should reject a millisecond double equal to -2^63 (field form) with error 159",
    ),
    ExpressionTestCase(
        "millisecond_double_date_overflow",
        expression={"$dateFromParts": {"year": 2020, "millisecond": 9.2e18}},
        error_code=DURATION_OVERFLOW_ERROR,
        msg=(
            "Should reject a millisecond double inside the long range that overflows the date "
            "with error 159"
        ),
    ),
    ExpressionTestCase(
        "millisecond_decimal128_date_overflow",
        expression={"$dateFromParts": {"year": 1970, "millisecond": DECIMAL128_INT64_MAX}},
        error_code=DURATION_OVERFLOW_ERROR,
        msg=(
            "Should reject an integral Decimal128 millisecond that overflows the date with error "
            "159"
        ),
    ),
    ExpressionTestCase(
        "millisecond_decimal128_above_int64",
        expression={"$dateFromParts": {"year": 1970, "millisecond": Decimal128("1E22")}},
        error_code=DATEFROMPARTS_INVALID_TYPE_ERROR,
        msg="Should reject a Decimal128 millisecond outside the long range with error 40515",
    ),
    ExpressionTestCase(
        "second_double_below_int64_field",
        expression={"$dateFromParts": {"year": 2020, "second": "$v"}},
        doc={"v": -9.3e18},
        error_code=DATEFROMPARTS_INVALID_TYPE_ERROR,
        msg="Should reject a second double below the long range (field form) with error 40515",
    ),
    ExpressionTestCase(
        "second_double_int64_max_field",
        expression={"$dateFromParts": {"year": 2020, "second": "$v"}},
        doc={"v": DOUBLE_FROM_INT64_MAX},
        error_code=DATEFROMPARTS_INVALID_TYPE_ERROR,
        msg="Should reject a second double equal to 2^63 (field form) with error 40515",
    ),
    ExpressionTestCase(
        "second_double_date_overflow_field",
        expression={"$dateFromParts": {"year": 2020, "second": "$v"}},
        doc={"v": 9.2e18},
        error_code=DURATION_OVERFLOW_ERROR,
        msg=(
            "Should reject a second double inside the long range that overflows the date (field "
            "form) with error 159"
        ),
    ),
    ExpressionTestCase(
        "millisecond_double_below_int64_field",
        expression={"$dateFromParts": {"year": 2020, "millisecond": "$v"}},
        doc={"v": -9.3e18},
        error_code=DATEFROMPARTS_INVALID_TYPE_ERROR,
        msg="Should reject a millisecond double below the long range (field form) with error 40515",
    ),
    ExpressionTestCase(
        "millisecond_double_int64_max_field",
        expression={"$dateFromParts": {"year": 2020, "millisecond": "$v"}},
        doc={"v": DOUBLE_FROM_INT64_MAX},
        error_code=DATEFROMPARTS_INVALID_TYPE_ERROR,
        msg="Should reject a millisecond double equal to 2^63 (field form) with error 40515",
    ),
    ExpressionTestCase(
        "millisecond_double_date_overflow_field",
        expression={"$dateFromParts": {"year": 2020, "millisecond": "$v"}},
        doc={"v": 9.2e18},
        error_code=DURATION_OVERFLOW_ERROR,
        msg=(
            "Should reject a millisecond double inside the long range that overflows the date "
            "(field form) with error 159"
        ),
    ),
    ExpressionTestCase(
        "millisecond_decimal128_date_overflow_field",
        expression={"$dateFromParts": {"year": 1970, "millisecond": "$v"}},
        doc={"v": DECIMAL128_INT64_MAX},
        error_code=DURATION_OVERFLOW_ERROR,
        msg=(
            "Should reject an integral Decimal128 millisecond that overflows the date (field "
            "form) with error 159"
        ),
    ),
    ExpressionTestCase(
        "millisecond_decimal128_above_int64_field",
        expression={"$dateFromParts": {"year": 1970, "millisecond": "$v"}},
        doc={"v": Decimal128("1E22")},
        error_code=DATEFROMPARTS_INVALID_TYPE_ERROR,
        msg=(
            "Should reject a Decimal128 millisecond outside the long range (field form) with "
            "error 40515"
        ),
    ),
]

# Property [Field System Mixing]: a null calendar or ISO field still counts as present when the two
# field systems are mixed.
DATEFROMPARTS_FIELD_SYSTEM_MIXING_ERRORS_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "null_year_field_with_isoWeekYear",
        expression={"$dateFromParts": {"year": "$y", "isoWeekYear": "$i"}},
        doc={"y": None, "i": 2020},
        error_code=DATEFROMPARTS_MIXING_ERROR,
        msg="Should reject a null year field next to an isoWeekYear field with error 40489",
    ),
    ExpressionTestCase(
        "null_year_literal_with_isoWeekYear",
        expression={"$dateFromParts": {"year": None, "isoWeekYear": 2019}},
        error_code=DATEFROMPARTS_MIXING_ERROR,
        msg="Should reject a literal null year next to an isoWeekYear with error 40489",
    ),
    ExpressionTestCase(
        "isoWeekYear_with_null_month_literal",
        expression={"$dateFromParts": {"isoWeekYear": 2019, "month": None}},
        error_code=DATEFROMPARTS_MIXING_ISO_WITH_CALENDAR_ERROR,
        msg="Should reject an isoWeekYear next to a literal null month with error 40525",
    ),
    ExpressionTestCase(
        "isoWeekYear_with_null_month_field",
        expression={"$dateFromParts": {"isoWeekYear": "$i", "month": "$m"}},
        doc={"i": 2019, "m": None},
        error_code=DATEFROMPARTS_MIXING_ISO_WITH_CALENDAR_ERROR,
        msg="Should reject an isoWeekYear field next to a null month field with error 40525",
    ),
]

# Property [Mixed Field Systems]: an ISO-only field next to a calendar year, or a calendar-only
# field next to an isoWeekYear, is rejected.
DATEFROMPARTS_MIXED_FIELD_SYSTEMS_ERRORS_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "mix_year_isoDayOfWeek",
        expression={"$dateFromParts": {"year": 2021, "isoDayOfWeek": 2}},
        error_code=DATEFROMPARTS_MIXING_ERROR,
        msg="Should reject isoDayOfWeek next to year with error 40489",
    ),
    ExpressionTestCase(
        "mix_isoWeekYear_day",
        expression={"$dateFromParts": {"isoWeekYear": 2021, "day": 2}},
        error_code=DATEFROMPARTS_MIXING_ISO_WITH_CALENDAR_ERROR,
        msg="Should reject day next to isoWeekYear with error 40525",
    ),
]

DATEFROMPARTS_ERRORS_TESTS = (
    DATEFROMPARTS_INVALID_NUMERIC_YEAR_ERRORS_TESTS
    + DATEFROMPARTS_YEAR_RANGE_ERRORS_TESTS
    + DATEFROMPARTS_NON_INTEGRAL_OPTIONAL_FIELD_ERRORS_TESTS
    + DATEFROMPARTS_OUT_OF_RANGE_INTEGER_CONVERSION_ERRORS_TESTS
    + DATEFROMPARTS_FIELD_RANGE_ERRORS_TESTS
    + DATEFROMPARTS_ISO_WEEK_YEAR_RANGE_ERRORS_TESTS
    + DATEFROMPARTS_LARGE_SECOND_AND_MILLISECOND_ERRORS_TESTS
    + DATEFROMPARTS_FIELD_SYSTEM_MIXING_ERRORS_TESTS
    + DATEFROMPARTS_MIXED_FIELD_SYSTEMS_ERRORS_TESTS
)


@pytest.mark.parametrize("test", pytest_params(DATEFROMPARTS_ERRORS_TESTS))
def test_dateFromParts_part_errors(collection, test):
    """Test $dateFromParts errors for literal and field-path arguments."""
    result = execute_expression_with_insert(collection, test.expression, test.doc)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
