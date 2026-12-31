"""Tests for a multi-document insert inside a transaction that hits a duplicate _id.

Validates that the reply of an ordered and of an unordered insert reports the
documents written before the duplicate and one duplicate key write error at the
duplicate's index.
"""

from __future__ import annotations

from dataclasses import dataclass

import pytest

from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import DUPLICATE_KEY_ERROR
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.property_checks import Eq, Len
from documentdb_tests.framework.test_case import BaseTestCase

pytestmark = [pytest.mark.insert, pytest.mark.requires(transactions=True)]


@dataclass(frozen=True)
class TransactionInsertTest(BaseTestCase):
    """Insert sent inside a transaction.

    Attributes:
        ordered: The insert's ordered field.
    """

    ordered: bool = True


# Property [insert Transaction Errors]: inside a transaction, an insert whose second
# document repeats a stored _id writes the first document and stops there, ordered or
# not, with one duplicate key write error at index 1.
TRANSACTION_INSERT_TESTS: list[TransactionInsertTest] = [
    TransactionInsertTest(
        "txn_duplicate_id_unordered",
        ordered=False,
        expected={
            "ok": Eq(1.0),
            "n": Eq(1),
            "writeErrors": Len(1),
            "writeErrors.0.index": Eq(1),
            "writeErrors.0.code": Eq(DUPLICATE_KEY_ERROR),
        },
        msg="An unordered insert in a transaction should stop at the duplicate _id",
    ),
    TransactionInsertTest(
        "txn_duplicate_id_ordered",
        ordered=True,
        expected={
            "ok": Eq(1.0),
            "n": Eq(1),
            "writeErrors": Len(1),
            "writeErrors.0.index": Eq(1),
            "writeErrors.0.code": Eq(DUPLICATE_KEY_ERROR),
        },
        msg="An ordered insert in a transaction should stop at the duplicate _id",
    ),
]


@pytest.mark.parametrize("test", pytest_params(TRANSACTION_INSERT_TESTS))
def test_insert_transaction_duplicate_id(collection, test):
    """Test the reply of an insert in a transaction whose second document is a duplicate."""
    collection.insert_one({"_id": 7})
    with collection.database.client.start_session() as session:
        session.start_transaction()
        result = execute_command(
            collection,
            {
                "insert": collection.name,
                "documents": [{"_id": 20}, {"_id": 7}, {"_id": 21}],
                "ordered": test.ordered,
            },
            session=session,
        )
        try:
            session.abort_transaction()
        except Exception:
            pass
    assertResult(result, expected=test.expected, raw_res=True, msg=test.msg)
