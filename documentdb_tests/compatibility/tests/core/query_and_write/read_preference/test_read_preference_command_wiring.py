"""$readPreference on count and insert: the option is parsed and validated on other commands."""

import pytest

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandContext,
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import BAD_VALUE_ERROR
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

_DOC = [{"_id": 1, "x": 1}]

# Property [Wiring]: a read and a write command both accept a valid mode and reject an unknown one.
WIRING_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        "count_accepts_mode_secondary",
        docs=_DOC,
        command=lambda ctx: {
            "count": ctx.collection,
            "query": {},
            "$readPreference": {"mode": "secondary"},
        },
        expected={"n": 1, "ok": 1.0},
        msg="count should accept $readPreference mode 'secondary' and count the document.",
    ),
    CommandTestCase(
        "count_rejects_unknown_mode",
        docs=_DOC,
        command=lambda ctx: {
            "count": ctx.collection,
            "query": {},
            "$readPreference": {"mode": "fastest"},
        },
        error_code=BAD_VALUE_ERROR,
        msg="count should reject an unknown $readPreference mode with BadValue.",
    ),
    CommandTestCase(
        "insert_accepts_mode_secondary",
        command=lambda ctx: {
            "insert": ctx.collection,
            "documents": [{"_id": 2, "x": 2}],
            "$readPreference": {"mode": "secondary"},
        },
        expected={"n": 1, "ok": 1.0},
        msg="insert should accept $readPreference mode 'secondary' and insert the document.",
    ),
    CommandTestCase(
        "insert_rejects_unknown_mode",
        command=lambda ctx: {
            "insert": ctx.collection,
            "documents": [{"_id": 2, "x": 2}],
            "$readPreference": {"mode": "fastest"},
        },
        error_code=BAD_VALUE_ERROR,
        msg="insert should reject an unknown $readPreference mode with BadValue.",
    ),
]


@pytest.mark.parametrize("test", pytest_params(WIRING_TESTS))
def test_read_preference_command_wiring(collection, test: CommandTestCase):
    """Test $readPreference is validated by count and insert."""
    collection = test.prepare(collection.database, collection)
    ctx = CommandContext.from_collection(collection)
    result = execute_command(collection, test.build_command(ctx))
    assertResult(
        result,
        expected=test.build_expected(ctx),
        error_code=test.error_code,
        msg=test.msg,
        partial=True,
    )
