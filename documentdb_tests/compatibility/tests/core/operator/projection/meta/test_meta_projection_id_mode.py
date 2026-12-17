"""Tests for find projections whose only field operator is $meta, combined with _id.

Covers how _id sets the projection mode when $meta does not include or exclude by itself.
"""

from dataclasses import dataclass, field
from typing import Any

import pytest

from documentdb_tests.framework.assertions import assertProperties
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.property_checks import Exists, IsType, NotExists
from documentdb_tests.framework.test_case import BaseTestCase


@dataclass(frozen=True)
class MetaIdModeTest(BaseTestCase):
    """Test case for a $meta projection with an _id specification."""

    projection: dict = field(default_factory=dict)
    checks: dict[str, Any] = field(default_factory=dict)


# Property [Mode From _id]: a find projection holding only a $meta field takes its mode from
# _id: _id: 1 keeps only _id and the $meta field, _id: 0 keeps every other field, and with no
# _id the whole document is returned with the $meta field added.
META_ID_MODE_TESTS: list[MetaIdModeTest] = [
    MetaIdModeTest(
        "id_included",
        projection={"s": {"$meta": "textScore"}, "_id": 1},
        checks={"_id": Exists(), "body": NotExists(), "n": NotExists(), "s": IsType("double")},
        msg="$meta with _id: 1 should return only _id and the score",
    ),
    MetaIdModeTest(
        "id_excluded",
        projection={"s": {"$meta": "textScore"}, "_id": 0},
        checks={"_id": NotExists(), "body": Exists(), "n": Exists(), "s": IsType("double")},
        msg="$meta with _id: 0 should return every field except _id, with the score",
    ),
    MetaIdModeTest(
        "id_absent",
        projection={"s": {"$meta": "textScore"}},
        checks={"_id": Exists(), "body": Exists(), "n": Exists(), "s": IsType("double")},
        msg="$meta without _id should return the whole document with the score",
    ),
]


@pytest.mark.parametrize("test", pytest_params(META_ID_MODE_TESTS))
def test_meta_projection_id_mode(collection, test):
    """Test the projection mode of a $meta-only projection with _id."""
    collection.insert_one({"_id": 7, "body": "red fox", "n": 3})
    collection.create_index([("body", "text")])
    result = execute_command(
        collection,
        {
            "find": collection.name,
            "filter": {"$text": {"$search": "fox"}},
            "projection": test.projection,
        },
    )
    assertProperties(result, test.checks, msg=test.msg)
