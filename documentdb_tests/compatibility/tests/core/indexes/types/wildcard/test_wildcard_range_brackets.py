"""Tests hinted wildcard index results for Timestamp and date range bounds."""

from datetime import datetime, timezone

import pytest
from bson import MaxKey, MinKey, Timestamp

from documentdb_tests.compatibility.tests.core.indexes.commands.utils.index_test_case import (
    IndexQueryTestCase,
)
from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

pytestmark = pytest.mark.index


def _ids(*ids):
    """Build the expected result: documents projected to _id, in _id order."""
    return [{"_id": i} for i in ids]


_INDEXES_1 = ({"key": {"$**": 1}, "name": "wc"},)

_DOCS_1 = (
    {"_id": 1, "a": MinKey()},
    {"_id": 2, "a": None},
    {"_id": 3, "a": 5},
    {"_id": 4, "a": "t1"},
    {"_id": 5, "a": Timestamp(1000, 1)},
    {"_id": 6, "a": Timestamp(2000, 5)},
    {"_id": 7, "a": MaxKey()},
    {"_id": 8, "a": datetime(2020, 1, 1, tzinfo=timezone.utc)},
    {"_id": 9, "a": datetime(2021, 6, 1, tzinfo=timezone.utc)},
    {"_id": 10, "z": 1},
)


# Property [Bracket Bounds]: a range bound of Timestamp or date on a hinted wildcard index returns
# only the values of the bound's own type bracket.
BRACKET_BOUNDS_TESTS: list[IndexQueryTestCase] = [
    IndexQueryTestCase(
        id="lt_timestamp",
        indexes=_INDEXES_1,
        doc=_DOCS_1,
        filter={"a": {"$lt": Timestamp(2000, 5)}},
        hint="wc",
        expected=_ids(5),
        msg="Should return only the smaller Timestamp for $lt a Timestamp",
    ),
    IndexQueryTestCase(
        id="gt_date",
        indexes=_INDEXES_1,
        doc=_DOCS_1,
        filter={"a": {"$gt": datetime(2020, 1, 1, tzinfo=timezone.utc)}},
        hint="wc",
        expected=_ids(9),
        msg="Should return only the later date for $gt a date, and no Timestamp",
    ),
]

ALL_TESTS = BRACKET_BOUNDS_TESTS


@pytest.mark.parametrize("test", pytest_params(ALL_TESTS))
def test_wildcard_range_brackets(collection, test):
    """Test hinted wildcard index results for each range bound."""
    collection.insert_many(list(test.doc))
    collection.database.command({"createIndexes": collection.name, "indexes": list(test.indexes)})
    cmd = {
        "find": collection.name,
        "filter": test.filter,
        "projection": {"_id": 1},
        "sort": {"_id": 1},
        "hint": test.hint,
    }
    result = execute_command(collection, cmd)
    assertResult(result, expected=test.expected, error_code=test.error_code, msg=test.msg)
