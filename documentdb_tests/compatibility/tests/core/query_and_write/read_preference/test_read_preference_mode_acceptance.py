"""$readPreference acceptance with find: three modes and the allowed sub-option values."""

from typing import Any, Dict, cast

import pytest

from documentdb_tests.compatibility.tests.core.utils.command_test_case import CommandTestCase
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

_DOC = [{"_id": 1, "x": 1}]

# Property [Mode]: each documented mode string is accepted and find returns the stored document.
MODE_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        "find_accepts_mode_primary",
        docs=_DOC,
        command={"filter": {}, "$readPreference": {"mode": "primary"}},
        expected=_DOC,
        msg="find should accept $readPreference mode 'primary' and return the document.",
    ),
    CommandTestCase(
        "find_accepts_mode_primaryPreferred",
        docs=_DOC,
        command={"filter": {}, "$readPreference": {"mode": "primaryPreferred"}},
        expected=_DOC,
        msg="find should accept $readPreference mode 'primaryPreferred' and return the document.",
    ),
    CommandTestCase(
        "find_accepts_mode_secondaryPreferred",
        docs=_DOC,
        command={"filter": {}, "$readPreference": {"mode": "secondaryPreferred"}},
        expected=_DOC,
        msg="find should accept $readPreference mode 'secondaryPreferred' and return the document.",
    ),
]

# Property [Sub-options]: documented sub-option values that are allowed are accepted.
SUB_OPTION_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        "find_accepts_empty_tags_with_primary",
        docs=_DOC,
        command={"filter": {}, "$readPreference": {"mode": "primary", "tags": []}},
        expected=_DOC,
        msg="find should accept an empty tags array with mode 'primary'.",
    ),
    CommandTestCase(
        "find_accepts_fractional_max_staleness_seconds",
        docs=_DOC,
        command={
            "filter": {},
            "$readPreference": {"mode": "secondary", "maxStalenessSeconds": 90.5},
        },
        expected=_DOC,
        msg="find should accept a fractional maxStalenessSeconds above the 90 second minimum.",
    ),
    CommandTestCase(
        "find_accepts_primary_with_hedge_disabled",
        docs=_DOC,
        command={"filter": {}, "$readPreference": {"mode": "primary", "hedge": {"enabled": False}}},
        expected=_DOC,
        msg="find should accept a hedge option with enabled false and mode 'primary'.",
    ),
]

ACCEPTANCE_TESTS: list[CommandTestCase] = MODE_TESTS + SUB_OPTION_TESTS


@pytest.mark.parametrize("test", pytest_params(ACCEPTANCE_TESTS))
def test_read_preference_mode_acceptance(collection, test: CommandTestCase):
    """Test $readPreference values that find accepts."""
    collection = test.prepare(collection.database, collection)
    find_body = cast(Dict[str, Any], test.command)
    result = execute_command(collection, {"find": collection.name, **find_body})
    assertResult(result, expected=test.expected, msg=test.msg)
