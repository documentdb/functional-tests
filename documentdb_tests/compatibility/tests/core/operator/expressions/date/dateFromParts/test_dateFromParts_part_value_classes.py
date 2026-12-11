"""
$dateFromParts numeric value-class errors for each date part.

Sweeps each date part through the numeric values that can't be used as an integer (NaN,
the infinities, a double equal to 2^63, doubles and Decimal128 values beyond the 64-bit
range, a fractional double),
which are rejected with 40515, and through out-of-range values of each numeric type: long,
double and Decimal128 just past the 16-bit range of month, day, hour, minute, isoWeek and
isoDayOfWeek (31034), outside [1, 9999] for isoWeekYear (31095) and for year (40523), and
the largest and smallest long as a year (40523). Every value is tested as a literal and read
from a document field. Combinations already covered by test_dateFromParts_types.py and
test_dateFromParts_part_errors.py are left out.
"""

from typing import Any, Callable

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
    DATEFROMPARTS_YEAR_OUT_OF_RANGE_ERROR,
)
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_constants import (
    DECIMAL128_INFINITY,
    DECIMAL128_NAN,
    DECIMAL128_NEGATIVE_INFINITY,
    DOUBLE_FROM_INT64_MAX,
    DOUBLE_ONE_AND_HALF,
    FLOAT_INFINITY,
    FLOAT_NAN,
    FLOAT_NEGATIVE_INFINITY,
    INT16_OVERFLOW,
    INT16_UNDERFLOW,
    INT64_MAX,
    INT64_MIN,
)

# The other fields each part needs: calendar parts sit next to a year, ISO parts next to an
# isoWeekYear.
PART_CONTEXT: dict[str, dict[str, Any]] = {
    "year": {},
    "month": {"year": 2020},
    "day": {"year": 2020},
    "hour": {"year": 2020},
    "minute": {"year": 2020},
    "second": {"year": 2020},
    "millisecond": {"year": 2020},
    "isoWeekYear": {},
    "isoWeek": {"isoWeekYear": 2020},
    "isoDayOfWeek": {"isoWeekYear": 2020},
}

FORMS = ("literal", "field")

# (id, value, description) of the numeric values that do not convert to an integer.
NON_INTEGRAL_VALUES: list[tuple[str, Any, str]] = [
    ("double_nan", FLOAT_NAN, "a double NaN"),
    ("double_infinity", FLOAT_INFINITY, "a double Infinity"),
    ("double_negative_infinity", FLOAT_NEGATIVE_INFINITY, "a double -Infinity"),
    ("decimal128_nan", DECIMAL128_NAN, "a Decimal128 NaN"),
    ("decimal128_infinity", DECIMAL128_INFINITY, "a Decimal128 Infinity"),
    ("decimal128_negative_infinity", DECIMAL128_NEGATIVE_INFINITY, "a Decimal128 -Infinity"),
    ("double_int64_max", DOUBLE_FROM_INT64_MAX, "a double equal to 2^63"),
    ("double_above_int64", 9.3e18, "a double above the 64-bit range"),
    ("double_below_int64", -9.3e18, "a double below the 64-bit range"),
    ("decimal128_above_int64", Decimal128("1E30"), "a Decimal128 above the 64-bit range"),
    ("fractional_double", DOUBLE_ONE_AND_HALF, "a fractional double"),
]

NON_FINITE = {
    "double_nan",
    "double_infinity",
    "double_negative_infinity",
    "decimal128_nan",
    "decimal128_infinity",
    "decimal128_negative_infinity",
}

# (part, value id, form) tested elsewhere: year in both forms and month in field form for the
# non-finite values, the fractional double in field form for every part, isoWeekYear Decimal128
# infinities in field form (test_dateFromParts_types.py), the year non-finite and fractional
# literals, the second and millisecond doubles at 2^63 and beyond the 64-bit range and the
# millisecond Decimal128 beyond it (test_dateFromParts_part_errors.py).
COVERED_ELSEWHERE: set[tuple[str, str, str]] = (
    {("year", v, f) for v in NON_FINITE | {"fractional_double"} for f in FORMS}
    | {("month", v, "field") for v in NON_FINITE}
    | {(p, "fractional_double", "field") for p in PART_CONTEXT}
    | {("isoWeekYear", v, "field") for v in ("decimal128_infinity", "decimal128_negative_infinity")}
    | {
        (p, v, f)
        for p in ("second", "millisecond")
        for v in ("double_int64_max", "double_above_int64", "double_below_int64")
        for f in FORMS
    }
    | {("millisecond", "decimal128_above_int64", f) for f in FORMS}
)

