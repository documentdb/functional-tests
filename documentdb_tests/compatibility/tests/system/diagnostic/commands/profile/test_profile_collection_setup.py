"""Tests for the system.profile collection that profile level 2 uses.

Validates that profile level 2 creates a capped system.profile collection,
accepts an existing capped one, rejects an existing uncapped one, refuses a
drop of the collection while profiling is on, and records update entries.
"""

from __future__ import annotations

import pytest

from documentdb_tests.framework.assertions import assertFailureCode, assertSuccess
from documentdb_tests.framework.error_codes import (
    ILLEGAL_OPERATION_ERROR,
    NAMESPACE_EXISTS_ERROR,
)
from documentdb_tests.framework.executor import execute_command

pytestmark = [pytest.mark.no_parallel]

PROFILE_COLLECTION = "system.profile"
PROFILE_COLLECTION_SIZE = 1024 * 1024


def _value(result, key):
    """Return a field of a command reply, or the error code when the command failed."""
    if isinstance(result, Exception):
        return getattr(result, "code", None) or type(result).__name__
    return result[key]


def _reset_profiling(collection):
    """Turn profiling off and drop the profile collection of the test database."""
    execute_command(collection, {"profile": 0})
    execute_command(collection, {"drop": PROFILE_COLLECTION})


# Property [Profile Collection Creation]: profile level 2 creates system.profile
# as a capped collection when it does not exist, and keeps an existing capped one.
def test_profile_level_2_creates_capped_collection(collection):
    """Test profile level 2 creates a capped system.profile collection."""
    _reset_profiling(collection)
    try:
        set_level = execute_command(collection, {"profile": 2})
        read_level = execute_command(collection, {"profile": -1})
        stats = execute_command(collection, {"collStats": PROFILE_COLLECTION})
        result = {
            "was_before": _value(set_level, "was"),
            "level_after": _value(read_level, "was"),
            "capped": _value(stats, "capped"),
        }
    finally:
        _reset_profiling(collection)
    assertSuccess(
        result,
        {"was_before": 0, "level_after": 2, "capped": True},
        raw_res=True,
        msg="Should create a capped system.profile collection at profile level 2",
    )


def test_profile_level_2_accepts_capped_collection(collection):
    """Test profile level 2 keeps an existing capped system.profile collection."""
    _reset_profiling(collection)
    try:
        execute_command(
            collection,
            {"create": PROFILE_COLLECTION, "capped": True, "size": PROFILE_COLLECTION_SIZE},
        )
        execute_command(collection, {"profile": 2})
        read_level = execute_command(collection, {"profile": -1})
        stats = execute_command(collection, {"collStats": PROFILE_COLLECTION})
        result = {
            "level_after": _value(read_level, "was"),
            "capped": _value(stats, "capped"),
        }
    finally:
        _reset_profiling(collection)
    assertSuccess(
        result,
        {"level_after": 2, "capped": True},
        raw_res=True,
        msg="Should keep the existing capped system.profile collection at profile level 2",
    )


# Property [Profile Collection Errors]: profile level 2 rejects an existing
# system.profile collection that is not capped, the level stays 0 and the
# collection stays uncapped.
def test_profile_level_2_rejects_uncapped_collection(collection):
    """Test profile level 2 fails when system.profile exists and is not capped."""
    _reset_profiling(collection)
    try:
        execute_command(collection, {"create": PROFILE_COLLECTION})
        set_level = execute_command(collection, {"profile": 2})
        read_level = execute_command(collection, {"profile": -1})
        stats = execute_command(collection, {"collStats": PROFILE_COLLECTION})
        result = {
            "set_error_code": _value(set_level, "was"),
            "level_after": _value(read_level, "was"),
            "capped": _value(stats, "capped"),
        }
    finally:
        _reset_profiling(collection)
    assertSuccess(
        result,
        {"set_error_code": NAMESPACE_EXISTS_ERROR, "level_after": 0, "capped": False},
        raw_res=True,
        msg=(
            "Should reject profile level 2 with code 48 for an uncapped system.profile, "
            "keep the level at 0 and leave the collection uncapped"
        ),
    )


# Property [Profile Drop Guard]: a drop of system.profile is rejected while profiling is on.
def test_profile_drop_collection_while_profiling_rejected(collection):
    """Test dropping system.profile fails while profiling is on."""
    _reset_profiling(collection)
    try:
        execute_command(collection, {"profile": 2})
        result = execute_command(collection, {"drop": PROFILE_COLLECTION})
    finally:
        _reset_profiling(collection)
    assertFailureCode(
        result,
        ILLEGAL_OPERATION_ERROR,
        msg="Should reject a drop of system.profile with code 20 while profiling is on",
    )


# Property [Profile Entry Fields]: an update at profile level 2 writes an
# entry with the op type, the namespace and the update command document.
def test_profile_update_entry_fields(collection):
    """Test an update at profile level 2 writes an entry with its command fields."""
    collection.insert_one({"_id": 5, "x": 0})
    _reset_profiling(collection)
    try:
        execute_command(collection, {"profile": 2})
        collection.update_one({"_id": 5}, {"$inc": {"x": 1}})
        result = execute_command(
            collection,
            {
                "find": PROFILE_COLLECTION,
                "filter": {"ns": collection.full_name, "op": "update"},
                "projection": {"_id": 0, "op": 1, "ns": 1, "command": 1},
            },
        )
    finally:
        _reset_profiling(collection)
    assertSuccess(
        result,
        [
            {
                "op": "update",
                "ns": collection.full_name,
                "command": {
                    "q": {"_id": 5},
                    "u": {"$inc": {"x": 1}},
                    "multi": False,
                    "upsert": False,
                },
            }
        ],
        msg="Should write an update entry with its namespace and command fields",
    )
