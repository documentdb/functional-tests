"""
Tests for $set on fields of _id in an upsert.
"""

from dataclasses import dataclass
from typing import Any, Callable, Optional

import pytest

from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import (
    IMMUTABLE_FIELD_ERROR,
)
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_case import BaseTestCase


@dataclass(frozen=True)
class SetUpsertIdSubfieldCase(BaseTestCase):
    """Test case: setup documents, setup commands, the command under test, an optional read."""

    docs: Optional[list] = None
    steps: tuple = ()
    command: Optional[Callable[[str], Any]] = None
    check: Optional[Callable[[str], Any]] = None
    raw: bool = False
    post: Optional[Callable[[Any], Any]] = None
    props: bool = False


# Property [Upsert Id Subfield]: An upsert builds _id from $set subfields of _id.
TESTS: list[SetUpsertIdSubfieldCase] = [
    SetUpsertIdSubfieldCase(
        "upsert_set_id_subfield_creates_document",
        command=lambda c: {
            "update": c,
            "updates": [{"q": {"x": 1}, "u": {"$set": {"_id.b": 1}}, "upsert": True}],
        },
        check=lambda c: {"find": c, "filter": {}},
        expected=[{"_id": {"b": 1}, "x": 1}],
        msg="Should build the _id document from one $set subfield",
    ),
    SetUpsertIdSubfieldCase(
        "upsert_set_two_id_subfields_rejected",
        command=lambda c: {
            "update": c,
            "updates": [{"q": {"x": 1}, "u": {"$set": {"_id.a": 1, "_id.b": 2}}, "upsert": True}],
        },
        check=lambda c: {"find": c, "filter": {}},
        error_code=IMMUTABLE_FIELD_ERROR,
        msg="Should reject building _id from two $set subfields in one upsert",
    ),
]


@pytest.mark.parametrize("test", pytest_params(TESTS))
def test_set_upsert_id_subfield(collection, test):
    """An upsert builds _id from $set subfields of _id."""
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
