"""
Tests for a replacement upsert whose query names a path inside _id.
"""

from dataclasses import dataclass
from typing import Any, Callable, Optional

import pytest

from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import (
    FIELD_NOT_EXACTLY_SPECIFIED_ERROR,
)
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_case import BaseTestCase


@dataclass(frozen=True)
class UpdateUpsertDottedIdQueryCase(BaseTestCase):
    """Test case: setup documents, setup commands, the command under test, an optional read."""

    docs: Optional[list] = None
    steps: tuple = ()
    command: Optional[Callable[[str], Any]] = None
    check: Optional[Callable[[str], Any]] = None
    raw: bool = False
    post: Optional[Callable[[Any], Any]] = None
    props: bool = False


# Property [Dotted Id Query]: A replacement upsert cannot build _id from a dotted query path; an
# operator update can.
TESTS: list[UpdateUpsertDottedIdQueryCase] = [
    UpdateUpsertDottedIdQueryCase(
        "upsert_replacement_with_dotted_id_query_rejected",
        command=lambda c: {
            "update": c,
            "updates": [{"q": {"_id.a": 1}, "u": {"x": 1}, "upsert": True}],
        },
        error_code=FIELD_NOT_EXACTLY_SPECIFIED_ERROR,
        msg="Should reject a replacement upsert whose query names one path inside _id",
    ),
    UpdateUpsertDottedIdQueryCase(
        "upsert_replacement_with_two_dotted_id_paths_rejected",
        command=lambda c: {
            "update": c,
            "updates": [{"q": {"_id.a": 1, "_id.b": 2}, "u": {"x": 1}, "upsert": True}],
        },
        error_code=FIELD_NOT_EXACTLY_SPECIFIED_ERROR,
        msg=("Should reject a replacement upsert whose query names two paths inside " "_id"),
    ),
    UpdateUpsertDottedIdQueryCase(
        "upsert_operator_update_with_dotted_id_query_creates_document",
        command=lambda c: {
            "update": c,
            "updates": [{"q": {"_id.a": 1}, "u": {"$set": {"x": 1}}, "upsert": True}],
        },
        check=lambda c: {"find": c, "filter": {}},
        expected=[{"_id": {"a": 1}, "x": 1}],
        msg=("Should build the _id document from a dotted _id query for an operator " "update"),
    ),
]


@pytest.mark.parametrize("test", pytest_params(TESTS))
def test_update_upsert_dotted_id_query(collection, test):
    """
    A replacement upsert cannot build _id from a dotted query path; an operator update can.
    """
    if test.docs:
        collection.insert_many(test.docs)
    for step in test.steps:
        execute_command(collection, step(collection.name))
    result = execute_command(collection, test.command(collection.name))
    if test.check and test.error_code is None:
        result = execute_command(collection, test.check(collection.name))
    assertResult(
        result,
        expected=test.expected,
        error_code=test.error_code,
        msg=test.msg,
        raw_res=test.raw,
        properties=test.props,
        transform=test.post,
    )
