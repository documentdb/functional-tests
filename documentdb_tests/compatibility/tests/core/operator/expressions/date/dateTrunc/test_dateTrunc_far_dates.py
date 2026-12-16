"""
$dateTrunc of dates far from the epoch.

Tests $dateTrunc to the day of dates about 2e17 milliseconds before and after the epoch,
outside the range a Python datetime can hold.
"""

from datetime import timezone

import pytest
from bson.codec_options import CodecOptions, DatetimeConversion
from bson.datetime_ms import DatetimeMS

from documentdb_tests.compatibility.tests.core.operator.expressions.utils.expression_test_case import (  # noqa: E501
    ExpressionTestCase,
)
from documentdb_tests.framework.assertions import assertSuccess
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

FAR_DATE_CODEC: CodecOptions = CodecOptions(
    tz_aware=True, tzinfo=timezone.utc, datetime_conversion=DatetimeConversion.DATETIME_AUTO
)

# Property [Date Range]: dates far outside the datetime range are truncated to the day.
FAR_DATE_TESTS: list[ExpressionTestCase] = [
    ExpressionTestCase(
        "far_future_ms_field",
        expression={"$dateTrunc": {"date": "$d", "unit": "day"}},
        doc={"d": DatetimeMS(200_000_000_000_000_000)},
        expected=[{"result": DatetimeMS(199_999_999_929_600_000)}],
        msg="Should truncate a date 2e17 ms after the epoch to the start of its day",
    ),
    ExpressionTestCase(
        "far_past_ms_field",
        expression={"$dateTrunc": {"date": "$d", "unit": "day"}},
        doc={"d": DatetimeMS(-200_000_000_000_000_000)},
        expected=[{"result": DatetimeMS(-200_000_000_016_000_000)}],
        msg="Should truncate a date 2e17 ms before the epoch to the start of its day",
    ),
]


@pytest.mark.parametrize("test", pytest_params(FAR_DATE_TESTS))
def test_dateTrunc_far_dates(collection, test):
    """Test $dateTrunc to the day of dates far from the epoch, read from a field."""
    collection.insert_one(test.doc)
    result = execute_command(
        collection,
        {
            "aggregate": collection.name,
            "pipeline": [{"$project": {"_id": 0, "result": test.expression}}],
            "cursor": {},
        },
        codec_options=FAR_DATE_CODEC,
    )
    assertSuccess(result, test.expected, msg=test.msg)
