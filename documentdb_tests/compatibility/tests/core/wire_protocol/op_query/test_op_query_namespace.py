"""Tests for OP_QUERY requests on a namespace that is not a $cmd namespace."""

from __future__ import annotations

from dataclasses import dataclass

import pytest

from documentdb_tests.framework.assertions import assertResult
from documentdb_tests.framework.error_codes import OP_QUERY_NOT_SUPPORTED_ERROR
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.test_case import BaseTestCase
from documentdb_tests.framework.wire_messages import op_query, send_message


@dataclass(frozen=True)
class NamespaceTest(BaseTestCase):
    """An OP_QUERY sent to the namespace collection_name builds from the test's collection."""

    collection_name: str = ""
    query: dict | None = None


# Property [Namespace Without $cmd]: an OP_QUERY whose collection is not $cmd
# is a legacy find, which is rejected whatever the query document holds.
NAMESPACE_TESTS: list[NamespaceTest] = [
    NamespaceTest(
        "collection_namespace",
        collection_name="{coll}",
        query={},
        error_code=OP_QUERY_NOT_SUPPORTED_ERROR,
        msg="Should reject an OP_QUERY on a collection namespace with error 5739101",
    ),
    NamespaceTest(
        "dotted_collection_namespace",
        collection_name="{coll}.sub",
        query={},
        error_code=OP_QUERY_NOT_SUPPORTED_ERROR,
        msg="Should reject an OP_QUERY on a dotted collection namespace with error 5739101",
    ),
    NamespaceTest(
        "handshake_command_on_collection_namespace",
        collection_name="{coll}",
        query={"isMaster": 1},
        error_code=OP_QUERY_NOT_SUPPORTED_ERROR,
        msg="Should reject a handshake command on a collection namespace with error 5739101",
    ),
    NamespaceTest(
        "cmd_suffix_collection_namespace",
        collection_name="x$cmd",
        query={},
        error_code=OP_QUERY_NOT_SUPPORTED_ERROR,
        msg="Should reject a collection whose name only ends in $cmd with error 5739101",
    ),
]


@pytest.mark.parametrize("test", pytest_params(NAMESPACE_TESTS))
def test_op_query_namespace(collection, connection_string, test):
    """Test that OP_QUERY outside a $cmd namespace is rejected."""
    name = test.collection_name.format(coll=collection.name)
    message = op_query(f"{collection.database.name}.{name}", test.query, 1)
    result = send_message(connection_string, message)
    assertResult(result, error_code=test.error_code, msg=test.msg)
