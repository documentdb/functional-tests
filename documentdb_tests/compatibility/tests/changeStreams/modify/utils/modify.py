"""Helpers specific to collMod Modify change-stream events."""

from __future__ import annotations

from typing import Any

from documentdb_tests.compatibility.tests.changeStreams.utils.change_stream import (
    command_result_or_raise,
)
from documentdb_tests.framework.executor import execute_command

OLD_VALIDATOR = {
    "$jsonSchema": {
        "bsonType": "object",
        "required": ["name"],
    }
}

NEW_VALIDATOR = {
    "$jsonSchema": {
        "bsonType": "object",
        "required": ["name", "email"],
        "properties": {
            "name": {"bsonType": "string"},
            "email": {"bsonType": "string"},
        },
    }
}


def modify_events(
    events: list[dict[str, Any]],
    database_name: str,
    collection_name: str,
) -> list[dict[str, Any]]:
    """Return Modify events for one collection."""
    return [
        event
        for event in events
        if event.get("operationType") == "modify"
        and event.get("ns")
        == {
            "db": database_name,
            "coll": collection_name,
        }
    ]


def modify_result(command_result, events, collection) -> dict[str, Any]:
    """Return the command outcome and Modify events for one collection."""
    return {
        "commandSucceeded": command_succeeded(command_result),
        "commandCode": getattr(command_result, "code", None),
        "modifyEvents": modify_events(
            events,
            collection.database.name,
            collection.name,
        ),
    }


def command_succeeded(command_result) -> bool:
    """Return whether execute_command returned a successful command document."""
    return isinstance(command_result, dict) and command_result.get("ok") == 1


def create_ttl_index(collection, ttl: int = 3600) -> None:
    """Create the TTL index shared by Modify-event tests."""
    collection.create_index(
        "createdAt",
        name="createdAt_1",
        expireAfterSeconds=ttl,
    )


def index_specification(collection, index_name: str) -> dict[str, Any]:
    """Read one index specification in the shape returned by listIndexes."""
    result = command_result_or_raise(
        execute_command(
            collection,
            {"listIndexes": collection.name, "cursor": {}},
        )
    )
    for specification in result["cursor"]["firstBatch"]:
        if specification["name"] == index_name:
            return dict(specification)
    raise LookupError(f"index {index_name!r} was not returned by listIndexes")


def collection_specification(collection) -> dict[str, Any]:
    """Return one collection entry in the shape reported by listCollections."""
    result = command_result_or_raise(
        execute_command(
            collection,
            {
                "listCollections": 1,
                "filter": {"name": collection.name},
            },
        )
    )
    return dict(result["cursor"]["firstBatch"][0])
