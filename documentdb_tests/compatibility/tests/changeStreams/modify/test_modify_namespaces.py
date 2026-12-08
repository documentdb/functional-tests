"""Tests for namespace preservation in collMod Modify events."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

import pytest

from documentdb_tests.compatibility.tests.changeStreams.modify.utils.modify import (
    modify_result,
)
from documentdb_tests.compatibility.tests.changeStreams.utils.change_stream import (
    collect_until_marker,
    open_change_stream,
)
from documentdb_tests.framework.assertions import assertProperties
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.property_checks import Eq, Len
from documentdb_tests.framework.test_case import BaseTestCase

pytestmark = [
    pytest.mark.requires(change_streams=True),
    pytest.mark.collection_mgmt,
    pytest.mark.aggregate,
]


def _fixture_name(name: str) -> str:
    """Return the fixture-provided namespace name unchanged."""
    return name


def _long_collection_name(name: str) -> str:
    """Return a 64-character collection name."""
    return (name + "_" + ("c" * 64))[:64]


def _special_collection_name(name: str) -> str:
    """Return a collection name containing punctuation and non-ASCII text."""
    return f"{name}.éditions"


def _long_database_name(name: str) -> str:
    """Return a long database name while preserving the fixture's unique suffix."""
    unique_suffix = name[-16:]
    return ("d" * (62 - len(unique_suffix))) + "_" + unique_suffix


def _special_database_name(name: str) -> str:
    """Return a database name containing punctuation and non-ASCII text."""
    return f"{name[:48]}-é"


@dataclass(frozen=True)
class NamespaceTestCase(BaseTestCase):
    """Database and collection name builders for one namespace case."""

    collection_name_builder: Callable[[str], str] = _fixture_name
    database_name_builder: Callable[[str], str] | None = None


# Property [Namespace Preservation]: Modify events retain compatible long and
# special database and collection names.
NAMESPACE_TESTS = [
    NamespaceTestCase(
        "long_collection",
        collection_name_builder=_long_collection_name,
        msg="a Modify event should preserve a long collection name",
    ),
    NamespaceTestCase(
        "special_collection",
        collection_name_builder=_special_collection_name,
        msg="a Modify event should preserve a special collection name",
    ),
    NamespaceTestCase(
        "long_database",
        database_name_builder=_long_database_name,
        msg="a Modify event should preserve a long database name",
    ),
    NamespaceTestCase(
        "special_database",
        database_name_builder=_special_database_name,
        msg="a Modify event should preserve a special database name",
    ),
]


@pytest.mark.index
@pytest.mark.parametrize(
    "test",
    pytest_params(NAMESPACE_TESTS),
)
def test_modify_event_preserves_namespace(collection, register_db_cleanup, test):
    """Preserve long and special database and collection names in the event."""
    target_database = collection.database
    collection_name = test.collection_name_builder(collection.name)

    if test.database_name_builder is not None:
        database_name = test.database_name_builder(target_database.name)
        register_db_cleanup(database_name)
        target_database = target_database.client[database_name]

    target_database.create_collection(collection_name)
    target = target_database[collection_name]
    target.create_index(
        "createdAt",
        name="createdAt_1",
        expireAfterSeconds=3600,
    )

    with open_change_stream(target, scope="database") as stream:
        command_result = execute_command(
            target,
            {
                "collMod": target.name,
                "index": {
                    "name": "createdAt_1",
                    "expireAfterSeconds": 7200,
                },
            },
        )
        events = collect_until_marker(stream, target)
    result = modify_result(command_result, events, target)

    assertProperties(
        result,
        {
            "commandSucceeded": Eq(True),
            "modifyEvents": Len(1),
            "modifyEvents.0.ns": Eq(
                {
                    "db": target.database.name,
                    "coll": target.name,
                }
            ),
        },
        msg=test.msg,
        raw_res=True,
    )
