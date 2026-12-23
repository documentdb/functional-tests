"""$readPreference rejection cases with find: bad mode strings, missing mode, sub-option rules."""

from decimal import Decimal
from typing import Any, Dict, cast

import pytest
from bson import Decimal128, Int64

from documentdb_tests.compatibility.tests.core.utils.command_test_case import CommandTestCase
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import (
    BAD_VALUE_ERROR,
    INVALID_OPTIONS_ERROR,
    MAX_STALENESS_SECONDS_TOO_SMALL_ERROR,
    MISSING_FIELD_ERROR,
    UNRECOGNIZED_COMMAND_FIELD_ERROR,
)
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

_DOC = [{"_id": 1, "x": 1}]

# Property [Mode]: a mode string that is not one of the documented modes is rejected.
MODE_STRING_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        "find_rejects_unknown_mode_string",
        docs=_DOC,
        command={"filter": {}, "$readPreference": {"mode": "fastest"}},
        error_code=BAD_VALUE_ERROR,
        msg="find should reject an unknown $readPreference mode string with BadValue.",
    ),
    CommandTestCase(
        "find_rejects_empty_mode_string",
        docs=_DOC,
        command={"filter": {}, "$readPreference": {"mode": ""}},
        error_code=BAD_VALUE_ERROR,
        msg="find should reject an empty $readPreference mode string with BadValue.",
    ),
    CommandTestCase(
        "find_rejects_capitalized_mode",
        docs=_DOC,
        command={"filter": {}, "$readPreference": {"mode": "Primary"}},
        error_code=BAD_VALUE_ERROR,
        msg="find should reject a mode that differs from 'primary' only in case with BadValue.",
    ),
]

# Property [Option document]: the option document must hold a mode.
OPTION_DOCUMENT_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        "find_rejects_empty_option_document",
        docs=_DOC,
        command={"filter": {}, "$readPreference": {}},
        error_code=MISSING_FIELD_ERROR,
        msg="find should reject an empty $readPreference document as missing the mode field.",
    ),
]

# Property [Sub-options]: the documented limits on tags, maxStalenessSeconds and hedge.
SUB_OPTION_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        "find_rejects_primary_with_nonempty_tags",
        docs=_DOC,
        command={"filter": {}, "$readPreference": {"mode": "primary", "tags": [{"zone": "east"}]}},
        error_code=BAD_VALUE_ERROR,
        msg="find should reject a non-empty tags array with mode 'primary' with BadValue.",
    ),
    CommandTestCase(
        "find_rejects_primary_with_max_staleness_seconds",
        docs=_DOC,
        command={"filter": {}, "$readPreference": {"mode": "primary", "maxStalenessSeconds": 90}},
        error_code=BAD_VALUE_ERROR,
        msg="find should reject maxStalenessSeconds with mode 'primary' with BadValue.",
    ),
    CommandTestCase(
        "find_rejects_primary_with_hedge",
        docs=_DOC,
        command={"filter": {}, "$readPreference": {"mode": "primary", "hedge": {"enabled": True}}},
        error_code=INVALID_OPTIONS_ERROR,
        msg="find should reject a hedge option with mode 'primary' with InvalidOptions.",
    ),
    CommandTestCase(
        "find_rejects_max_staleness_seconds_below_minimum",
        docs=_DOC,
        command={
            "filter": {},
            "$readPreference": {"mode": "secondary", "maxStalenessSeconds": 89},
        },
        error_code=MAX_STALENESS_SECONDS_TOO_SMALL_ERROR,
        msg="find should reject maxStalenessSeconds of 89, one below the 90 second minimum.",
    ),
    CommandTestCase(
        "find_rejects_long_max_staleness_seconds_below_minimum",
        docs=_DOC,
        command={
            "filter": {},
            "$readPreference": {"mode": "secondary", "maxStalenessSeconds": Int64(89)},
        },
        error_code=MAX_STALENESS_SECONDS_TOO_SMALL_ERROR,
        msg="find should reject a long maxStalenessSeconds of 89, below the 90 second minimum.",
    ),
    CommandTestCase(
        "find_rejects_fractional_double_max_staleness_seconds_below_minimum",
        docs=_DOC,
        command={
            "filter": {},
            "$readPreference": {"mode": "secondary", "maxStalenessSeconds": 89.5},
        },
        error_code=MAX_STALENESS_SECONDS_TOO_SMALL_ERROR,
        msg="find should reject a double maxStalenessSeconds of 89.5, below the 90 second minimum.",
    ),
    CommandTestCase(
        "find_rejects_decimal_max_staleness_seconds_below_minimum",
        docs=_DOC,
        command={
            "filter": {},
            "$readPreference": {
                "mode": "secondary",
                "maxStalenessSeconds": Decimal128(Decimal("89")),
            },
        },
        error_code=MAX_STALENESS_SECONDS_TOO_SMALL_ERROR,
        msg="find should reject a Decimal128 maxStalenessSeconds of 89, below the minimum of 90.",
    ),
    CommandTestCase(
        "find_rejects_unknown_hedge_field",
        docs=_DOC,
        command={
            "filter": {},
            "$readPreference": {"mode": "nearest", "hedge": {"unknownField": 1}},
        },
        error_code=UNRECOGNIZED_COMMAND_FIELD_ERROR,
        msg="find should reject an unknown field inside the hedge option with error 40415.",
    ),
    CommandTestCase(
        "find_rejects_negative_max_staleness_seconds",
        docs=_DOC,
        command={
            "filter": {},
            "$readPreference": {"mode": "secondary", "maxStalenessSeconds": -1},
        },
        error_code=BAD_VALUE_ERROR,
        msg="find should reject a negative maxStalenessSeconds with BadValue.",
    ),
]

ERROR_TESTS: list[CommandTestCase] = MODE_STRING_TESTS + OPTION_DOCUMENT_TESTS + SUB_OPTION_TESTS


@pytest.mark.parametrize("test", pytest_params(ERROR_TESTS))
def test_read_preference_rejected(collection, test: CommandTestCase):
    """Test $readPreference values that find rejects return the expected error code."""
    collection = test.prepare(collection.database, collection)
    find_body = cast(Dict[str, Any], test.command)
    result = execute_command(collection, {"find": collection.name, **find_body})
    assertResult(result, error_code=test.error_code, msg=test.msg)
