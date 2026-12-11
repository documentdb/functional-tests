"""
BSON type validation tests for each $dateFromParts input.

Sweeps every BSON type through each date part (year, month, day, hour, minute,
second, millisecond, isoWeekYear, isoWeek, isoDayOfWeek) and the timezone, in
literal form and, where listed, field-reference form. Numeric parts accept int,
long, double, decimal (integral values) and null, and reject every other type.
The timezone accepts string and null, and rejects every other type.
"""

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

import pytest
from bson import Decimal128, Int64

from documentdb_tests.compatibility.tests.core.operator.expressions.utils.utils import (
    assert_expression_result,
    execute_expression,
    execute_expression_with_insert,
)
from documentdb_tests.framework.bson_type_validator import (
    BsonType,
    BsonTypeTestCase,
    generate_bson_acceptance_test_cases,
    generate_bson_rejection_test_cases,
)
from documentdb_tests.framework.error_codes import (
    DATEFROMPARTS_INVALID_TYPE_ERROR,
    INVALID_TIMEZONE_TYPE_ERROR,
)


@dataclass(frozen=True)
class DatePartBsonTypeTestCase(BsonTypeTestCase):
    """BSON type case for one $dateFromParts input.

    Attributes:
        form: "literal" puts the sample value in the expression; "field" reads
            it from an inserted document through a field reference.
    """

    form: str = "literal"


NUMERIC_OR_NULL = [
    BsonType.INT,
    BsonType.LONG,
    BsonType.DOUBLE,
    BsonType.DECIMAL,
    BsonType.NULL,
]

STRING_OR_NULL = [BsonType.STRING, BsonType.NULL]


def _numeric_inputs(value: int) -> dict:
    return {
        BsonType.INT: value,
        BsonType.LONG: Int64(value),
        BsonType.DOUBLE: float(value),
        BsonType.DECIMAL: Decimal128(str(value)),
        BsonType.NULL: None,
    }


def _utc(
    year: int, month: int, day: int, hour: int = 0, minute: int = 0, second: int = 0, us: int = 0
) -> datetime:
    return datetime(year, month, day, hour, minute, second, us, tzinfo=timezone.utc)


# (input, context fields, accepted value, date the accepted value produces, forms)
NUMERIC_PARTS = [
    ("year", {}, 2020, _utc(2020, 1, 1), ["literal"]),
    ("month", {"year": 2020}, 2, _utc(2020, 2, 1), ["literal"]),
    ("day", {"year": 2020}, 2, _utc(2020, 1, 2), ["literal", "field"]),
    ("hour", {"year": 2020}, 2, _utc(2020, 1, 1, 2), ["literal", "field"]),
    ("minute", {"year": 2020}, 2, _utc(2020, 1, 1, 0, 2), ["literal", "field"]),
    ("second", {"year": 2020}, 2, _utc(2020, 1, 1, 0, 0, 2), ["literal", "field"]),
    (
        "millisecond",
        {"year": 2020},
        2,
        _utc(2020, 1, 1, 0, 0, 0, 2000),
        ["literal", "field"],
    ),
    # ISO week 1 of 2020 starts on Monday 2019-12-30.
    ("isoWeekYear", {}, 2020, _utc(2019, 12, 30), ["literal", "field"]),
    ("isoWeek", {"isoWeekYear": 2020}, 2, _utc(2020, 1, 6), ["literal", "field"]),
    ("isoDayOfWeek", {"isoWeekYear": 2020}, 2, _utc(2019, 12, 31), ["literal", "field"]),
]

DATEFROMPARTS_BSON_PARAMS = [
    DatePartBsonTypeTestCase(
        id=f"{name}_{form}",
        msg=f"$dateFromParts should accept only numeric or null {name} ({form})",
        keyword=name,
        valid_types=NUMERIC_OR_NULL,
        requires=context,
        default_error_code=DATEFROMPARTS_INVALID_TYPE_ERROR,
        valid_inputs=_numeric_inputs(value),
        expected=expected,
        form=form,
    )
    for name, context, value, expected, forms in NUMERIC_PARTS
    for form in forms
] + [
    DatePartBsonTypeTestCase(
        id="timezone_literal",
        msg="$dateFromParts should accept only a string or null timezone (literal)",
        keyword="timezone",
        valid_types=STRING_OR_NULL,
        requires={"year": 2020, "hour": 12},
        default_error_code=INVALID_TIMEZONE_TYPE_ERROR,
        valid_inputs={BsonType.STRING: "UTC", BsonType.NULL: None},
        expected=_utc(2020, 1, 1, 12),
        form="literal",
    ),
]

REJECTION_CASES = generate_bson_rejection_test_cases(DATEFROMPARTS_BSON_PARAMS)
ACCEPTANCE_CASES = generate_bson_acceptance_test_cases(DATEFROMPARTS_BSON_PARAMS)


def _expression(spec: DatePartBsonTypeTestCase, sample_value: Any) -> dict:
    if spec.form == "field":
        value: Any = "$value"
    elif isinstance(sample_value, (list, dict)):
        value = {"$literal": sample_value}
    else:
        value = sample_value
    return {"$dateFromParts": {**(spec.requires or {}), spec.keyword: value}}


@pytest.mark.parametrize("bson_type,sample_value,spec", REJECTION_CASES)
def test_dateFromParts_part_bson_type_rejected(
    collection, bson_type: BsonType, sample_value: Any, spec: DatePartBsonTypeTestCase
):
    """Verifies each $dateFromParts input rejects the BSON types it does not accept."""
    expression = _expression(spec, sample_value)
    if spec.form == "field":
        result = execute_expression_with_insert(collection, expression, {"value": sample_value})
    else:
        result = execute_expression(collection, expression)
    assert_expression_result(
        result,
        error_code=spec.expected_code(bson_type),
        msg=f"{spec.msg}: should reject {bson_type.value}",
    )


@pytest.mark.parametrize("bson_type,sample_value,spec", ACCEPTANCE_CASES)
def test_dateFromParts_part_bson_type_accepted(
    collection, bson_type: BsonType, sample_value: Any, spec: DatePartBsonTypeTestCase
):
    """Verifies each $dateFromParts input accepts its valid BSON types; null yields null."""
    expression = _expression(spec, sample_value)
    if spec.form == "field":
        result = execute_expression_with_insert(collection, expression, {"value": sample_value})
    else:
        result = execute_expression(collection, expression)
    expected = None if bson_type == BsonType.NULL else spec.expected
    assert_expression_result(
        result,
        expected=expected,
        msg=f"{spec.msg}: should accept {bson_type.value}",
    )
