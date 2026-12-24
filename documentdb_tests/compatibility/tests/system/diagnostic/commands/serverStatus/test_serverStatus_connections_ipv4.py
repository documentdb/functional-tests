"""Tests for serverStatus connection counting over an IPv4 client connection."""

from __future__ import annotations

import socket

import pytest
from pymongo import MongoClient
from pymongo.uri_parser import parse_uri

from documentdb_tests.framework.assertions import assertProperties
from documentdb_tests.framework.executor import execute_admin_command
from documentdb_tests.framework.property_checks import Gte

pytestmark = pytest.mark.admin

IPV4_LOOPBACK = "127.0.0.1"


def _ipv4_connection_string(connection_string: str) -> str:
    """Return the connection string with its first host replaced by an IPv4 address.

    A host name is resolved to its first IPv4 address. A host that has none (an IPv6
    literal) is replaced by the IPv4 loopback address on the same port. Every other
    part of the connection string, credentials and options included, is kept.
    """
    host, port = parse_uri(connection_string)["nodelist"][0]
    try:
        ipv4 = socket.getaddrinfo(host, port, socket.AF_INET, socket.SOCK_STREAM)[0][4][0]
    except socket.gaierror:
        ipv4 = IPV4_LOOPBACK
    for spelled in (f"[{host}]:{port}", f"{host}:{port}"):
        if spelled in connection_string:
            return connection_string.replace(spelled, f"{ipv4}:{port}", 1)
    pytest.skip("the connection string does not spell out its host and port")


def _server_status_over_ipv4(connection_string: str):
    """Open a client over IPv4, run ping, and return its serverStatus result."""
    client: MongoClient = MongoClient(
        _ipv4_connection_string(connection_string), serverSelectionTimeoutMS=10000
    )
    try:
        client.admin.command("ping")
        return client.admin.command("serverStatus")
    finally:
        client.close()


# Property [New Connection Count]: a client that connects over IPv4 is accepted and
# counted in connections.totalCreated.
def test_serverStatus_counts_ipv4_client(collection, connection_string):
    """Test a client connecting over IPv4 raises connections.totalCreated."""
    before = execute_admin_command(collection, {"serverStatus": 1})
    created_before = before["connections"]["totalCreated"]
    result = _server_status_over_ipv4(connection_string)
    assertProperties(
        result,
        {"connections.totalCreated": Gte(created_before + 1)},
        msg="serverStatus should count the accepted IPv4 connection in totalCreated",
        raw_res=True,
    )
