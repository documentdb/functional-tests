"""Tests for rename change-stream events across stream scopes."""

from __future__ import annotations

from dataclasses import dataclass

import pytest

from documentdb_tests.compatibility.tests.changeStreams.utils.change_stream import (
    collect_until_marker,
    open_change_stream,
)
from documentdb_tests.framework.assertions import assertProperties
from documentdb_tests.framework.executor import execute_admin_command, execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.property_checks import Eq, IsType, Len
from documentdb_tests.framework.test_case import BaseTestCase

pytestmark = [pytest.mark.requires(change_streams=True), pytest.mark.aggregate]


@dataclass(frozen=True)
class RenameScopeTestCase(BaseTestCase):
    """A renameCollection inside one database read from a stream of a given scope.

    Attributes:
        scope: The stream scope, database or cluster
        drop_target: Whether the target collection exists and is dropped by the rename
    """

    scope: str = "database"
    drop_target: bool = False


# Property [Rename Scope]: a rename is reported as exactly one rename event, with the source
# and target namespaces, and no create or drop event, at both database and cluster scope.
RENAME_SCOPE_TESTS: list[RenameScopeTestCase] = [
    RenameScopeTestCase(
        f"rename_{scope}_scope_single_event",
        scope=scope,
        expected={
            "renames": Eq([{"from": "source", "to": "target"}]),
            "dropTarget": Eq([None]),
            "others": Len(0),
        },
        msg=f"Should report one rename event with no create or drop at {scope} scope",
    )
    for scope in ("database", "cluster")
] + [
    RenameScopeTestCase(
        f"rename_drop_target_{scope}_scope",
        scope=scope,
        drop_target=True,
        expected={
            "renames": Eq([{"from": "source", "to": "target"}]),
            "dropTarget.0": IsType("binData"),
            "others": Len(0),
        },
        msg=f"Should report one rename event with the dropped target uuid at {scope} scope",
    )
    for scope in ("database", "cluster")
]


@pytest.mark.parametrize("test_case", pytest_params(RENAME_SCOPE_TESTS))
def test_rename_scopes(collection, test_case: RenameScopeTestCase):
    """Test a rename produces exactly one rename event at database and cluster scope."""
    db = collection.database
    source, target, marker = (db[f"{collection.name}_{n}"] for n in ("source", "target", "marker"))
    execute_command(collection, {"insert": source.name, "documents": [{"_id": 1}]})
    execute_command(collection, {"create": marker.name})
    if test_case.drop_target:
        execute_command(collection, {"insert": target.name, "documents": [{"_id": 2}]})
    with open_change_stream(collection, scope=test_case.scope) as stream:
        execute_admin_command(
            collection,
            {
                "renameCollection": f"{db.name}.{source.name}",
                "to": f"{db.name}.{target.name}",
                "dropTarget": test_case.drop_target,
            },
        )
        events = [e for e in collect_until_marker(stream, marker) if e["ns"]["db"] == db.name]
    prefix = f"{collection.name}_"
    renames = [e for e in events if e["operationType"] == "rename"]
    result = {
        "renames": [
            {
                "from": e["ns"]["coll"].removeprefix(prefix),
                "to": e["to"]["coll"].removeprefix(prefix),
            }
            for e in renames
        ],
        "dropTarget": [e.get("operationDescription", {}).get("dropTarget") for e in renames],
        "others": [e for e in events if e["operationType"] in ("create", "drop")],
    }
    assertProperties(result, test_case.expected, msg=test_case.msg, raw_res=True)


# Property [Rename Then Create]: creating a collection under the name a rename vacated is
# reported as a create event after the rename event.
def test_rename_then_create_same_name_database_scope(collection):
    """Test a create of the vacated source name follows the rename event."""
    db = collection.database
    source, target, marker = (db[f"{collection.name}_{n}"] for n in ("source", "target", "marker"))
    execute_command(collection, {"insert": source.name, "documents": [{"_id": 1}]})
    execute_command(collection, {"create": marker.name})
    with open_change_stream(collection, scope="database") as stream:
        execute_admin_command(
            collection,
            {"renameCollection": f"{db.name}.{source.name}", "to": f"{db.name}.{target.name}"},
        )
        execute_command(collection, {"create": source.name})
        events = collect_until_marker(stream, marker)
    result = {
        "sequence": [
            [e["operationType"], e["ns"]["coll"].removeprefix(f"{collection.name}_")]
            for e in events
            if e["operationType"] in ("rename", "create") and e["ns"]["coll"] != marker.name
        ]
    }
    assertProperties(
        result,
        {"sequence": Eq([["rename", "source"], ["create", "source"]])},
        msg="Should report the rename of the source, then the create of the same name",
        raw_res=True,
    )
