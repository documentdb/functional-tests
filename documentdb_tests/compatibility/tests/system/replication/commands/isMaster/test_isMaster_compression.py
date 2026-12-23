"""Tests for the isMaster compression field.

Validates which compression names the response lists for a requested array,
and the type rejection of the compression value and of its elements.
"""

from __future__ import annotations

import pytest

from documentdb_tests.compatibility.tests.core.utils.command_test_case import (
    CommandTestCase,
)
from documentdb_tests.framework.assertions import assertProperties, assertResult
from documentdb_tests.framework.bson_type_validator import (
    BsonType,
    BsonTypeTestCase,
    generate_bson_acceptance_test_cases,
    generate_bson_rejection_test_cases,
)
from documentdb_tests.framework.error_codes import TYPE_MISMATCH_ERROR
from documentdb_tests.framework.executor import execute_admin_command
from documentdb_tests.framework.parametrize import pytest_params
from documentdb_tests.framework.property_checks import Eq, NotExists

# Property [Compression Names]: the response lists the requested names the
# server supports, in request order with duplicates kept, and omits the field
# when no requested name is supported.
COMPRESSION_NAME_TESTS: list[CommandTestCase] = [
    CommandTestCase(
        "compression_snappy",
        command={"isMaster": 1, "compression": ["snappy"]},
        expected={"ok": Eq(1.0), "compression": Eq(["snappy"])},
        msg="isMaster should list snappy when the request names snappy",
    ),
    CommandTestCase(
        "compression_snappy_duplicates",
        command={"isMaster": 1, "compression": ["snappy", "snappy"]},
        expected={"ok": Eq(1.0), "compression": Eq(["snappy", "snappy"])},
        msg="isMaster should keep a repeated supported name in the list",
    ),
    CommandTestCase(
        "compression_zlib",
        command={"isMaster": 1, "compression": ["zlib"]},
        expected={"ok": Eq(1.0), "compression": Eq(["zlib"])},
        msg="isMaster should list zlib when the request names zlib",
    ),
    CommandTestCase(
        "compression_zstd",
        command={"isMaster": 1, "compression": ["zstd"]},
        expected={"ok": Eq(1.0), "compression": Eq(["zstd"])},
        msg="isMaster should list zstd when the request names zstd",
    ),
    CommandTestCase(
        "compression_zlib_and_zstd",
        command={"isMaster": 1, "compression": ["zlib", "zstd"]},
        expected={"ok": Eq(1.0), "compression": Eq(["zlib", "zstd"])},
        msg="isMaster should list both zlib and zstd in request order",
    ),
    CommandTestCase(
        "compression_mixed_known_unknown",
        command={"isMaster": 1, "compression": ["snappy", "zlib", "bogus"]},
        expected={"ok": Eq(1.0), "compression": Eq(["snappy", "zlib"])},
        msg="isMaster should list only the supported names of a mixed request",
    ),
    CommandTestCase(
        "compression_unsupported_name",
        command={"isMaster": 1, "compression": ["bogus"]},
        expected={"ok": Eq(1.0), "compression": NotExists()},
        msg="isMaster should omit compression when no requested name is supported",
    ),
    CommandTestCase(
        "compression_empty_string_names",
        command={"isMaster": 1, "compression": ["", ""]},
        expected={"ok": Eq(1.0), "compression": NotExists()},
        msg="isMaster should omit compression when every requested name is empty",
    ),
    CommandTestCase(
        "compression_empty_array",
        command={"isMaster": 1, "compression": []},
        expected={"ok": Eq(1.0), "compression": NotExists()},
        msg="isMaster should omit compression for an empty request array",
    ),
]


@pytest.mark.parametrize("test", pytest_params(COMPRESSION_NAME_TESTS))
def test_isMaster_compression_names(collection, test):
    """Test the compression names isMaster lists for a requested array."""
    result = execute_admin_command(collection, test.command)
    assertProperties(result, test.expected, msg=test.msg, raw_res=True)


# Property [Compression Type Rejection]: the compression value must be an
# array or null and each element a string or null; other types are rejected
# with TypeMismatch.
COMPRESSION_VALUE_SPECS = [
    BsonTypeTestCase(
        id="compression_value",
        msg="isMaster should accept only an array or null as compression",
        valid_types=[BsonType.ARRAY, BsonType.NULL],
        valid_inputs={BsonType.ARRAY: []},
    ),
]
COMPRESSION_ELEMENT_SPECS = [
    BsonTypeTestCase(
        id="compression_element",
        msg="isMaster should accept only string or null compression elements",
        valid_types=[BsonType.STRING, BsonType.NULL],
    ),
]


@pytest.mark.parametrize(
    "bson_type,sample_value,spec", generate_bson_rejection_test_cases(COMPRESSION_VALUE_SPECS)
)
def test_isMaster_compression_value_rejected(collection, bson_type, sample_value, spec):
    """Test isMaster rejects a compression value that is not an array."""
    result = execute_admin_command(collection, {"isMaster": 1, "compression": sample_value})
    assertResult(result, error_code=spec.expected_code(bson_type), msg=spec.msg)


@pytest.mark.parametrize(
    "bson_type,sample_value,spec", generate_bson_acceptance_test_cases(COMPRESSION_VALUE_SPECS)
)
def test_isMaster_compression_value_accepted(collection, bson_type, sample_value, spec):
    """Test isMaster accepts an array or null compression value."""
    result = execute_admin_command(collection, {"isMaster": 1, "compression": sample_value})
    assertResult(result, not_error=True, msg=spec.msg)


@pytest.mark.parametrize(
    "bson_type,sample_value,spec", generate_bson_rejection_test_cases(COMPRESSION_ELEMENT_SPECS)
)
def test_isMaster_compression_element_rejected(collection, bson_type, sample_value, spec):
    """Test isMaster rejects a compression element that is not a string."""
    result = execute_admin_command(collection, {"isMaster": 1, "compression": [sample_value]})
    assertResult(result, error_code=spec.expected_code(bson_type), msg=spec.msg)


@pytest.mark.parametrize(
    "bson_type,sample_value,spec", generate_bson_acceptance_test_cases(COMPRESSION_ELEMENT_SPECS)
)
def test_isMaster_compression_element_accepted(collection, bson_type, sample_value, spec):
    """Test isMaster accepts a string or null compression element."""
    result = execute_admin_command(collection, {"isMaster": 1, "compression": [sample_value]})
    assertResult(result, not_error=True, msg=spec.msg)


def test_isMaster_compression_element_after_string_rejected(collection):
    """Test isMaster rejects a non-string element that follows a valid name."""
    result = execute_admin_command(collection, {"isMaster": 1, "compression": ["snappy", 1]})
    assertResult(
        result,
        error_code=TYPE_MISMATCH_ERROR,
        msg="isMaster should reject an int element after a valid name with TypeMismatch",
    )
