"""
Tests for filtered identifiers that select the same array element.
"""

from dataclasses import dataclass
from typing import Any, Callable, Optional

import pytest

from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import (
    CONFLICTING_UPDATE_OPERATORS_ERROR,
)
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_case import BaseTestCase


@dataclass(frozen=True)
class PositionalFilteredSharedElementPathsCase(BaseTestCase):
    """Test case: setup documents, setup commands, the command under test, an optional read."""

    docs: Optional[list] = None
    steps: tuple = ()
    command: Optional[Callable[[str], Any]] = None
    check: Optional[Callable[[str], Any]] = None
    raw: bool = False
    post: Optional[Callable[[Any], Any]] = None
    props: bool = False


# Property [Shared Element Paths]: Two identifiers selecting one element may write disjoint
# paths but not the same one.
TESTS: list[PositionalFilteredSharedElementPathsCase] = [
    PositionalFilteredSharedElementPathsCase(
        "two_identifiers_same_element_disjoint_nested_paths",
        docs=[{"_id": 1, "xs": [{"k": 1}, {"k": 2}]}],
        command=lambda c: {
            "update": c,
            "updates": [
                {
                    "q": {"_id": 1},
                    "u": {"$set": {"xs.$[i].x.y": 1, "xs.$[j].x.z": 2}},
                    "arrayFilters": [{"i.k": 1}, {"j.k": {"$lte": 1}}],
                }
            ],
        },
        check=lambda c: {"find": c, "filter": {}, "sort": {"_id": 1}},
        expected=[{"_id": 1, "xs": [{"k": 1, "x": {"y": 1, "z": 2}}, {"k": 2}]}],
        msg=("Should apply both nested paths when two identifiers select the same " "element"),
    ),
    PositionalFilteredSharedElementPathsCase(
        "two_identifiers_same_element_terminal_paths_conflict",
        docs=[{"_id": 1, "arr": [1, 2, 3]}],
        command=lambda c: {
            "update": c,
            "updates": [
                {
                    "q": {"_id": 1},
                    "u": {"$set": {"arr.$[i]": 5, "arr.$[j]": 6}},
                    "arrayFilters": [{"i": 2}, {"j": {"$gte": 2, "$lte": 2}}],
                }
            ],
        },
        error_code=CONFLICTING_UPDATE_OPERATORS_ERROR,
        msg="Should reject two terminal paths that write the same selected element",
    ),
]


@pytest.mark.parametrize("test", pytest_params(TESTS))
def test_positional_filtered_shared_element_paths(collection, test):
    """
    Two identifiers selecting one element may write disjoint paths but not the same one.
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
