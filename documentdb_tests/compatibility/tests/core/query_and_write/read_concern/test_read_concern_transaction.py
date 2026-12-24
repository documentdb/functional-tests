"""Tests for readConcern on find commands inside a multi-document transaction.

Covers an invalid level on the first command, a level a transaction does not
allow on the first command, and a readConcern on a later command.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List

import pytest

from documentdb_tests.framework.assertions import assertFailureCode
from documentdb_tests.framework.error_codes import BAD_VALUE_ERROR, INVALID_OPTIONS_ERROR
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_case import BaseTestCase

pytestmark = [pytest.mark.requires(transactions=True), pytest.mark.transactions]


@dataclass(frozen=True)
class TransactionReadConcernTest(BaseTestCase):
    """A find with read_concern, run after earlier_finds finds of the same transaction."""

    earlier_finds: int = 0
    read_concern: Dict[str, Any] = field(default_factory=dict)


# Property [Read Concern In A Transaction]: the first command of a transaction
# takes only the local, majority or snapshot level, and no later command may
# carry a readConcern.
TRANSACTION_READ_CONCERN_TESTS: List[TransactionReadConcernTest] = [
    TransactionReadConcernTest(
        "txn_invalid_level_first",
        read_concern={"level": "bogus"},
        error_code=BAD_VALUE_ERROR,
        msg="The first command of a transaction should reject an unknown level with BadValue",
    ),
    TransactionReadConcernTest(
        "txn_level_available",
        read_concern={"level": "available"},
        error_code=INVALID_OPTIONS_ERROR,
        msg="The first command of a transaction should reject level available with InvalidOptions",
    ),
    TransactionReadConcernTest(
        "later_command_level_local",
        earlier_finds=1,
        read_concern={"level": "local"},
        error_code=INVALID_OPTIONS_ERROR,
        msg="A later command of a transaction should reject a readConcern with InvalidOptions",
    ),
]


@pytest.mark.parametrize("test", pytest_params(TRANSACTION_READ_CONCERN_TESTS))
def test_read_concern_in_transaction(collection, test):
    """Test readConcern validation on find commands inside a transaction."""
    collection.insert_one({"_id": 1})
    with collection.database.client.start_session() as session:
        session.start_transaction()
        for _ in range(test.earlier_finds):
            execute_command(collection, {"find": collection.name, "filter": {}}, session=session)
        result = execute_command(
            collection,
            {"find": collection.name, "filter": {}, "readConcern": test.read_concern},
            session=session,
        )
    assertFailureCode(result, test.error_code, msg=test.msg)
