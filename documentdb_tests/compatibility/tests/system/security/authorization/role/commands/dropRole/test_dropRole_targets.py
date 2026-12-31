"""Tests for dropRole of a built-in role."""

from __future__ import annotations

import pytest

from documentdb_tests.compatibility.tests.core.utils.command_test_case import CommandTestCase
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import BAD_VALUE_ERROR
from documentdb_tests.framework.executor import execute_admin_command
from documentdb_tests.framework.parametrize import pytest_params

# Property [dropRole Targets]: a built-in role cannot be dropped.
DROP_ROLE_TARGET_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        "builtin_role_rejected",
        command={"dropRole": "read"},
        error_code=BAD_VALUE_ERROR,
        msg="dropRole of a built-in role should fail with error 2",
    ),
]


@pytest.mark.admin
@pytest.mark.parametrize("test", pytest_params(DROP_ROLE_TARGET_TESTS))
def test_dropRole_targets(collection, test):
    """Test dropRole targets the server refuses."""
    result = execute_admin_command(collection, test.build_command(None))
    assertResult(result, error_code=test.error_code, msg=test.msg)