# part: (one above the range, one below the range, error code)
RANGES: dict[str, tuple[int, int, int]] = {
    "month": (INT16_OVERFLOW, INT16_UNDERFLOW, DATEFROMPARTS_FIELD_OUT_OF_RANGE_ERROR),
    "day": (INT16_OVERFLOW, INT16_UNDERFLOW, DATEFROMPARTS_FIELD_OUT_OF_RANGE_ERROR),
    "hour": (INT16_OVERFLOW, INT16_UNDERFLOW, DATEFROMPARTS_FIELD_OUT_OF_RANGE_ERROR),
    "minute": (INT16_OVERFLOW, INT16_UNDERFLOW, DATEFROMPARTS_FIELD_OUT_OF_RANGE_ERROR),
    "isoWeek": (INT16_OVERFLOW, INT16_UNDERFLOW, DATEFROMPARTS_FIELD_OUT_OF_RANGE_ERROR),
    "isoDayOfWeek": (INT16_OVERFLOW, INT16_UNDERFLOW, DATEFROMPARTS_FIELD_OUT_OF_RANGE_ERROR),
    "isoWeekYear": (10000, 0, DATEFROMPARTS_ISO_WEEK_YEAR_OUT_OF_RANGE_ERROR),
    "year": (10000, 0, DATEFROMPARTS_YEAR_OUT_OF_RANGE_ERROR),
}

RANGE_TYPES: list[tuple[str, Callable[[int], Any]]] = [
    ("long", Int64),
    ("double", float),
    ("decimal128", lambda v: Decimal128(str(v))),
]

# The int forms of every range value, and a Decimal128 month above the range, are in
# test_dateFromParts_part_errors.py.
RANGE_COVERED_ELSEWHERE: set[tuple[str, str, str]] = {
    ("month", "decimal128_above_range", f) for f in FORMS
}


def _case(part: str, vid: str, value: Any, form: str, code: int, what: str) -> ExpressionTestCase:
    arg = dict(PART_CONTEXT[part])
    arg[part] = value if form == "literal" else "$v"
    return ExpressionTestCase(
        f"{part}_{vid}_{form}",
        expression={"$dateFromParts": arg},
        doc={"v": value} if form == "field" else None,
        error_code=code,
        msg=f"$dateFromParts should reject {what} as {part} ({form} form) with error {code}",
    )


# Property [Non-Integral Value]: NaN, an infinity, a value beyond the 64-bit range or a
# fractional double is rejected for every date part.
DATEFROMPARTS_NON_INTEGRAL_VALUE_TESTS: list[ExpressionTestCase] = [
    _case(part, vid, value, form, DATEFROMPARTS_INVALID_TYPE_ERROR, what)
    for part in PART_CONTEXT
    for vid, value, what in NON_INTEGRAL_VALUES
    for form in FORMS
    if (part, vid, form) not in COVERED_ELSEWHERE
]

# Property [Out of Range per Numeric Type]: a long, double or Decimal128 just past a part's
# range is rejected like the int.
DATEFROMPARTS_RANGE_PER_TYPE_TESTS: list[ExpressionTestCase] = [
    _case(part, f"{tname}_{side}_range", conv(bound), form, code, f"a {tname} one {side} the range")
    for part, (above, below, code) in RANGES.items()
    for side, bound in (("above", above), ("below", below))
    for tname, conv in RANGE_TYPES
    for form in FORMS
    if (part, f"{tname}_{side}_range", form) not in RANGE_COVERED_ELSEWHERE
]

# Property [Year Beyond Long]: the largest and smallest long are rejected as a year.
DATEFROMPARTS_YEAR_LONG_LIMIT_TESTS: list[ExpressionTestCase] = [
    _case("year", vid, value, form, DATEFROMPARTS_YEAR_OUT_OF_RANGE_ERROR, what)
    for vid, value, what in (
        ("long_max", INT64_MAX, "the largest long"),
        ("long_min", INT64_MIN, "the smallest long"),
    )
    for form in FORMS
]

DATEFROMPARTS_VALUE_CLASS_TESTS = (
    DATEFROMPARTS_NON_INTEGRAL_VALUE_TESTS
    + DATEFROMPARTS_RANGE_PER_TYPE_TESTS
    + DATEFROMPARTS_YEAR_LONG_LIMIT_TESTS
)


@pytest.mark.parametrize("test", pytest_params(DATEFROMPARTS_VALUE_CLASS_TESTS))
def test_dateFromParts_part_value_classes(collection, test):
    """Test $dateFromParts rejects each numeric value class for each part, literal and field."""
    result = execute_expression_with_insert(collection, test.expression, test.doc)
    assert_expression_result(result, error_code=test.error_code, msg=test.msg)
