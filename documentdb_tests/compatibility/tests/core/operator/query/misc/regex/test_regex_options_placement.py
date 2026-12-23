"""Tests for $options placed where no $regex in the same field document can use it."""

import pytest

from documentdb_tests.compatibility.tests.core.operator.query.utils.query_test_case import (
    QueryTestCase,
)
from documentdb_tests.framework.assertions import assertFailureCode
from documentdb_tests.framework.error_codes import BAD_VALUE_ERROR
from documentdb_tests.framework.executor import execute_command
from documentdb_tests.framework.parametrize import pytest_params

DOCS = [
    {"_id": 1, "a": "abc"},
    {"_id": 2, "a": "ABC"},
    {"_id": 3, "a": "xyz"},
]

# Property [Options Placement]: $options needs a $regex in the same field document; a
# field document with $options alone, or $options on a field whose $regex sits on
# another field, is rejected.
OPTIONS_PLACEMENT_TESTS: list[QueryTestCase] = [
    QueryTestCase(
        id="options_alone_error",
        filter={"a": {"$options": "i"}},
        doc=DOCS,
        error_code=BAD_VALUE_ERROR,
        msg="$options with no $regex should be rejected with error 2",
    ),
    QueryTestCase(
        id="options_in_other_field",
        filter={"a": {"$regex": "^abc"}, "b": {"$options": "i"}},
        doc=DOCS,
        error_code=BAD_VALUE_ERROR,
        msg="$options on a field other than the $regex field should be rejected with error 2",
    ),
]


@pytest.mark.parametrize("test", pytest_params(OPTIONS_PLACEMENT_TESTS))
def test_regex_options_placement(collection, test):
    """Verifies $options is rejected without a $regex in its field document."""
    collection.insert_many(test.doc)
    result = execute_command(collection, {"find": collection.name, "filter": test.filter})
    assertFailureCode(result, test.error_code, msg=test.msg)
