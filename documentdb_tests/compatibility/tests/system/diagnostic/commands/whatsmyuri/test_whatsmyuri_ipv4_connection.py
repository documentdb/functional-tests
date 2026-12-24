"""Tests for whatsmyuri on a connection made over IPv4.

Validates that the client address reported for an IPv4 connection is a dotted
IPv4 address followed by a port.
"""

import ipaddress
import socket

import pytest
from pymongo import MongoClient, uri_parser

from documentdb_tests.framework.assertions import assertSuccess
from documentdb_tests.framework.executor import execute_admin_command

pytestmark = pytest.mark.admin


def _ipv4_client(connection_string):
    """Open a client to the first IPv4 address of the target host, or skip."""
    parsed = uri_parser.parse_uri(connection_string)
    host, port = parsed["nodelist"][0]
    try:
        addresses = socket.getaddrinfo(host, port, socket.AF_INET, socket.SOCK_STREAM)
    except socket.gaierror:
        addresses = []
    if not addresses:
        pytest.skip("target host has no IPv4 address")
    options = dict(parsed["options"])
    options.pop("replicaSet", None)
    options["directConnection"] = True
    if parsed["username"] is not None:
        options["username"] = parsed["username"]
        options["password"] = parsed["password"]
    return MongoClient(host=addresses[0][4][0], port=port, **options)


def _you_form(result):
    """Describe the 'you' field as its address family and whether the port is numeric."""
    address, _, port = result["you"].rpartition(":")
    return {"ip_version": ipaddress.ip_address(address).version, "port_numeric": port.isdigit()}


# Property [IPv4 Client Address]: a client connected over IPv4 is reported as a
# dotted IPv4 address and a port.
def test_whatsmyuri_ipv4_client_you_form(collection, connection_string):
    """Test whatsmyuri reports an IPv4 client as a dotted address and a port."""
    client = _ipv4_client(connection_string)
    try:
        result = execute_admin_command(
            client[collection.database.name][collection.name], {"whatsmyuri": 1}
        )
    finally:
        client.close()
    assertSuccess(
        result,
        {"ip_version": 4, "port_numeric": True},
        raw_res=True,
        transform=_you_form,
        msg="whatsmyuri should report an IPv4 client as a dotted IPv4 address and a port",
    )
