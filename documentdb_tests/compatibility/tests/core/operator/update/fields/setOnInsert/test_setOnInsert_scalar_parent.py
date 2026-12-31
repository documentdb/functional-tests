"""
Tests for $setOnInsert through a scalar parent without an upsert.
"""

from dataclasses import dataclass
from typing import Any, Callable, Optional

import pytest

from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_case import BaseTestCase


@dataclass(frozen=True)
class SetoninsertScalarParentCase(BaseTestCase):
    """Test case: setup documents, setup commands, the command under test, an optional read."""

    docs: Optional[list] = None
    steps: tuple = ()
    command: Optional[Callable[[str], Any]] = None
    check: Optional[Callable[[str], Any]] = None
    raw: bool = False
    post: Optional[Callable[[Any], Any]] = None
    props: bool = False


# Property [Scalar Parent Without Upsert]: $setOnInsert through a scalar parent is ignored when
# no document is inserted.
TESTS: list[SetoninsertScalarParentCase] = [
    SetoninsertScalarParentCase(
        "scalar_parent_path_without_upsert_is_noop",
        docs=[{"_id": 1, "xs": 2}],
        command=lambda c: {
            "update": c,
            "updates": [{"q": {"_id": 1}, "u": {"$setOnInsert": {"xs.b": 1}}}],
        },
        raw=True,
        expected={"n": 1, "nModified": 0, "ok": 1.0},
        msg="Should match one document and modify none",
    ),
    SetoninsertScalarParentCase(
        "scalar_parent_path_with_set_applies_only_set",
        docs=[{"_id": 1, "xs": 2}],
        command=lambda c: {
            "update": c,
            "updates": [{"q": {"_id": 1}, "u": {"$setOnInsert": {"xs.b": 1}, "$set": {"c": 3}}}],
        },
        check=lambda c: {"find": c, "filter": {}, "sort": {"_id": 1}},
        expected=[{"_id": 1, "xs": 2, "c": 3}],
        msg="Should apply only the $set when $setOnInsert crosses a scalar",
    ),
]


@pytest.mark.parametrize("test", pytest_params(TESTS))
def test_setOnInsert_scalar_parent(collection, test):
    """$setOnInsert through a scalar parent is ignored when no document is inserted."""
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
