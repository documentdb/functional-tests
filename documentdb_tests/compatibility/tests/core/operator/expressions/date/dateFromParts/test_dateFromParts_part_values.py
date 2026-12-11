"""
$dateFromParts results.

Tests $dateFromParts results, grouped by property: Optional Field Type Acceptance, Field
Range, ISO Week Year Range, Null Handling, Negative Part Borrow and Second and
Millisecond Width.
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
    DATE_YEAR_1,
    INT16_MAX,
    INT16_MIN,
    INT16_OVERFLOW,
    INT32_MAX,
)

# Property [Optional Field Type Acceptance]: optional fields accept any integer-valued numeric type,
# including an integral Decimal128.
DATEFROMPARTS_OPTIONAL_FIELD_TYPE_ACCEPTANCE_PART_VALUES_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "decimal128_trailing_zero_year_month",
        expression={"$dateFromParts": {"year": Decimal128("2020.0"), "month": Decimal128("3.00")}},
        expected=datetime(2020, 3, 1, 0, 0, 0, 0, tzinfo=timezone.utc),
        msg=(
            "Should return the date 2020-03-01T00:00:00Z for an integral Decimal128 year and "
            "month written with trailing zeros"
        ),
    ),
    ExpressionTestCase(
        "iso_parts_mixed_numeric_types_field",
        expression={"$dateFromParts": {"isoWeekYear": "$y", "isoWeek": "$w", "isoDayOfWeek": "$d"}},
        doc={"y": Decimal128("2019"), "w": 10.0, "d": 3},
        expected=datetime(2019, 3, 6, 0, 0, 0, 0, tzinfo=timezone.utc),
        msg=(
            "Should return the date 2019-03-06T00:00:00Z for ISO parts read from fields as a "
            "Decimal128, a double and an int"
        ),
    ),
]

# Property [Field Range]: month, day, hour, minute, isoWeek and isoDayOfWeek accept every value in
# [-32768, 32767], bounds included.
DATEFROMPARTS_FIELD_RANGE_PART_VALUES_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "month_upper_bound",
        expression={"$dateFromParts": {"year": 2020, "month": INT16_MAX}},
        expected=datetime(4750, 7, 1, 0, 0, 0, 0, tzinfo=timezone.utc),
        msg=(
            "Should return the date 4750-07-01T00:00:00Z for a month at the top of the 16-bit "
            "range"
        ),
    ),
    ExpressionTestCase(
        "day_lower_bound",
        expression={"$dateFromParts": {"year": 2020, "day": INT16_MIN}},
        expected=datetime(1930, 4, 14, 0, 0, 0, 0, tzinfo=timezone.utc),
        msg=(
            "Should return the date 1930-04-14T00:00:00Z for a day at the bottom of the 16-bit "
            "range"
        ),
    ),
    ExpressionTestCase(
        "hour_upper_bound",
        expression={"$dateFromParts": {"year": 2020, "hour": INT16_MAX}},
        expected=datetime(2023, 9, 27, 7, 0, 0, 0, tzinfo=timezone.utc),
        msg=(
            "Should return the date 2023-09-27T07:00:00Z for an hour at the top of the 16-bit "
            "range"
        ),
    ),
    ExpressionTestCase(
        "minute_lower_bound",
        expression={"$dateFromParts": {"year": 2020, "minute": INT16_MIN}},
        expected=datetime(2019, 12, 9, 5, 52, 0, 0, tzinfo=timezone.utc),
        msg=(
            "Should return the date 2019-12-09T05:52:00Z for a minute at the bottom of the 16-bit"
            " range"
        ),
    ),
    ExpressionTestCase(
        "isoWeek_upper_bound",
        expression={"$dateFromParts": {"isoWeekYear": 2020, "isoWeek": INT16_MAX}},
        expected=datetime(2647, 12, 20, 0, 0, 0, 0, tzinfo=timezone.utc),
        msg=(
            "Should return the date 2647-12-20T00:00:00Z for an isoWeek at the top of the 16-bit "
            "range"
        ),
    ),
    ExpressionTestCase(
        "month_lower_bound",
        expression={"$dateFromParts": {"year": 9999, "month": INT16_MIN}},
        expected=datetime(7268, 4, 1, 0, 0, 0, 0, tzinfo=timezone.utc),
        msg=(
            "Should return the date 7268-04-01T00:00:00Z for a month at the bottom of the 16-bit "
            "range"
        ),
    ),
    ExpressionTestCase(
        "day_upper_bound",
        expression={"$dateFromParts": {"year": 2020, "day": INT16_MAX}},
        expected=datetime(2109, 9, 17, 0, 0, 0, 0, tzinfo=timezone.utc),
        msg="Should return the date 2109-09-17T00:00:00Z for a day at the top of the 16-bit range",
    ),
    ExpressionTestCase(
        "hour_lower_bound",
        expression={"$dateFromParts": {"year": 2020, "hour": INT16_MIN}},
        expected=datetime(2016, 4, 5, 16, 0, 0, 0, tzinfo=timezone.utc),
        msg=(
            "Should return the date 2016-04-05T16:00:00Z for an hour at the bottom of the 16-bit "
            "range"
        ),
    ),
    ExpressionTestCase(
        "minute_upper_bound",
        expression={"$dateFromParts": {"year": 2020, "minute": INT16_MAX}},
        expected=datetime(2020, 1, 23, 18, 7, 0, 0, tzinfo=timezone.utc),
        msg=(
            "Should return the date 2020-01-23T18:07:00Z for a minute at the top of the 16-bit "
            "range"
        ),
    ),
    ExpressionTestCase(
        "isoWeek_lower_bound",
        expression={"$dateFromParts": {"isoWeekYear": 2020, "isoWeek": INT16_MIN}},
        expected=datetime(1391, 12, 19, 0, 0, 0, 0, tzinfo=timezone.utc),
        msg=(
            "Should return the date 1391-12-19T00:00:00Z for an isoWeek at the bottom of the "
            "16-bit range"
        ),
    ),
    ExpressionTestCase(
        "isoDayOfWeek_lower_bound",
        expression={"$dateFromParts": {"isoWeekYear": 2020, "isoDayOfWeek": INT16_MIN}},
        expected=datetime(1930, 4, 12, 0, 0, 0, 0, tzinfo=timezone.utc),
        msg=(
            "Should return the date 1930-04-12T00:00:00Z for an isoDayOfWeek at the bottom of the"
            " 16-bit range"
        ),
    ),
    ExpressionTestCase(
        "isoDayOfWeek_upper_bound",
        expression={"$dateFromParts": {"isoWeekYear": 2020, "isoDayOfWeek": INT16_MAX}},
        expected=datetime(2109, 9, 15, 0, 0, 0, 0, tzinfo=timezone.utc),
        msg=(
            "Should return the date 2109-09-15T00:00:00Z for an isoDayOfWeek at the top of the "
            "16-bit range"
        ),
    ),
]

# Property [ISO Week Year Range]: an isoWeekYear accepts every value in [1, 9999], bounds included.
DATEFROMPARTS_ISO_WEEK_YEAR_RANGE_PART_VALUES_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "isoWeekYear_min",
        expression={"$dateFromParts": {"isoWeekYear": 1}},
        expected=DATE_YEAR_1,
        msg="Should return the date 0001-01-01T00:00:00Z for an isoWeekYear of 1",
    ),
    ExpressionTestCase(
        "isoWeekYear_max",
        expression={"$dateFromParts": {"isoWeekYear": 9999}},
        expected=datetime(9999, 1, 4, 0, 0, 0, 0, tzinfo=timezone.utc),
        msg="Should return the date 9999-01-04T00:00:00Z for an isoWeekYear of 9999",
    ),
]

# Property [Null Handling]: a null year or isoWeekYear returns null even when another field is
# invalid.
DATEFROMPARTS_NULL_HANDLING_PART_VALUES_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "null_year_with_day_array",
        expression={"$dateFromParts": {"year": "$y", "day": "$d"}},
        doc={"y": None, "d": [1]},
        expected=None,
        msg="Should return null for a null year field with a day field holding an array",
    ),
    ExpressionTestCase(
        "null_year_with_month_above_range",
        expression={"$dateFromParts": {"year": "$y", "month": "$m"}},
        doc={"y": None, "m": INT16_OVERFLOW},
        expected=None,
        msg="Should return null for a null year field with a month one above the 16-bit range",
    ),
    ExpressionTestCase(
        "null_isoWeekYear_with_isoWeek_above_range",
        expression={"$dateFromParts": {"isoWeekYear": "$y", "isoWeek": "$w"}},
        doc={"y": None, "w": INT16_OVERFLOW},
        expected=None,
        msg=(
            "Should return null for a null isoWeekYear field with an isoWeek one above the 16-bit"
            " range"
        ),
    ),
]

# Property [Negative Part Borrow]: a negative or zero part borrows from the next larger unit, and
# borrows chain across several parts.
DATEFROMPARTS_NEGATIVE_PART_BORROW_PART_VALUES_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "hour_underflow",
        expression={"$dateFromParts": {"year": 2020, "hour": -1}},
        expected=datetime(2019, 12, 31, 23, 0, 0, 0, tzinfo=timezone.utc),
        msg="Should return the date 2019-12-31T23:00:00Z for a negative hour",
    ),
    ExpressionTestCase(
        "second_underflow",
        expression={"$dateFromParts": {"year": 2020, "second": -1}},
        expected=datetime(2019, 12, 31, 23, 59, 59, 0, tzinfo=timezone.utc),
        msg="Should return the date 2019-12-31T23:59:59Z for a negative second",
    ),
    ExpressionTestCase(
        "day_negative",
        expression={"$dateFromParts": {"year": 2020, "day": -1}},
        expected=datetime(2019, 12, 30, 0, 0, 0, 0, tzinfo=timezone.utc),
        msg="Should return the date 2019-12-30T00:00:00Z for a negative day",
    ),
    ExpressionTestCase(
        "chained_underflow",
        expression={"$dateFromParts": {"year": 2021, "month": 0, "day": 0, "hour": -2}},
        expected=datetime(2020, 11, 29, 22, 0, 0, 0, tzinfo=timezone.utc),
        msg=(
            "Should return the date 2020-11-29T22:00:00Z for zero month and day with a negative "
            "hour"
        ),
    ),
]

# Property [Second and Millisecond Width]: second and millisecond accept values beyond the 16-bit
# range that limits the other parts.
DATEFROMPARTS_SECOND_AND_MILLISECOND_WIDTH_PART_VALUES_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "second_beyond_16bit",
        expression={"$dateFromParts": {"year": 1970, "second": INT32_MAX}},
        expected=datetime(2038, 1, 19, 3, 14, 7, 0, tzinfo=timezone.utc),
        msg="Should return the date 2038-01-19T03:14:07Z for a second above the 16-bit range",
    ),
    ExpressionTestCase(
        "millisecond_long_beyond_16bit",
        expression={"$dateFromParts": {"year": 1970, "millisecond": Int64(1600000000000)}},
        expected=datetime(2020, 9, 13, 12, 26, 40, 0, tzinfo=timezone.utc),
        msg=(
            "Should return the date 2020-09-13T12:26:40Z for a long millisecond above the 16-bit "
            "range"
        ),
    ),
]

DATEFROMPARTS_PART_VALUES_TESTS = (
    DATEFROMPARTS_OPTIONAL_FIELD_TYPE_ACCEPTANCE_PART_VALUES_TESTS
    + DATEFROMPARTS_FIELD_RANGE_PART_VALUES_TESTS
    + DATEFROMPARTS_ISO_WEEK_YEAR_RANGE_PART_VALUES_TESTS
    + DATEFROMPARTS_NULL_HANDLING_PART_VALUES_TESTS
    + DATEFROMPARTS_NEGATIVE_PART_BORROW_PART_VALUES_TESTS
    + DATEFROMPARTS_SECOND_AND_MILLISECOND_WIDTH_PART_VALUES_TESTS
)


@pytest.mark.parametrize("test", pytest_params(DATEFROMPARTS_PART_VALUES_TESTS))
def test_dateFromParts_part_values(collection, test):
    """Test $dateFromParts results for literal and field-path arguments."""
    result = execute_expression_with_insert(collection, test.expression, test.doc)
    assert_expression_result(
        result, expected=test.expected, error_code=test.error_code, msg=test.msg
    )
