"""Tests for common command fields on find.

Validates the dollar-prefixed maxTimeMS field and a txnNumber on find outside a
transaction.
"""

from __future__ import annotations

import pytest
from bson import Int64

from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import (
    NOT_A_RETRYABLE_WRITE_COMMAND_ERROR,
    UNRECOGNIZED_COMMAND_FIELD_ERROR,
)
from documentdb_tests.framework.executor import execute_command


# Property [Dollar-prefixed maxTimeMS]: $maxTimeMS is not a find field.
def test_find_dollar_max_time_ms_rejected(collection):
    """Test find rejects the dollar-prefixed $maxTimeMS field."""
    result = execute_command(collection, {"find": collection.name, "$maxTimeMS": 500})
    assertResult(
        result,
        error_code=UNRECOGNIZED_COMMAND_FIELD_ERROR,
        msg="find should reject $maxTimeMS as an unknown field",
    )


# Property [txnNumber Outside A Transaction]: find is not a retryable write, so
# a txnNumber without autocommit is rejected.
@pytest.mark.requires(transactions=True)
def test_find_txn_number_not_retryable_write(collection):
    """Test find rejects a txnNumber outside a transaction."""
    result = execute_command(collection, {"find": collection.name, "txnNumber": Int64(1)})
    assertResult(
        result,
        error_code=NOT_A_RETRYABLE_WRITE_COMMAND_ERROR,
        msg="find should reject a txnNumber outside a transaction",
    )
